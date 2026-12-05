"""Human-approval promotion tool for the IHPR Champion model.

This module is **never** imported or invoked by ``ml.retraining`` /
``ml.retraining_cycles``. Promotion is an explicit, manual act: a human runs
this CLI (locally or through the ``promote-pr`` job of the ``retraining``
workflow), states who approves and why, and only then are the Challenger
artifacts copied over the Champion artifacts.

Safety rules enforced here:

1. The candidate directory must contain a ``candidate_registry.json`` with an
   entry for **every** supported horizon (1, 2, 4).
2. Every referenced artifact must exist and be loadable with ``joblib.load``.
3. A candidate whose ``auto_promoted`` flag is true is refused outright
   (auto-promotion must never happen).
4. A candidate whose test MAE is worse than the Champion MAE for a horizon by
   more than 2% is refused.
5. The previous Champion (``registry.json`` + ``model_h*.joblib``) is backed up
   under ``<models-dir>/champion_backups/<timestamp>/`` before anything is
   overwritten.
6. ``promotion_history`` is only ever appended to, never rewritten.
7. ``--dry-run`` prints the plan and writes nothing.

The tool never fits a model. It only copies existing Challenger artifacts and
rewrites the registry metadata.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib

# Horizons supported by the Prediction API (prediction_api/config.py).
VALID_HORIZONS: tuple[int, ...] = (1, 2, 4)

# Categorical columns appended after the numeric block in every feature list.
CAT_COLS: tuple[str, ...] = ("geography_code", "building_type")

# A candidate may be at most this much worse (MAE) than the Champion.
MAX_MAE_REGRESSION_RATIO = 1.02

CANDIDATE_REGISTRY_FILENAME = "candidate_registry.json"
PROMOTION_LOG_FILENAME = "promotion_log.md"
BACKUP_DIRNAME = "champion_backups"


class PromotionRefused(Exception):
    """Raised when a promotion is rejected; the message explains why.

    ``comparison`` may carry the before/after metric table so the caller can
    print why the promotion was rejected.
    """

    def __init__(self, message: str, comparison: list[dict[str, Any]] | None = None) -> None:
        super().__init__(message)
        self.comparison = comparison or []


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _metric(entry: dict[str, Any], *names: str) -> float | None:
    """Return the first numeric metric found under ``names``.

    The Champion registry historically stores ``mae``/``rmse``/``mape_pct``
    while a candidate registry stores ``test_mae``/``test_rmse``/``test_mape_pct``
    (see ``ml/train.py`` vs ``ml/retraining.py``). Both spellings are accepted.
    """
    for name in names:
        value = entry.get(name)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return float(value)
    return None


def _resolve_artifact(candidate_dir: Path, entry: dict[str, Any], horizon: int) -> Path | None:
    """Resolve the artifact file of a candidate horizon entry.

    Preference order: ``<candidate_dir>/model_h<h>.joblib``, then
    ``<candidate_dir>/<artifact_path>``, then ``<cwd>/<artifact_path>``, then the
    raw path (absolute). Returns ``None`` when nothing exists on disk.
    """
    raw = entry.get("artifact_path")
    candidates: list[Path] = [candidate_dir / f"model_h{horizon}.joblib"]
    if isinstance(raw, str) and raw:
        raw_path = Path(raw)
        if raw_path.is_absolute():
            candidates.append(raw_path)
        else:
            candidates.append(candidate_dir / raw_path)
            candidates.append(Path.cwd() / raw_path)
            candidates.append(candidate_dir / raw_path.name)
    for path in candidates:
        if path.is_file():
            return path
    return None


def _artifact_path_string(models_dir: Path, horizon: int) -> str:
    """Registry-style path of a Champion artifact.

    The convention in the committed registry is repo-root relative
    (``models/ihpr/model_h1.joblib``). A relative ``models_dir`` is therefore
    used verbatim; an absolute ``models_dir`` is made relative to the current
    working directory when possible and kept absolute otherwise. Consumers such
    as ``prediction_api/model_loader.py`` resolve the file inside their own
    ``models_dir`` and only use the file name.
    """
    models_dir = Path(models_dir)
    name = f"model_h{horizon}.joblib"
    if not models_dir.is_absolute():
        return f"{models_dir.as_posix()}/{name}"
    try:
        rel = models_dir.resolve().relative_to(Path.cwd().resolve())
    except ValueError:
        return f"{models_dir.as_posix()}/{name}"
    return f"{rel.as_posix()}/{name}"


def _numeric_cols(feature_cols: list[str]) -> list[str]:
    """Numeric part of a feature list (numeric block + categorical block)."""
    return [c for c in feature_cols if c not in CAT_COLS]


def load_candidate_registry(candidate_dir: Path) -> dict[str, Any]:
    """Read and shallow-validate ``candidate_registry.json`` of a candidate dir."""
    candidate_dir = Path(candidate_dir)
    if not candidate_dir.is_dir():
        raise PromotionRefused(f"Kandidat bukan direktori: {candidate_dir.as_posix()}")

    registry_path = candidate_dir / CANDIDATE_REGISTRY_FILENAME
    if not registry_path.is_file():
        raise PromotionRefused(
            f"{CANDIDATE_REGISTRY_FILENAME} tidak ditemukan di {candidate_dir.as_posix()}"
        )

    try:
        candidate = json.loads(registry_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PromotionRefused(f"{registry_path.as_posix()} bukan JSON valid: {exc}") from exc

    if not isinstance(candidate, dict):
        raise PromotionRefused(f"{registry_path.as_posix()} harus berisi objek JSON")

    if candidate.get("auto_promoted") is True:
        raise PromotionRefused(
            "Kandidat menandai auto_promoted=true. Promosi otomatis dilarang; "
            "jalankan ulang kandidat tanpa flag auto-promosi."
        )

    models = candidate.get("models")
    if not isinstance(models, dict) or not models:
        raise PromotionRefused(f"{registry_path.as_posix()} tidak punya bagian 'models'")

    missing = [h for h in VALID_HORIZONS if str(h) not in models]
    if missing:
        raise PromotionRefused(
            "Kandidat tidak lengkap: horizon "
            + ", ".join(f"h={h}" for h in missing)
            + f" tidak ada di candidate_registry.json (butuh h=1, h=2, h=4). Tidak ada promosi."
        )

    return candidate


def validate_candidate_artifacts(
    candidate_dir: Path, candidate: dict[str, Any]
) -> dict[int, Path]:
    """Check that every horizon artifact exists and is loadable via joblib."""
    candidate_dir = Path(candidate_dir)
    models = candidate["models"]
    resolved: dict[int, Path] = {}

    for horizon in VALID_HORIZONS:
        entry = models[str(horizon)]
        if not isinstance(entry, dict):
            raise PromotionRefused(f"Entri kandidat h={horizon} bukan objek JSON")

        artifact = _resolve_artifact(candidate_dir, entry, horizon)
        if artifact is None:
            raise PromotionRefused(
                f"Artefak model untuk h={horizon} tidak ditemukan di {candidate_dir.as_posix()}"
            )

        try:
            loaded = joblib.load(artifact)
        except Exception as exc:  # noqa: BLE001 - any unpickling error must block promotion
            raise PromotionRefused(
                f"Artefak h={horizon} ({artifact.as_posix()}) gagal dimuat dengan joblib.load: {exc}"
            ) from exc

        if loaded is None:
            raise PromotionRefused(f"Artefak h={horizon} ({artifact.as_posix()}) kosong")

        resolved[horizon] = artifact

    return resolved


def compare_candidate_to_champion(
    candidate: dict[str, Any], champion_registry: dict[str, Any]
) -> list[dict[str, Any]]:
    """Build the before/after metric comparison table (list of row dicts)."""
    champion_models = champion_registry.get("models", {})
    candidate_models = candidate.get("models", {})
    rows: list[dict[str, Any]] = []

    for horizon in VALID_HORIZONS:
        champ = champion_models.get(str(horizon)) or {}
        cand = candidate_models.get(str(horizon)) or {}

        champ_mae = _metric(champ, "mae", "test_mae")
        champ_rmse = _metric(champ, "rmse", "test_rmse")
        cand_mae = _metric(cand, "test_mae", "mae")
        cand_rmse = _metric(cand, "test_rmse", "rmse")

        ratio: float | None = None
        if champ_mae and cand_mae is not None and champ_mae > 0:
            ratio = cand_mae / champ_mae

        rows.append(
            {
                "horizon": horizon,
                "champion_config_id": champ.get("config_id"),
                "candidate_config_id": cand.get("config_id"),
                "champion_mae": champ_mae,
                "champion_rmse": champ_rmse,
                "candidate_mae": cand_mae,
                "candidate_rmse": cand_rmse,
                "mae_ratio": ratio,
                "mae_delta_pct": None if ratio is None else (ratio - 1.0) * 100.0,
                "verdict": _verdict(ratio),
            }
        )

    return rows


def _verdict(ratio: float | None) -> str:
    if ratio is None:
        return "tidak bisa dibandingkan"
    if ratio > MAX_MAE_REGRESSION_RATIO:
        return "MENGAWAL (MAE lebih buruk >2%)"
    if ratio < 1.0:
        return "LEBIH BAIK"
    return "SETARA/BURUK (<=2%)"


def format_comparison_table(rows: list[dict[str, Any]]) -> str:
    """Human-readable comparison table used for console output and reports."""
    header = (
        "| Horizon | Champion MAE / RMSE | Kandidat MAE / RMSE | Rasio MAE | Delta MAE | Verdict |"
    )
    sep = "|---|---|---|---|---|---|"
    lines = [header, sep]
    for row in rows:
        champ_mae = "n/a" if row["champion_mae"] is None else f"{row['champion_mae']:.6f}"
        champ_rmse = "n/a" if row["champion_rmse"] is None else f"{row['champion_rmse']:.6f}"
        cand_mae = "n/a" if row["candidate_mae"] is None else f"{row['candidate_mae']:.6f}"
        cand_rmse = "n/a" if row["candidate_rmse"] is None else f"{row['candidate_rmse']:.6f}"
        ratio = "n/a" if row["mae_ratio"] is None else f"{row['mae_ratio']:.4f}"
        delta = "n/a" if row["mae_delta_pct"] is None else f"{row['mae_delta_pct']:+.2f}%"
        lines.append(
            f"| h={row['horizon']} | {champ_mae} / {champ_rmse} | {cand_mae} / {cand_rmse} | "
            f"{ratio} | {delta} | {row['verdict']} |"
        )
    return "\n".join(lines)


def enforce_mae_regression_guard(rows: list[dict[str, Any]]) -> None:
    """Refuse the promotion when a horizon regresses by more than 2% in MAE."""
    offenders = [
        r for r in rows if r["mae_ratio"] is not None and r["mae_ratio"] > MAX_MAE_REGRESSION_RATIO
    ]
    if not offenders:
        return

    details = ", ".join(
        f"h={r['horizon']} (kandidat {r['candidate_mae']:.6f} vs champion {r['champion_mae']:.6f}, "
        f"rasio {r['mae_ratio']:.4f} > {MAX_MAE_REGRESSION_RATIO})"
        for r in offenders
    )
    raise PromotionRefused(
        "MAE kandidat lebih buruk daripada champion lebih dari 2% pada: "
        + details
        + ". Promosi ditolak.",
        comparison=rows,
    )


def build_promoted_model_entry(
    candidate_entry: dict[str, Any],
    champion_entry: dict[str, Any],
    horizon: int,
    models_dir: Path,
) -> dict[str, Any]:
    """Build the new registry entry for a horizon.

    The Champion registry stores ``mae``/``rmse``/``mape_pct`` (read by
    ``prediction_api/service.py``) while the candidate registry stores
    ``test_mae``/``test_rmse``/``test_mape_pct``. Both spellings are written so
    that either consumer keeps working.
    """
    merged: dict[str, Any] = dict(champion_entry)

    for key in (
        "horizon",
        "experiment",
        "target_mode",
        "model_name",
        "config_id",
        "params",
        "selected_by",
        "cv_mean_mae",
        "cv_mean_rmse",
        "n_eval",
    ):
        if key in candidate_entry:
            merged[key] = candidate_entry[key]

    merged["horizon"] = horizon
    merged["artifact_path"] = _artifact_path_string(models_dir, horizon)

    feature_cols = candidate_entry.get("feature_cols")
    if isinstance(feature_cols, list) and feature_cols:
        merged["feature_cols"] = list(feature_cols)
        merged["num_cols"] = _numeric_cols(list(feature_cols))
    elif "feature_cols" not in merged:
        raise PromotionRefused(f"Kandidat h={horizon} tidak punya feature_cols")

    cand_mae = _metric(candidate_entry, "test_mae", "mae")
    cand_rmse = _metric(candidate_entry, "test_rmse", "rmse")
    cand_mape = _metric(candidate_entry, "test_mape_pct", "mape_pct")
    if cand_mae is None:
        raise PromotionRefused(f"Kandidat h={horizon} tidak punya metrik test MAE")

    merged["test_mae"] = cand_mae
    merged["test_rmse"] = cand_rmse
    merged["test_mape_pct"] = cand_mape
    merged["mae"] = cand_mae
    merged["rmse"] = cand_rmse
    merged["mape_pct"] = cand_mape

    if "model_key" not in candidate_entry:
        merged["model_key"] = (
            f"h{horizon}__{merged.get('experiment')}__{merged.get('target_mode')}"
            f"__{merged.get('config_id')}"
        )

    # CV fold details describe the Champion's own CV run. Keep them only when
    # the promoted configuration is identical to the Champion configuration.
    same_config = candidate_entry.get("config_id") == champion_entry.get("config_id")
    if not same_config:
        merged.pop("cv_fold_details", None)
        if "cv_n_folds" not in candidate_entry:
            merged.pop("cv_n_folds", None)

    return merged


def render_promotion_log_entry(history_entry: dict[str, Any]) -> str:
    """Render one promotion as a human-readable Markdown block."""
    rows = history_entry["horizons"]
    lines = [
        f"## Promosi {history_entry['timestamp_utc']} — {history_entry['candidate_id']}",
        "",
        f"- **Disetujui oleh:** {history_entry['approved_by']}",
        f"- **Catatan persetujuan:** {history_entry['approval_note']}",
        f"- **Direktori kandidat:** `{history_entry['candidate_dir']}`",
        f"- **Timestamp backup Champion:** `{history_entry['backup_dir']}`",
        f"- **SHA256 registry sebelum promosi:** `{history_entry['previous_registry_sha256']}`",
        "",
        "| Horizon | MAE Champion (sebelum) | MAE Kandidat (sesudah) | RMSE Champion | RMSE Kandidat | Config Champion | Config Kandidat |",
        "|---|---|---|---|---|---|---|",
    ]
    for horizon in sorted(rows, key=lambda h: int(h)):
        row = rows[horizon]
        before = row["before"]
        after = row["after"]
        lines.append(
            f"| h={horizon} | {before.get('mae')} | {after.get('mae')} | "
            f"{before.get('rmse')} | {after.get('rmse')} | "
            f"`{before.get('config_id')}` | `{after.get('config_id')}` |"
        )
    lines.append("")
    return "\n".join(lines)


def promote(
    candidate_dir: Path,
    registry_path: Path,
    models_dir: Path,
    approval_note: str,
    approved_by: str,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Execute (or simulate) a human-approved promotion.

    Returns a summary dict. Raises :class:`PromotionRefused` when the promotion
    must not happen.
    """
    candidate_dir = Path(candidate_dir)
    registry_path = Path(registry_path)
    models_dir = Path(models_dir)

    candidate = load_candidate_registry(candidate_dir)
    artifacts = validate_candidate_artifacts(candidate_dir, candidate)

    if not registry_path.is_file():
        raise PromotionRefused(f"Registry Champion tidak ditemukan: {registry_path.as_posix()}")
    try:
        champion_registry = json.loads(registry_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PromotionRefused(f"Registry Champion bukan JSON valid: {exc}") from exc

    champion_models = champion_registry.get("models", {})
    missing_champion = [h for h in VALID_HORIZONS if str(h) not in champion_models]
    if missing_champion:
        raise PromotionRefused(
            "Registry Champion tidak lengkap: horizon "
            + ", ".join(f"h={h}" for h in missing_champion)
            + " tidak ada."
        )

    rows = compare_candidate_to_champion(candidate, champion_registry)
    enforce_mae_regression_guard(rows)

    candidate_id = str(candidate.get("candidate_id") or candidate_dir.name)
    previous_registry_sha256 = _sha256_file(registry_path)
    stamp = _utc_stamp()
    backup_dir = models_dir / BACKUP_DIRNAME / stamp
    timestamp_utc = _utc_now_iso()

    new_models: dict[str, Any] = {}
    for horizon in VALID_HORIZONS:
        new_models[str(horizon)] = build_promoted_model_entry(
            candidate["models"][str(horizon)],
            champion_models[str(horizon)],
            horizon,
            models_dir,
        )

    history_entry: dict[str, Any] = {
        "timestamp_utc": timestamp_utc,
        "approved_by": approved_by,
        "approval_note": approval_note,
        "candidate_id": candidate_id,
        "candidate_dir": candidate_dir.as_posix(),
        "previous_registry_sha256": previous_registry_sha256,
        "backup_dir": backup_dir.as_posix(),
        "horizons": {},
    }
    for row in rows:
        horizon = row["horizon"]
        new_entry = new_models[str(horizon)]
        history_entry["horizons"][str(horizon)] = {
            "before": {
                "mae": row["champion_mae"],
                "rmse": row["champion_rmse"],
                "config_id": row["champion_config_id"],
                "artifact_path": champion_models[str(horizon)].get("artifact_path"),
            },
            "after": {
                "mae": row["candidate_mae"],
                "rmse": row["candidate_rmse"],
                "config_id": row["candidate_config_id"],
                "artifact_path": new_entry.get("artifact_path"),
            },
        }

    new_registry = dict(champion_registry)
    new_registry["models"] = new_models
    new_registry["promoted_at_utc"] = timestamp_utc
    new_registry["promoted_by"] = approved_by
    if candidate.get("target_vintage"):
        new_registry["target_vintage"] = candidate["target_vintage"]
    if candidate.get("selection_method"):
        new_registry["selection_method"] = candidate["selection_method"]

    history = list(new_registry.get("promotion_history") or [])
    history.append(history_entry)
    new_registry["promotion_history"] = history

    plan = {
        "dry_run": dry_run,
        "candidate_id": candidate_id,
        "candidate_dir": candidate_dir.as_posix(),
        "approved_by": approved_by,
        "approval_note": approval_note,
        "timestamp_utc": timestamp_utc,
        "backup_dir": backup_dir.as_posix(),
        "registry_path": registry_path.as_posix(),
        "previous_registry_sha256": previous_registry_sha256,
        "new_registry_sha256": hashlib.sha256(
            json.dumps(new_registry, indent=2, ensure_ascii=False).encode("utf-8")
        ).hexdigest(),
        "artifacts": {str(h): artifacts[h].as_posix() for h in VALID_HORIZONS},
        "comparison": rows,
    }

    if dry_run:
        return plan

    # 1. Backup the current Champion.
    backup_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(registry_path, backup_dir / registry_path.name)
    for horizon in VALID_HORIZONS:
        champion_artifact = models_dir / f"model_h{horizon}.joblib"
        if champion_artifact.is_file():
            shutil.copy2(champion_artifact, backup_dir / champion_artifact.name)

    # 2. Copy Challenger artifacts over the Champion artifacts.
    models_dir.mkdir(parents=True, exist_ok=True)
    for horizon in VALID_HORIZONS:
        target = models_dir / f"model_h{horizon}.joblib"
        shutil.copy2(artifacts[horizon], target)

    # 3. Rewrite the registry (promotion_history only ever grows).
    registry_path.write_text(
        json.dumps(new_registry, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # 4. Append to the human-readable promotion log.
    log_path = models_dir / PROMOTION_LOG_FILENAME
    if not log_path.exists():
        log_path.write_text(
            "# Log Promosi Model IHPR (Champion -> Challenger)\n\n"
            "Setiap entri dicatat oleh `python -m ml.promote` (promosi manual dengan "
            "persetujuan manusia). Otomasi tidak pernah Promoting Champion.\n\n",
            encoding="utf-8",
        )
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(render_promotion_log_entry(history_entry))
        handle.write("\n")

    plan["promotion_log_path"] = log_path.as_posix()
    return plan


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Promosi Champion -> Challenger dengan persetujuan manusia. "
            "Tool ini tidak pernah dipanggil otomatis oleh ml.retraining."
        )
    )
    parser.add_argument(
        "--candidate-dir",
        type=Path,
        required=True,
        help="Direktori kandidat yang berisi candidate_registry.json dan model_h*.joblib.",
    )
    parser.add_argument(
        "--registry",
        type=Path,
        default=Path("models/ihpr/registry.json"),
        help="Path registry Champion (default: models/ihpr/registry.json).",
    )
    parser.add_argument(
        "--models-dir",
        type=Path,
        default=Path("models/ihpr"),
        help="Direktori model Champion (default: models/ihpr).",
    )
    parser.add_argument(
        "--approval-note",
        type=str,
        required=True,
        help="Catatan persetujuan manusia (dipakai di jejak audit).",
    )
    parser.add_argument(
        "--approved-by",
        type=str,
        required=True,
        help="Nama orang yang menyetujui promosi.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Tampilkan rencana perubahan tanpa menulis file apa pun.",
    )
    args = parser.parse_args(argv)

    try:
        plan = promote(
            candidate_dir=args.candidate_dir,
            registry_path=args.registry,
            models_dir=args.models_dir,
            approval_note=args.approval_note,
            approved_by=args.approved_by,
            dry_run=args.dry_run,
        )
    except PromotionRefused as exc:
        print(f"[PROMOTE] DITOLAK: {exc}", file=sys.stderr)
        if exc.comparison:
            print("\nPerbandingan metrik (Champion -> Kandidat):", file=sys.stderr)
            print(format_comparison_table(exc.comparison), file=sys.stderr)
        return 2

    prefix = "[PROMOTE] DRY-RUN" if args.dry_run else "[PROMOTE] OK"
    print(f"{prefix} kandidat={plan['candidate_id']} disetujui_oleh={plan['approved_by']}")
    print(f"{prefix} backup champion -> {plan['backup_dir']}")
    for horizon, artifact in sorted(plan["artifacts"].items()):
        print(f"{prefix} salin artefak h={horizon}: {artifact} -> {args.models_dir.as_posix()}/model_h{horizon}.joblib")
    print(f"{prefix} registry: {plan['registry_path']} (sha256 sebelum {plan['previous_registry_sha256'][:16]}...)")
    print(f"{prefix} sha256 registry baru: {plan['new_registry_sha256'][:16]}...")
    if not args.dry_run:
        print(f"{prefix} log promosi: {plan.get('promotion_log_path')}")
    print("\nPerbandingan metrik (Champion -> Kandidat):")
    print(format_comparison_table(plan["comparison"]))
    if args.dry_run:
        print("\n[PROMOTE] DRY-RUN selesai: tidak ada file yang ditulis.")
    else:
        print(
            "\n[PROMOTE] Promosi selesai. Merge PR tetap merupakan persetujuan final manusia."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
