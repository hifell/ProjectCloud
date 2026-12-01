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
SPARK_POOL = "spark-projectcloud"
KEYVAULT = "kv-projectcloud"
ADF_FACTORY = "adf-projectcloud"
CONTAINERS = ("bronze", "silver", "gold", "audit", "metadata")
SPARK_VERSION = "3.4"


class AzError(RuntimeError):
    pass


def az(*args: str, check: bool = True, quiet: bool = False) -> str:
    cmd = ["az", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise AzError(f"{' '.join(cmd)}\n{proc.stderr.strip()}")
    if not quiet:
        print(f"  $ az {' '.join(args[:4])} ...", flush=True)
    return proc.stdout.strip()


def az_json(*args: str) -> dict | list:
    out = az(*args, "-o", "json")
    return json.loads(out) if out else {}


def exists(*args: str) -> bool:
    """True kalau resource ada."""
    return az(*args, check=False, quiet=True).returncode == 0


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
        return
    az(
        "storage", "account", "create",
        "-n", STORAGE, "-g", RG, "-l", location,
        "--kind", "StorageV2",
        "--sku", "Standard_LRS",
        "--is-hns-enabled", "true",
        "--enable-versioning", "true",
        "--minimum-tls-version", "TLS1_2",
        "--allow-blob-public-access", "false",
        "--public-network-access", "Enabled",
        "--bypass", "AzureServices",
    )
    print(f"  dibuat: {STORAGE} (ADLS Gen2, versioning on)")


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
    az("synapse", "workspace", "create", "-n", WORKSPACE, "-g", RG, "-l", location)
    print(f"  dibuat: {WORKSPACE}")


def ensure_spark_pool() -> None:
    if exists("synapse", "spark", "pool", "show", "-n", SPARK_POOL, "-w", WORKSPACE, "-g", RG):
        print(f"  spark pool {SPARK_POOL} sudah ada")
        return
    az(
        "synapse", "spark", "pool", "create",
        "-n", SPARK_POOL, "-w", WORKSPACE, "-g", RG,
        "--node-size", "Small",
        "--min-node-count", "0",
        "--max-node-count", "2",
        "--enable-auto-pause", "true",
        "--delay", "5",
        "--enable-auto-scale", "true",
        "--spark-version", SPARK_VERSION,
    )
    print(f"  dibuat: {SPARK_POOL} (Small, autoScale 0-2, Spark {SPARK_VERSION})")


def ensure_keyvault(location: str) -> None:
    if exists("keyvault", "show", "-n", KEYVAULT, "-g", RG):
        print(f"  key vault {KEYVAULT} sudah ada")
        return
    az(
        "keyvault", "create",
        "-n", KEYVAULT, "-g", RG, "-l", location,
        "--enable-rbac-authorization", "true",
        "--no-self-purge",
    )
    print(f"  dibuat: {KEYVAULT}")


def grant_storage_roles() -> None:
    """Workspace MSI -> Storage Blob Data Contributor, di-scope per container.

    Contributor biasa tidak cukup: Spark/Synapse menulis Delta dan Parquet
    butuh izin data plane, bukan control plane.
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
    """Simpan Synapse API key ke Key Vault (dipakai ADF linked service)."""
    keys = az_json("synapse", "workspace", "keys", "list", "-w", WORKSPACE, "-g", RG)
    if not keys:
        raise AzError("Synapse workspace key tidak tersedia")
    key = keys[0]["value"]
    if exists("keyvault", "secret", "show", "-n", "synapse-api-key", "--vault-name", KEYVAULT):
        print("  secret synapse-api-key sudah ada")
        return
    az("keyvault", "secret", "set", "-n", "synapse-api-key", "--vault-name", KEYVAULT, "--value", key)
    print("  disimpan: kv-projectcloud/synapse-api-key")


def ensure_adf_factory() -> None:
    """Buat ADF factory lewat ARM template.

    `az adf` tidak dipakai: extension datafactory di mesin ini tidak
    memuat command group, jadi deploy lewat ARM lebih andal.
    """
    if exists("adf-factory", "show", "-n", ADF_FACTORY, "-g", RG):
        print(f"  factory {ADF_FACTORY} sudah ada")
        return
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
    out = az_json(
        "deployment", "group", "create",
        "-g", RG, "--template-file", str(tmp),
        "--parameters", f"factoryName={ADF_FACTORY} location=francecentral",
        "-o", "json",
    )
    pid = (out.get("properties", {}).get("outputs", {}).get("principalId", {}) or {}).get("value")
    print(f"  dibuat: {ADF_FACTORY}")
    return pid


def grant_adf_roles() -> None:
    """ADF factory MSI -> storage containers + Key Vault secrets.

    ADF butuh dua ini: linked service MS Storage menulis lewat MSI, dan
    apiKey Synapse dibaca dari Key Vault (tidak pernah disimpan di repo).
    """
    out = az_json("adf-factory", "show", "-n", ADF_FACTORY, "-g", RG)
    pid = (out.get("identity") or {}).get("principalId")
    if not pid:
        raise AzError("ADF factory tidak punya system-assigned identity")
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


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--location", default=os.environ.get("PROJECTCLOUD_LOCATION", "francecentral"))
    ap.add_argument("--subscription", default=os.environ.get("PROJECTCLOUD_SUBSCRIPTION"))
    ap.add_argument(
        "--only",
        default="all",
        help="daftar langkah: rg,storage,containers,workspace,spark,keyvault,roles,secrets,adf",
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
        "rg", "storage", "containers", "workspace", "spark", "keyvault", "roles", "secrets", "adf",
    }
    total = 9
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

    print("\n provisioning selesai")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AzError as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        sys.exit(1)
