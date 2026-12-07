"""Kumpulkan bukti eksekusi pipeline Azure untuk laporan.

Mengambil:
  - status run ADF terakhir beserta status tiap activity
  - isi container ADLS (jumlah blob + daftar nama)
  - konfigurasi Spark pool (jumlah node, auto-pause)
  - state trigger ADF
  - daftar role assignment pada storage

Contoh:
    python3 scripts/capture_cloud_evidence.py --out data/audit/cloud/azure_evidence.json
"""

from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

RG = "rg-projectcloud"
FACTORY = "adf-projectcloud"
ACCOUNT = "stgprojectcloud"
WORKSPACE = "ws-projectcloud"
POOL = "sparkpc"
CONTAINERS = ("bronze", "processed", "metadata", "silver", "gold", "audit")


def az(*args: str) -> str:
    proc = subprocess.run(["az", *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"az {' '.join(args[:3])} gagal: {proc.stderr.strip()[:300]}")
    return proc.stdout.strip()


def az_json(*args: str, default=None):
    try:
        out = az(*args, "-o", "json")
    except RuntimeError:
        return default
    if not out:
        return default
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return default


def collect_runs(runs_file: Path) -> list[dict]:
    registry = json.loads(runs_file.read_text())
    result = []
    for entry in registry.get("runs", []):
        run_id = entry["run_id"]
        acts = az_json(
            "datafactory", "activity-run", "query-by-pipeline-run",
            "--factory-name", FACTORY,
            "--resource-group", RG,
            "--run-id", run_id,
            "--last-updated-after", "2020-01-01T00:00:00Z",
            "--last-updated-before", "2030-01-01T00:00:00Z",
            default=[],
        ) or []
        if isinstance(acts, dict):
            acts = acts.get("value") or []
        statuses = [a.get("status") for a in acts]
        overall = "Succeeded"
        if "Failed" in statuses:
            overall = "Failed"
        elif any(s in ("InProgress", "Queued") for s in statuses):
            overall = "InProgress"
        result.append({
            "pipeline": entry.get("pipeline"),
            "run_id": run_id,
            "status": overall,
            "note": entry.get("note"),
            "activities": [
                {
                    "name": a.get("activityName"),
                    "status": a.get("status"),
                    "start": a.get("startTime"),
                    "end": a.get("endTime"),
                }
                for a in sorted(acts, key=lambda x: str(x.get("startTime") or ""))
            ],
        })
    return result


def arm_url(suffix: str) -> str:
    sub = (az_json("account", "show", default={}) or {}).get("id")
    return (
        f"https://management.azure.com/subscriptions/{sub}/resourceGroups/{RG}"
        f"/providers/Microsoft.DataFactory/factories/{FACTORY}/{suffix}"
        f"?api-version=2018-06-01"
    )


def collect_blobs() -> dict:
    out = {}
    for c in CONTAINERS:
        blobs = az_json(
            "storage", "blob", "list",
            "--account-name", ACCOUNT,
            "--container-name", c,
            "--auth-mode", "login",
            default=[],
        ) or []
        names = sorted(b.get("name") for b in blobs if b.get("name"))
        stamps = {
            b.get("name"): ((b.get("properties") or {}).get("lastModified") or b.get("lastModified"))
            for b in blobs if b.get("name")
        }
        out[c] = {"blob_count": len(names), "blobs": names,
                  "last_modified": {k: v for k, v in sorted(stamps.items()) if k}}
    return out


def collect_pool() -> dict:
    # `az synapse spark pool show` mengembalikan properti datar (tanpa
    # pembungkus "properties"), jadi field dibaca dari level teratas.
    pool = az_json(
        "synapse", "spark", "pool", "show",
        "-n", POOL,
        "--workspace-name", WORKSPACE,
        "-g", RG,
        default={},
    ) or {}
    return {
        "name": POOL,
        "provisioning_state": pool.get("provisioningState"),
        "node_count": pool.get("nodeCount"),
        "node_size": pool.get("nodeSize"),
        "auto_pause": (pool.get("autoPause") or {}).get("enabled"),
        "auto_pause_delay_minutes": (pool.get("autoPause") or {}).get("delayInMinutes"),
        "auto_scale": (pool.get("autoScale") or {}).get("enabled"),
        "spark_version": pool.get("sparkVersion"),
        "last_succeeded_timestamp": pool.get("lastSucceededTimestamp"),
    }


def collect_triggers() -> list[dict]:
    triggers = az_json(
        "datafactory", "trigger", "list",
        "--factory-name", FACTORY,
        "--resource-group", RG,
        default=[],
    ) or []
    out = []
    for t in triggers:
        name = t.get("name")
        # State trigger hanya ada di runtimeState (ARM), tidak di daftar.
        state = az_json(
            "rest", "--method", "get",
            "--url", arm_url(f"triggers/{name}"),
            default={},
        ) or {}
        runtime = ((state.get("properties") or {}).get("runtimeState") or {})
        if isinstance(runtime, str):
            runtime = {"state": runtime}
        out.append({
            "name": name,
            "type": t.get("type"),
            "state": runtime.get("state"),
        })
    return out


def collect_roles() -> list[dict]:
    """Role assignment di tiap container.

    `az role assignment list --scope` hanya mencocokkan scope secara persis,
    jadi assignment di level container tidak terlihat dari scope resource
    group - tiap container dicek satu per satu.
    """
    sub = (az_json("account", "show", default={}) or {}).get("id")
    out = []
    for c in CONTAINERS:
        scope = (
            f"/subscriptions/{sub}/resourceGroups/{RG}/providers/"
            f"Microsoft.Storage/storageAccounts/{ACCOUNT}/blobServices/default/containers/{c}"
        )
        for a in az_json("role", "assignment", "list", "--scope", scope, default=[]) or []:
            out.append({
                "principal": a.get("principalName") or a.get("principalId"),
                # `principalName` pada assignment managed identity bisa
                # menunjuk object id lama kalau identitasnya pernah di-recreate.
                # `principalId` selalu yang sedang hidup, jadi keduanya dicatat.
                "principal_id": a.get("principalId"),
                "role": a.get("roleDefinitionName"),
                "scope": c,
            })
    return sorted(out, key=lambda r: (r["scope"], str(r["principal"])))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="data/audit/cloud/azure_evidence.json")
    ap.add_argument("--runs-file", default="data/audit/cloud/adf_runs.json")
    args = ap.parse_args()

    doc = {
        "collected_at_utc": datetime.now(timezone.utc).isoformat(),
        "subscription_name": (az_json("account", "show", default={}) or {}).get("name"),
        "resource_group": RG,
        "storage_account": ACCOUNT,
        "spark_pool": collect_pool(),
        "triggers": collect_triggers(),
        "pipeline_runs": collect_runs(Path(args.runs_file)),
        "adls_containers": collect_blobs(),
        "storage_role_assignments": collect_roles(),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2) + "\n")
    counts = {c: v["blob_count"] for c, v in doc["adls_containers"].items()}
    gold_stamps = doc["adls_containers"].get("gold", {}).get("last_modified", {})
    newest = max((v for v in gold_stamps.values() if v), default=None)
    print("evidence ->", out)
    print("blob per container:", counts)
    print("run terakhir:", [(r["pipeline"], r["status"]) for r in doc["pipeline_runs"][-6:]])
    print("blob gold terbaru:", newest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
