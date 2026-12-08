"""Validasi artefak deploy (ADF + Synapse) sebelum dikirim ke Azure.

RPS C.2 menuntut CI/CD yang "terbukti berjalan tanpa error saat
diverifikasi dosen". Pemeriksaan ini menangkap kelas kesalahan yang
tidak terlihat dari pytest: pipeline ADF yang parameter activity-nya tidak
cocok dengan sel parameter notebook, trigger yang menunjuk pipeline yang
tidak ada, atau notebook yang di-commit berbeda dari hasil generator.

Pemeriksaan yang dilakukan:
  1. Semua JSON di `azure/adf/` bisa di-parse.
  2. Setiap pipeline punya activity dan linkedServiceName yang terisi.
  3. Setiap activity `SynapseNotebook` yang mengirim `parameters` punya
     kunci parameter yang sama dengan sel bertag `parameters` di notebook
     yang ditunjuk.
  4. Setiap trigger menunjuk pipeline yang ada di repo.
  5. Notebook hasil generator (`scripts/build_nb_*.py`) identik dengan
     file yang di-commit di `azure/synapse/notebooks/`.

Exit code != 0 kalau ada pemeriksaan yang gagal.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADF_DIR = ROOT / "azure" / "adf"
NOTEBOOK_DIR = ROOT / "azure" / "synapse" / "notebooks"
NOTEBOOK_BUILDERS = {
    "nb_silver_stream": ROOT / "scripts" / "build_nb_silver_stream.py",
    "nb_ml_spark_mlflow": ROOT / "scripts" / "build_nb_silver_stream.py",
}


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def notebook_parameter_keys(path: Path) -> set[str] | None:
    """Kunci parameter yang declares sel bertag `parameters` di notebook.

    None kalau notebook tidak punya sel bertag `parameters`.
    """
    nb = load_json(path)
    for cell in nb.get("cells", []):
        tags = (cell.get("metadata") or {}).get("tags") or []
        if "parameters" in tags:
            keys: set[str] = set()
            for line in "".join(cell.get("source", [])).splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                name, sep, _ = stripped.partition("=")
                name = name.strip()
                if sep and name.isidentifier():
                    keys.add(name)
            return keys
    return None


def check_json_parse(errors: list[str]) -> None:
    for path in sorted(ADF_DIR.rglob("*.json")):
        try:
            load_json(path)
        except json.JSONDecodeError as exc:
            errors.append(f"{path.relative_to(ROOT)}: JSON tidak valid - {exc}")


def check_pipelines(errors: list[str]) -> dict[str, dict]:
    pipelines: dict[str, dict] = {}
    for path in sorted((ADF_DIR / "pipeline").glob("*.json")):
        doc = load_json(path)
        name = doc.get("name") or path.stem
        pipelines[name] = doc
        activities = doc.get("properties", {}).get("activities") or []
        if not activities:
            errors.append(f"{path.relative_to(ROOT)}: tidak ada activity")
        for activity in activities:
            if not activity.get("linkedServiceName"):
                errors.append(
                    f"{path.relative_to(ROOT)}: activity {activity.get('name')} "
                    "tidak punya linkedServiceName"
                )
    return pipelines


def check_notebook_parameters(
    pipelines: dict[str, dict], errors: list[str]
) -> None:
    for name, doc in pipelines.items():
        for activity in doc.get("properties", {}).get("activities") or []:
            if activity.get("type") != "SynapseNotebook":
                continue
            params = activity.get("typeProperties", {}).get("parameters") or {}
            if not params:
                continue
            notebook = activity.get("typeProperties", {}).get("notebook", {})
            ref = notebook.get("referenceName", {})
            ref_name = ref.get("value") if isinstance(ref, dict) else None
            if not ref_name:
                errors.append(
                    f"pipeline {name}: activity {activity.get('name')} "
                    "tidak punya referenceName notebook"
                )
                continue
            nb_path = NOTEBOOK_DIR / f"{ref_name}.ipynb"
            if not nb_path.exists():
                errors.append(
                    f"pipeline {name}: notebook {ref_name} tidak ada di {nb_path}"
                )
                continue
            declared = notebook_parameter_keys(nb_path)
            if declared is None:
                errors.append(
                    f"pipeline {name}: notebook {ref_name} tidak punya sel "
                    "bertag `parameters`, jadi parameter pipeline tidak pernah "
                    "sampai ke job"
                )
                continue
            missing = set(params) - declared
            if missing:
                errors.append(
                    f"pipeline {name}: activity {activity.get('name')} mengirim "
                    f"parameter {sorted(missing)} yang tidak dideklarasikan di "
                    f"sel parameters notebook {ref_name}"
                )


def check_triggers(pipelines: dict[str, dict], errors: list[str]) -> None:
    for path in sorted((ADF_DIR / "trigger").glob("*.json")):
        doc = load_json(path)
        trigger_name = doc.get("name") or path.stem
        for entry in doc.get("properties", {}).get("pipelines") or []:
            ref = (entry.get("pipelineReference") or {}).get("referenceName")
            if ref not in pipelines:
                errors.append(
                    f"trigger {trigger_name}: pipeline {ref} tidak ada di repo"
                )


def check_generated_notebooks(errors: list[str]) -> None:
    for name, builder in NOTEBOOK_BUILDERS.items():
        if not builder.exists():
            continue
        proc = subprocess.run(
            [sys.executable, str(builder)],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            errors.append(
                f"generator {builder.name} gagal: {proc.stderr.strip()[:300]}"
            )
            continue
        for path in sorted(NOTEBOOK_DIR.glob(f"{name}*.ipynb")):
            git_show = subprocess.run(
                ["git", "show", f"HEAD:{path.relative_to(ROOT)}"],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            if git_show.returncode != 0:
                continue
            committed = json.loads(git_show.stdout)
            current = load_json(path)
            if committed != current:
                errors.append(
                    f"{path.relative_to(ROOT)}: berbeda dari versi yang di-commit; "
                    f"jalankan `python3 {builder.relative_to(ROOT)}` lalu commit"
                )


def main() -> int:
    errors: list[str] = []
    check_json_parse(errors)
    pipelines = check_pipelines(errors)
    check_notebook_parameters(pipelines, errors)
    check_triggers(pipelines, errors)
    check_generated_notebooks(errors)

    if errors:
        print("GAGAL: artefak deploy tidak konsisten")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(
        "OK: {} pipeline, {} trigger, notebook parameter sinkron".format(
            len(pipelines), len(list((ADF_DIR / "trigger").glob("*.json")))
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
