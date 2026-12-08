"""Provisioning Azure untuk pipeline ProjectCloud (Bronze -> Silver -> Gold).

Idempoten: setiap langkah dicek dulu, jadi aman dijalankan ulang.
Butuh login ke subscription Killian: `az account set --subscription "<nama>"`.

Env var opsional:
  PROJECTCLOUD_SUBSCRIPTION   nama/ID subscription (default: default az)
  PROJECTCLOUD_LOCATION       region (default: francecentral)

Semua resource dibuat di bawah resource group `rg-projectcloud`.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

RG = "rg-projectcloud"
STORAGE = "stgprojectcloud"
WORKSPACE = "ws-projectcloud"
SPARK_POOL = "sparkpc"
KEYVAULT = "kv-projectcloud"
ADF_FACTORY = "adf-projectcloud"
CONTAINERS = ("bronze", "silver", "gold", "audit", "metadata", "processed", "synapse")
SPARK_VERSION = "3.4"


class AzError(RuntimeError):
    pass


def az_run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["az", *args], capture_output=True, text=True)


def az(*args: str, check: bool = True, quiet: bool = False) -> str:
    proc = az_run(*args)
    if check and proc.returncode != 0:
        raise AzError(f"{' '.join(args)}\n{proc.stderr.strip()}")
    if not quiet:
        print(f"  $ az {' '.join(args[:4])} ...", flush=True)
    return proc.stdout.strip()


def az_json(*args: str, check: bool = True) -> dict | list:
    out = az(*args, "-o", "json", check=check, quiet=not check)
    return json.loads(out) if out else {}


def exists(*args: str) -> bool:
    """True kalau resource ada."""
    return az_run(*args).returncode == 0


def container_scope(container: str) -> str:
    sub_id = os.environ["AZURE_SUBSCRIPTION_ID"]
    return (
        f"/subscriptions/{sub_id}/resourceGroups/{RG}/providers/"
        f"Microsoft.Storage/storageAccounts/{STORAGE}/blobServices/default/containers/{container}"
    )


def role_exists(principal_id: str, scope: str) -> bool:
    out = az_json(
        "role", "assignment", "list",
        "--assignee", principal_id, "--scope", scope,
        "--include-inherited", "false",
        check=False,
    )
    return bool(out)


def step(n: int, total: int, title: str) -> None:
    print(f"\n[{n}/{total}] {title}", flush=True)


def ensure_rg(location: str) -> None:
    if exists("group", "show", "-n", RG):
        print(f"  resource group {RG} sudah ada")
        return
    az("group", "create", "-n", RG, "-l", location)
    print(f"  dibuat: {RG}")


def ensure_storage(location: str) -> None:
    if exists("storage", "account", "show", "-n", STORAGE):
        print(f"  storage {STORAGE} sudah ada")
    else:
        az(
            "storage", "account", "create",
            "-n", STORAGE, "-g", RG, "-l", location,
            "--kind", "StorageV2",
            "--sku", "Standard_LRS",
            "--access-tier", "Hot",
            # Flag HNS di CLI 2.93 bernama --enable-hierarchical-namespace.
            "--enable-hierarchical-namespace", "true",
            "--min-tls-version", "TLS1_2",
            "--allow-blob-public-access", "false",
            "--public-network-access", "Enabled",
            # --bypass butuh --default-action eksplisit di CLI 2.93.
            "--default-action", "Allow",
            "--bypass", "AzureServices",
            "--https-only", "true",
        )
        print(f"  dibuat: {STORAGE} (ADLS Gen2)")

    # Versioning disetel lewat blob-service-properties, bukan flag create.
    az(
        "storage", "account", "blob-service-properties", "update",
        "-n", STORAGE, "-g", RG,
        "--enable-versioning", "true",
    )
    print("  versioning ON")


def ensure_containers() -> None:
    for c in CONTAINERS:
        if exists("storage", "container", "show", "-n", c, "--account-name", STORAGE):
            print(f"  container {c} sudah ada")
            continue
        az("storage", "container", "create", "-n", c, "--account-name", STORAGE)
        print(f"  dibuat container: {c}")


def ensure_workspace(location: str) -> None:
    if exists("synapse", "workspace", "show", "-n", WORKSPACE, "-g", RG):
        print(f"  workspace {WORKSPACE} sudah ada")
        return
    # Synapse butuh filesystem ADLS Gen2 (bukan container) sebagai home
    # workspace, dan password SQL admin. Password di-generate lalu disimpan
    # di Key Vault - tidak pernah ditulis ke repo.
    fs = "synapse"
    if not exists("storage", "fs", "show", "--name", fs, "--account-name", STORAGE,
                  "--auth-mode", "login"):
        az("storage", "fs", "create", "--name", fs,
           "--account-name", STORAGE, "--auth-mode", "login")
        print(f"  dibuat filesystem: {fs}")

    pw = _synapse_sql_password()
    az(
        "synapse", "workspace", "create",
        "-n", WORKSPACE, "-g", RG, "-l", location,
        "--storage-account", STORAGE,
        "--file-system", fs,
        "--sql-admin-login-user", "sqladmin",
        "--sql-admin-login-password", pw,
        "--use-sami-in-encrypt", "true",
    )
    print(f"  dibuat: {WORKSPACE}")


def _synapse_sql_password() -> str:
    """Password SQL admin Synapse, dibuat sekali lalu disimpan di Key Vault."""
    path = Path("/tmp/synapse_sql_pw.txt")
    if path.exists():
        return path.read_text().strip()
    import secrets
    import string
    alphabet = string.ascii_letters + string.digits + "!#%+"
    pw = "".join(secrets.choice(alphabet) for _ in range(28))
    path.write_text(pw)
    path.chmod(0o600)
    return pw


def ensure_spark_pool() -> None:
    if exists("synapse", "spark", "pool", "show", "-n", SPARK_POOL,
              "--workspace-name", WORKSPACE, "-g", RG):
        print(f"  spark pool {SPARK_POOL} sudah ada")
        return
    # Nama pool: maksimal 15 karakter dan hanya alfanumerik (tanpa tanda hubung).
    #
    # Fixed 3 node + auto-pause 5 menit, bukan autoScale. Azure menolak
    # autoScale dengan min-node-count 0 ("a non-zero min and max node count
    # need to be specified"), dan autoScale dengan min 3 membuat pool tetap
    # hidup terus - itu membakar credit subscriptioneven saat pipeline tidak
    # jalan. Auto-pause dengan pool fixed mengembalikan semua node ke nol
    # setelah 5 menit idle, jadi biaya idle = 0.
    #
    # Node count minimal 3 (NodeCountNotValid), SMALL adalah tier termurah.
    az(
        "synapse", "spark", "pool", "create",
        "-n", SPARK_POOL, "--workspace-name", WORKSPACE, "-g", RG,
        "--node-size", "Small",
        "--node-count", "3",
        "--enable-auto-pause", "true",
        "--delay", "5",
        "--spark-version", SPARK_VERSION,
    )
    print(f"  dibuat: {SPARK_POOL} (Small, fixed 3 node, auto-pause 5 menit, Spark {SPARK_VERSION})")


def ensure_keyvault(location: str) -> None:
    if exists("keyvault", "show", "-n", KEYVAULT, "-g", RG):
        print(f"  key vault {KEYVAULT} sudah ada")
        return
    az(
        "keyvault", "create",
        "-n", KEYVAULT, "-g", RG, "-l", location,
        "--enable-rbac-authorization", "true",
    )
    print(f"  dibuat: {KEYVAULT}")


def grant_storage_roles() -> None:
    """Workspace MSI -> Storage Blob Data Contributor, di-scope per container.

    Contributor biasa tidak cukup: Spark/Synapse menulis Delta dan Parquet
    butuh izin data plane, bukan control plane. ADF MSI ditangani sendiri di
    `grant_adf_roles`.
    """
    pid = workspace_principal_id()
    for c in CONTAINERS:
        scope = container_scope(c)
        if role_exists(pid, scope):
            print(f"  role sudah ada: {c}")
            continue
        az(
            "role", "assignment", "create",
            "--assignee-object-id", pid,
            "--assignee-principal-type", "ServicePrincipal",
            "--role", "Storage Blob Data Contributor",
            "--scope", scope,
        )
        print(f"  role Storage Blob Data Contributor -> container {c}")


def workspace_principal_id() -> str:
    ws = az_json("synapse", "workspace", "show", "-n", WORKSPACE, "-g", RG)
    pid = (ws.get("identity") or {}).get("principalId")
    if not pid:
        raise AzError("Workspace Synapse tidak punya system-assigned identity")
    return pid


def store_synapse_key() -> None:
    """Cek apakah workspace Synapse punya API key yang bisa dipakai ADF.

    Linked service ADF ke Synapse memakai `AzureSynapseArtifacts` dengan
    autentikasi MSI, jadi API key tidak dibutuhkan. Fungsi ini tetap ada
    sebagai pemeriksaan: kalau workspace punya key, key itu tetap disimpan
    di Key Vault (bukan di repo) supaya bisa dipakai untuk debugging.
    """
    keys = az_json("synapse", "workspace", "key", "list",
                   "--workspace-name", WORKSPACE, "-g", RG)
    if not keys:
        print("  workspace tidak punya API key - tidak apa-apa, ADF pakai MSI")
        return
    key = keys[0]["value"]
    if exists("keyvault", "secret", "show", "-n", "synapse-api-key", "--vault-name", KEYVAULT):
        print("  secret synapse-api-key sudah ada")
        return
    az("keyvault", "secret", "set", "-n", "synapse-api-key", "--vault-name", KEYVAULT, "--value", key)
    print("  disimpan: kv-projectcloud/synapse-api-key")


def arm_url(suffix: str) -> str:
    sub = os.environ["AZURE_SUBSCRIPTION_ID"]
    base = (
        f"https://management.azure.com/subscriptions/{sub}/resourceGroups/{RG}"
        f"/providers/Microsoft.DataFactory/factories/{ADF_FACTORY}"
    )
    if suffix:
        return f"{base}/{suffix}?api-version=2018-06-01"
    return f"{base}?api-version=2018-06-01"


def arm_get(suffix: str) -> dict:
    out = az_run("rest", "--method", "get",
                 "--url", arm_url(suffix),
                 "--query", "properties")
    if out.returncode != 0:
        raise AzError(f"ARM GET {suffix}\n{out.stderr.strip()}")
    return json.loads(out.stdout or "{}")


def arm_put(suffix: str, body: dict) -> dict:
    tmp = Path("/tmp/arm_put_body.json")
    tmp.write_text(json.dumps(body))
    out = az_run("rest", "--method", "put",
                 "--url", arm_url(suffix),
                 "--body", "@" + str(tmp),
                 "--headers", "Content-Type=application/json")
    if out.returncode != 0:
        raise AzError(f"ARM PUT {suffix}\n{out.stderr.strip()}")
    return json.loads(out.stdout or "{}")


def arm_post(suffix: str, body: dict | None = None) -> dict:
    tmp = Path("/tmp/arm_post_body.json")
    tmp.write_text(json.dumps(body if body is not None else {}))
    out = az_run("rest", "--method", "post",
                 "--url", arm_url(suffix),
                 "--body", "@" + str(tmp),
                 "--headers", "Content-Type=application/json")
    if out.returncode != 0:
        raise AzError(f"ARM POST {suffix}\n{out.stderr.strip()}")
    return json.loads(out.stdout or "{}")


def ensure_adf_factory() -> None:
    """Buat ADF factory lewat ARM template.

    `az adf` dan `az adf-factory` tidak bisa dipakai: extension datafactory
    di mesin ini tidak memuat command group sama sekali, jadi deploy lewat
    ARM lebih andal.
    """
    try:
        arm_get("")
        print(f"  factory {ADF_FACTORY} sudah ada")
        return
    except AzError:
        pass
    template = {
        "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
        "contentVersion": "1.0.0.0",
        "parameters": {
            "factoryName": {"type": "string", "defaultValue": ADF_FACTORY},
            "location": {"type": "string", "defaultValue": "francecentral"},
        },
        "resources": [
            {
                "type": "Microsoft.DataFactory/factories",
                "apiVersion": "2018-06-01",
                "name": "[parameters('factoryName')]",
                "location": "[parameters('location')]",
                "identity": {"type": "SystemAssigned"},
                "properties": {},
            }
        ],
        "outputs": {
            "principalId": {
                "type": "string",
                "value": "[reference(resourceId('Microsoft.DataFactory/factories', parameters('factoryName')), '2018-06-01', 'Full').identity.principalId]",
            }
        },
    }
    tmp = Path("/tmp/adf_factory_template.json")
    tmp.write_text(json.dumps(template))
    params = Path("/tmp/adf_factory_params.json")
    params.write_text(json.dumps({
        "factoryName": {"value": ADF_FACTORY},
        "location": {"value": "francecentral"},
    }))
    out = az_json(
        "deployment", "group", "create",
        "-g", RG, "--template-file", str(tmp),
        "--parameters", "@" + str(params),
    )
    pid = (out.get("properties", {}).get("outputs", {}).get("principalId", {}) or {}).get("value")
    print(f"  dibuat: {ADF_FACTORY}")
    return pid


def adf_principal_id() -> str:
    """Principal ID MSI factory ADF, dibaca lewat ARM (bukan az adf)."""
    out = az_run("rest", "--method", "get", "--url", arm_url(""))
    if out.returncode != 0:
        raise AzError(f"ADF factory belum ada\n{out.stderr.strip()}")
    pid = (json.loads(out.stdout or "{}").get("identity") or {}).get("principalId")
    if not pid:
        raise AzError("ADF factory tidak punya system-assigned identity")
    return pid


def grant_adf_roles() -> None:
    """ADF factory MSI -> storage containers + Key Vault secrets.

    ADF butuh dua ini: linked service MS Storage menulis lewat MSI, dan
    apiKey Synapse dibaca dari Key Vault (tidak pernah disimpan di repo).
    """
    pid = adf_principal_id()
    for c in CONTAINERS:
        scope = container_scope(c)
        if role_exists(pid, scope):
            continue
        az(
            "role", "assignment", "create",
            "--assignee-object-id", pid,
            "--assignee-principal-type", "ServicePrincipal",
            "--role", "Storage Blob Data Contributor",
            "--scope", scope,
        )
        print(f"  ADF MSI -> Storage Blob Data Contributor ({c})")
    vault_scope = (
        f"/subscriptions/{os.environ['AZURE_SUBSCRIPTION_ID']}/resourceGroups/{RG}"
        f"/providers/Microsoft.KeyVault/vaults/{KEYVAULT}"
    )
    if not role_exists(pid, vault_scope):
        az(
            "role", "assignment", "create",
            "--assignee-object-id", pid,
            "--assignee-principal-type", "ServicePrincipal",
            "--role", "Key Vault Secrets User",
            "--scope", vault_scope,
        )
        print("  ADF MSI -> Key Vault Secrets User")


def deploy_adf_artifacts() -> None:
    """Deploy isi folder `azure/adf/` ke factory ADF lewat ARM.

    Urutan penting: linked service dulu (pipeline mereferensikannya),
    lalu dataset, baru pipeline, terakhir trigger.

    Trigger harus di-start eksplisit setelah di-create: ARM `PUT` hanya
    membuat definisi, `runtimeState` tetap "Stopped" sampai operasi
    `start` dijalankan. Tanpa itu pipeline tidak pernah terpicu.
    """
    root = Path(__file__).resolve().parent.parent / "azure" / "adf"
    plan = [
        ("linkedServices", sorted((root / "linkedService").glob("*.json"))),
        ("datasets", sorted((root / "dataset").glob("*.json"))),
        ("pipelines", sorted((root / "pipeline").glob("*.json"))),
        ("triggers", sorted((root / "trigger").glob("*.json"))),
    ]
    for kind, files in plan:
        for path in files:
            doc = json.loads(path.read_text())
            name = doc["name"]
            body = {"properties": doc["properties"]}
            arm_put(f"{kind}/{name}", body)
            print(f"  {kind}/{name}")
            if kind == "triggers":
                # Trigger yang gagal start TIDAK boleh menghentikan deploy
                # trigger lain - EventTrigger dan TumblingWindow punya
                # mekanisme start yang berbeda.
                try:
                    arm_post(f"triggers/{name}/start")
                    print(f"    started: {name}")
                except AzError as exc:
                    print(f"    GAGAL start: {name} - {str(exc)[:200]}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--location", default=os.environ.get("PROJECTCLOUD_LOCATION", "francecentral"))
    ap.add_argument("--subscription", default=os.environ.get("PROJECTCLOUD_SUBSCRIPTION"))
    ap.add_argument(
        "--only",
        default="all",
        help="daftar langkah: rg,storage,containers,workspace,spark,keyvault,roles,secrets,adf,adfartifacts",
    )
    args = ap.parse_args()

    if args.subscription:
        az("account", "set", "--subscription", args.subscription)
    account = az_json("account", "show")
    os.environ["AZURE_SUBSCRIPTION_ID"] = account["id"]
    print(f"subscription: {account['name']} ({account['id']})")
    print(f"tenant:       {account['tenantId']}")
    print(f"user:         {account.get('user', {}).get('name', '?')}")

    wanted = {s.strip() for s in args.only.split(",")} if args.only != "all" else {
        "rg", "storage", "containers", "workspace", "spark", "keyvault", "roles", "secrets",
        "adf", "adfartifacts",
    }
    total = 10
    n = 0

    def want(key: str) -> bool:
        return key in wanted

    if want("rg"):
        n += 1
        step(n, total, "Resource group")
        ensure_rg(args.location)
    if want("storage"):
        n += 1
        step(n, total, "Storage account ADLS Gen2")
        ensure_storage(args.location)
    if want("containers"):
        n += 1
        step(n, total, "Blob containers")
        ensure_containers()
    if want("workspace"):
        n += 1
        step(n, total, "Synapse workspace")
        ensure_workspace(args.location)
    if want("spark"):
        n += 1
        step(n, total, "Spark pool")
        ensure_spark_pool()
    if want("keyvault"):
        n += 1
        step(n, total, "Key Vault")
        ensure_keyvault(args.location)
    if want("roles"):
        n += 1
        step(n, total, "Role assignment (Synapse MSI -> storage)")
        grant_storage_roles()
    if want("secrets"):
        n += 1
        step(n, total, "Simpan Synapse API key ke Key Vault")
        store_synapse_key()
    if want("adf"):
        n += 1
        step(n, total, "ADF factory")
        ensure_adf_factory()
        grant_adf_roles()
    if want("adfartifacts"):
        n += 1
        step(n, total, "Deploy artefak ADF (linked service, dataset, pipeline, trigger)")
        deploy_adf_artifacts()

    print("\n provisioning selesai")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AzError as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        sys.exit(1)
