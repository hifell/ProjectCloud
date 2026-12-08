#!/usr/bin/env python3
"""Verifikasi cepat 9 poin penilaian RPS terhadap state Azure live.

Read-only: tidak menyalakan Spark, tidak membuat resource, tidak membakar
credit. Aman dijalankan berulang kali sebelum presentasi.

    python3 scripts/verify_rps_points.py

Exit code 0 = semua poin lolos, 1 = ada poin gagal.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

SUB = "6a6d3716-66d0-4178-a69b-3f8b54e83365"
RG = "rg-projectcloud"
FACTORY = "adf-projectcloud"
LAW = "e449b908-9c50-4018-a19e-2b7129144396"
BASE = f"https://management.azure.com/subscriptions/{SUB}/resourceGroups/{RG}/providers"

results: list[tuple[str, str, bool, str]] = []


def run(cmd: list[str], timeout: int = 180) -> tuple[int, str]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except subprocess.TimeoutExpired:
        return 1, "timeout"


def rest(url: str, timeout: int = 180) -> dict:
    code, out = run(["az", "rest", "--method", "get", "--url", url], timeout)
    if code != 0:
        return {}
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return {}


def check(point: str, name: str, ok: bool, detail: str = "") -> None:
    results.append((point, name, bool(ok), detail))
    mark = "PASS" if ok else "FAIL"
    line = f"[{mark}] Poin {point} - {name}"
    if detail:
        line += f" :: {detail}"
    print(line)


def main() -> int:
    # Poin 1 - Arsitektur E2E
    code, out = run(["az", "datafactory", "pipeline", "list", "--factory-name", FACTORY,
                     "--resource-group", RG, "--query", "[].name", "-o", "tsv"])
    pipelines = [p for p in out.split() if p]
    check("1", "pipeline ADF ada", code == 0 and len(pipelines) >= 3,
          f"{len(pipelines)} pipeline: {', '.join(pipelines)}")

    code, out = run(["az", "datafactory", "trigger", "list", "--factory-name", FACTORY,
                     "--resource-group", RG, "--query", "[].name", "-o", "tsv"])
    triggers = [t for t in out.split() if t]
    check("1", "trigger ADF ada", code == 0 and len(triggers) >= 2,
          f"{len(triggers)} trigger: {', '.join(triggers)}")

    # Poin 2 - Ingestion & storage
    counts = {}
    for c in ("bronze", "silver", "gold", "audit", "metadata", "synapse"):
        code, out = run(["az", "storage", "blob", "list", "--account-name", "stgprojectcloud",
                         "--container-name", c, "--auth-mode", "login",
                         "--query", "length(@)", "-o", "tsv"])
        try:
            counts[c] = int(out.strip().splitlines()[-1])
        except (ValueError, IndexError):
            counts[c] = -1
    total = sum(v for v in counts.values() if v > 0)
    check("2", "6 container ADLS terisi", all(v > 0 for v in counts.values()),
          f"total {total} blob :: " + ", ".join(f"{k}={v}" for k, v in counts.items()))

    sa = rest(f"{BASE}/Microsoft.Storage/storageAccounts/stgprojectcloud?api-version=2023-01-01")
    sp = sa.get("properties", {})
    check("2", "storage aman (no public, TLS1.2, HNS)",
          sp.get("allowBlobPublicAccess") is False
          and sp.get("minimumTlsVersion") == "TLS1_2"
          and sp.get("isHnsEnabled") is True,
          f"httpsOnly={sp.get('supportsHttpsTrafficOnly')} "
          f"public={sp.get('allowBlobPublicAccess')} tls={sp.get('minimumTlsVersion')} "
          f"hns={sp.get('isHnsEnabled')}")

    # Poin 3 - Query & Delta
    code, out = run(["az", "storage", "blob", "list", "--account-name", "stgprojectcloud",
                     "--container-name", "silver", "--auth-mode", "login",
                     "--prefix", "bank_indonesia/fact_price_growth/_delta_log",
                     "--query", "length(@)", "-o", "tsv"])
    try:
        versions = int(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        versions = -1
    check("3", "Delta time-travel (versi _delta_log)", versions >= 2,
          f"{versions} versi pada fact_price_growth")

    # Poin 4 - Streaming
    asa = rest(f"{BASE}/Microsoft.StreamAnalytics/streamingjobs/asa-ihmi-stream"
               "?api-version=2021-10-01-preview&$expand=inputs,outputs,transformation")
    props = asa.get("properties", {})
    query = (props.get("transformation") or {}).get("properties", {}).get("query", "")
    check("4", "event-time + windowing di query ASA",
          "TIMESTAMP BY event_time" in query and "TumblingWindow" in query,
          f"jobState={props.get('jobState')} lastOutput={props.get('lastOutputEventTime')}")
    check("4", "out-of-order handling", props.get("eventsOutOfOrderPolicy") is not None,
          f"policy={props.get('eventsOutOfOrderPolicy')} "
          f"lateDelay={props.get('eventsLateArrivalMaxDelayInSeconds')}s")

    # Audit streaming Silver ditulis ke container `silver`, bukan `audit`.
    code, out = run(["az", "storage", "blob", "list", "--account-name", "stgprojectcloud",
                     "--container-name", "silver", "--auth-mode", "login",
                     "--prefix", "stream/stream_delta_audit.json/part-",
                     "--query", "[0].name", "-o", "tsv"])
    name = out.strip().splitlines()[-1] if out.strip() else ""
    audit = {}
    if name:
        run(["az", "storage", "blob", "download", "--account-name", "stgprojectcloud",
             "--container-name", "silver", "--auth-mode", "login", "--name", name,
             "--file", "/tmp/_rps_stream_audit.txt", "--overwrite", "true"])
        try:
            with open("/tmp/_rps_stream_audit.txt", encoding="utf-8") as fh:
                audit = json.load(fh)
        except (OSError, json.JSONDecodeError):
            audit = {}
    check("4", "audit Delta streaming bermutu",
          audit.get("status") == "OK" and audit.get("batches_rejected") == 0,
          f"window={audit.get('window_id')} rows={audit.get('row_count_after')} "
          f"optimized={audit.get('optimized')} rejected={audit.get('batches_rejected')}")

    # Poin 5 - ML
    code, out = run(["az", "storage", "blob", "list", "--account-name", "stgprojectcloud",
                     "--container-name", "audit", "--auth-mode", "login",
                     "--prefix", "ml_spark_mlflow_evidence.json/part-",
                     "--query", "[0].name", "-o", "tsv"])
    name = out.strip().splitlines()[-1] if out.strip() else ""
    ev = {}
    if name:
        run(["az", "storage", "blob", "download", "--account-name", "stgprojectcloud",
             "--container-name", "audit", "--auth-mode", "login", "--name", name,
             "--file", "/tmp/_rps_ml_evidence.txt", "--overwrite", "true"])
        try:
            with open("/tmp/_rps_ml_evidence.txt", encoding="utf-8") as fh:
                ev = json.load(fh)
        except (OSError, json.JSONDecodeError):
            ev = {}
    check("5", "model Spark tersimpan + bukti metrik",
          ev.get("spark_model_saved") is True and len(ev.get("runs") or []) >= 1,
          f"train={ev.get('train_rows')} test={ev.get('test_rows')} "
          f"runs={len(ev.get('runs') or [])}")
    check("5", "MLflow tracking run terekam", len(ev.get("mlflow_runs") or []) >= 1,
          f"{len(ev.get('mlflow_runs') or [])} run: "
          + ", ".join(r.get("run_name", "?") for r in ev.get("mlflow_runs") or []))

    # Poin 6 - Visualisasi & API
    for label, url in (
        ("prediksi", "https://func-ihmi.azurewebsites.net/api-predict/health"),
        ("gold api", "https://func-ihmi.azurewebsites.net/api-gold/health"),
    ):
        code, out = run(["curl", "-s", "-m", "60", "-o", "/dev/null", "-w", "%{http_code}", url])
        check("6", f"API {label} hidup (HTTP 200)", out.strip() == "200",
              f"{url} -> {out.strip()}")

    # Poin 7 - Keamanan
    rbac_ok = True
    detail = []
    for c in ("bronze", "silver", "gold"):
        code, out = run(["az", "role", "assignment", "list", "--scope",
                         f"/subscriptions/{SUB}/resourceGroups/{RG}/providers/"
                         f"Microsoft.Storage/storageAccounts/stgprojectcloud/"
                         f"blobServices/default/containers/{c}",
                         "--query", "[].roleDefinitionName", "-o", "tsv"])
        roles = []
        code, out = run(["az", "role", "assignment", "list", "--scope",
                         f"/subscriptions/{SUB}/resourceGroups/{RG}/providers/"
                         f"Microsoft.Storage/storageAccounts/stgprojectcloud/"
                         f"blobServices/default/containers/{c}",
                         "--query", "[].roleDefinitionName", "-o", "json"])
        try:
            roles = json.loads(out) if code == 0 else []
        except json.JSONDecodeError:
            roles = []
        detail.append(f"{c}={len(roles)}")
        if not any(r.startswith("Storage Blob Data") for r in roles):
            rbac_ok = False
    check("7", "RBAC least-privilege per container", rbac_ok, " ".join(detail))

    msis = []
    for res, url in (
        ("adf", f"{BASE}/Microsoft.DataFactory/factories/adf-projectcloud?api-version=2018-06-01"),
        ("synapse", f"{BASE}/Microsoft.Synapse/workspaces/ws-projectcloud?api-version=2021-06-01"),
    ):
        d = rest(url)
        msis.append(f"{res}={d.get('identity', {}).get('type')}")
    check("7", "managed identity aktif", all("SystemAssigned" in m for m in msis),
          ", ".join(msis))

    # Poin 8 - Observabilitas & biaya
    body = json.dumps({"query": "AzureDiagnostics | summarize c=count() by Category, ResourceProvider"})
    code, out = run(["az", "rest", "--method", "post", "--url",
                     f"https://api.loganalytics.io/v1/workspaces/{LAW}/query?api-version=2020-08-01",
                     "--body", body])
    cats = {}
    try:
        for table in json.loads(out).get("tables", []):
            cols = [c["name"] for c in table["columns"]]
            for row in table.get("rows", []):
                rec = dict(zip(cols, row))
                cats[rec.get("Category")] = rec.get("c")
    except (json.JSONDecodeError, KeyError):
        pass
    check("8", "log terpusat di Log Analytics", len(cats) >= 3,
          ", ".join(f"{k}={v}" for k, v in sorted(cats.items(), key=lambda x: -x[1])))

    bud = rest(f"https://management.azure.com/subscriptions/{SUB}/providers/"
               f"Microsoft.Consumption/budgets/budget-rg-projectcloud?api-version=2023-05-01")
    bprops = bud.get("properties", {})
    notif = bprops.get("notifications") or {}
    spend = (bprops.get("currentSpend") or {}).get("amount")
    check("8", "budget + alert terpasang",
          bprops.get("amount") == 50 and len(notif) >= 3,
          f"amount={bprops.get('amount')} EUR spend={spend} "
          f"forecast={(bprops.get('forecastSpend') or {}).get('amount')} "
          f"alerts={sorted(notif)}")

    # Poin 9 - Dokumentasi
    docs = ["docs/bab3_dan_bab4_laporan.md", "docs/cloud_architecture.md",
            "docs/inventaris_azure_projectcloud.md", "docs/compliance_data_governance.md",
            "docs/_archive/data_distribution_policy.md",
            "README.md", "requirements.txt"]
    missing = [d for d in docs if not os.path.exists(d)]
    check("9", "dokumentasi inti lengkap", not missing,
          f"{len(docs) - len(missing)}/{len(docs)} berkas ada"
          + (f" missing={missing}" if missing else ""))

    failed = [r for r in results if not r[2]]
    print("\n" + "=" * 64)
    print(f"TOTAL {len(results)} | PASS {len(results) - len(failed)} | FAIL {len(failed)}")
    if failed:
        for point, name, _, detail in failed:
            print(f"  GAGAL Poin {point}: {name} :: {detail}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
