"""Unit tests for the manual-approval promotion tool (ml/promote.py).

All tests operate on a synthetic candidate directory and a synthetic Champion
registry inside ``tmp_path``. The real ``models/ihpr/`` directory of the
repository is never touched.
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pytest
from sklearn.linear_model import Ridge

from ml.promote import (
    MAX_MAE_REGRESSION_RATIO,
    PromotionRefused,
    format_comparison_table,
    promote,
)

HORIZONS = (1, 2, 4)

# Snapshot Champion repo saat modul di-import, dipakai guard di bawah supaya
# test ini terbukti tidak pernah menulis ke models/ihpr/ repo.
_CHAMPION_SNAPSHOT: dict[str, bytes] = {}
_REPO_ROOT = Path(__file__).resolve().parents[1]
for _rel in (
    "models/ihpr/registry.json",
    "models/ihpr/model_h1.joblib",
    "models/ihpr/model_h2.joblib",
    "models/ihpr/model_h4.joblib",
):
    _p = _REPO_ROOT / _rel
    if _p.exists():
        _CHAMPION_SNAPSHOT[_rel] = _p.read_bytes()


def _dummy_model(seed: int = 0) -> Ridge:
    """Tiny deterministic estimator; no real training needed."""
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(20, 3))
    y = x @ np.array([1.0, -2.0, 0.5]) + 0.1
    model = Ridge(alpha=1.0)
    model.fit(x, y)
    return model


def _candidate_entry(horizon: int, mae: float, rmse: float, cfg: str = "Ridge_a1") -> dict:
    return {
        "horizon": horizon,
        "experiment": "exp2_compact_broad",
        "target_mode": "direct_level",
        "model_name": "Ridge",
        "config_id": cfg,
        "params": {"alpha": 1.0},
        "selected_by": "expanding_window_cv_train_only",
        "cv_mean_mae": round(mae * 0.9, 6),
        "cv_mean_rmse": round(rmse * 0.9, 6),
        "test_mae": mae,
        "test_rmse": rmse,
        "test_mape_pct": 0.5,
        "n_eval": 100,
        "artifact_path": f"model_h{horizon}.joblib",
        "feature_cols": [
            "index_value",
            "bi_qoq_pct",
            "bi_yoy_pct",
            "rolling_mean_bi_qoq_4q",
            "quarter_sin",
            "quarter_cos",
            "geography_code",
            "building_type",
        ],
    }


def _make_candidate(
    root: Path,
    maes: dict[int, float] | None = None,
    rmses: dict[int, float] | None = None,
    horizons: tuple[int, ...] = HORIZONS,
    auto_promoted: bool = False,
) -> Path:
    """Build a synthetic candidate directory with loadable joblib artifacts."""
    maes = maes or {h: 0.4 for h in HORIZONS}
    rmses = rmses or {h: 0.6 for h in HORIZONS}

    candidate_dir = root / "cand_test_001"
    candidate_dir.mkdir(parents=True, exist_ok=True)

    models: dict[str, dict] = {}
    for horizon in HORIZONS:
        joblib.dump(_dummy_model(horizon), candidate_dir / f"model_h{horizon}.joblib")
    for horizon in horizons:
        entry = _candidate_entry(horizon, maes[horizon], rmses[horizon])
        entry["artifact_path"] = f"cand_test_001/model_h{horizon}.joblib"
        models[str(horizon)] = entry

    candidate_registry = {
        "candidate_id": "cand_test_001",
        "created_at_utc": "2026-12-05T00:00:00+00:00",
        "target_vintage": "2026Q3",
        "selection_method": "expanding_window_cv_train_only",
        "auto_promoted": auto_promoted,
        "models": models,
    }
    (candidate_dir / "candidate_registry.json").write_text(
        json.dumps(candidate_registry, indent=2), encoding="utf-8"
    )
    return candidate_dir


def _make_champion(root: Path, maes: dict[int, float] | None = None) -> tuple[Path, Path]:
    """Build a synthetic Champion registry + artifacts."""
    maes = maes or {1: 0.5, 2: 0.5, 4: 0.5}

    models_dir = root / "models" / "ihpr"
    models_dir.mkdir(parents=True, exist_ok=True)

    models: dict[str, dict] = {}
    for horizon in HORIZONS:
        joblib.dump(_dummy_model(100 + horizon), models_dir / f"model_h{horizon}.joblib")
        models[str(horizon)] = {
            "horizon": horizon,
            "experiment": "exp2_compact_broad",
            "target_mode": "direct_level",
            "model_name": "Ridge",
            "config_id": "Ridge_a10",
            "params": {"alpha": 10.0},
            "model_key": f"h{horizon}__exp2_compact_broad__direct_level__Ridge_a10",
            "selected_by": "expanding_window_cv_train_only",
            "cv_mean_mae": 0.45,
            "cv_mean_rmse": 0.55,
            "cv_n_folds": 4,
            "cv_fold_details": [{"val_target_period": "2025Q1", "mae": 0.4}],
            "feature_cols": [
                "index_value",
                "bi_qoq_pct",
                "bi_yoy_pct",
                "rolling_mean_bi_qoq_4q",
                "quarter_sin",
                "quarter_cos",
                "geography_code",
                "building_type",
            ],
            "num_cols": [
                "index_value",
                "bi_qoq_pct",
                "bi_yoy_pct",
                "rolling_mean_bi_qoq_4q",
                "quarter_sin",
                "quarter_cos",
            ],
            "n_eval": 100,
            "mae": maes[horizon],
            "rmse": maes[horizon] * 1.2,
            "mape_pct": 0.4,
            "artifact_path": f"models/ihpr/model_h{horizon}.joblib",
        }

    registry = {
        "created_at_utc": "2026-11-29T17:24:32+00:00",
        "target_vintage": "2026Q3",
        "selection_method": "expanding_window_cv_train_only",
        "models": models,
    }
    registry_path = models_dir / "registry.json"
    registry_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    return registry_path, models_dir


def _run(candidate_dir: Path, registry_path: Path, models_dir: Path, **kwargs) -> dict:
    return promote(
        candidate_dir=candidate_dir,
        registry_path=registry_path,
        models_dir=models_dir,
        approval_note=kwargs.pop("approval_note", "Catatan uji"),
        approved_by=kwargs.pop("approved_by", "Tester"),
        **kwargs,
    )


class TestSuccessfulPromotion:
    def test_updates_registry_copies_files_writes_log_and_appends_history(self, tmp_path: Path) -> None:
        candidate_dir = _make_candidate(tmp_path, maes={1: 0.40, 2: 0.55, 4: 0.70})
        registry_path, models_dir = _make_champion(tmp_path, maes={1: 0.50, 2: 0.60, 4: 0.80})

        champion_bytes = {
            h: (models_dir / f"model_h{h}.joblib").read_bytes() for h in HORIZONS
        }

        plan = _run(candidate_dir, registry_path, models_dir)

        # Registry now reflects the challenger metrics and artifact paths.
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        for horizon in HORIZONS:
            entry = registry["models"][str(horizon)]
            assert entry["config_id"] == "Ridge_a1"
            assert entry["artifact_path"].endswith(f"model_h{horizon}.joblib")
            assert entry["artifact_path"].startswith(models_dir.as_posix())
            assert entry["feature_cols"][0] == "index_value"
            assert entry["test_mae"] == pytest.approx(
                {1: 0.40, 2: 0.55, 4: 0.70}[horizon]
            )
            # Champion spelling of the metric is preserved for the API.
            assert entry["mae"] == pytest.approx(entry["test_mae"])
            assert entry["rmse"] == pytest.approx(entry["test_rmse"])
            assert entry["mape_pct"] == pytest.approx(entry["test_mape_pct"])

        # Artifacts were replaced by the challenger artifacts.
        for horizon in HORIZONS:
            new_bytes = (models_dir / f"model_h{horizon}.joblib").read_bytes()
            assert new_bytes != champion_bytes[horizon]
            assert new_bytes == (candidate_dir / f"model_h{horizon}.joblib").read_bytes()

        # Backups of the previous champion exist.
        backups = list((models_dir / "champion_backups").iterdir())
        assert len(backups) == 1
        backup_dir = backups[0]
        assert (backup_dir / "registry.json").is_file()
        for horizon in HORIZONS:
            assert (backup_dir / f"model_h{horizon}.joblib").read_bytes() == champion_bytes[horizon]

        # Human-readable log written.
        log_path = models_dir / "promotion_log.md"
        assert log_path.is_file()
        log_text = log_path.read_text(encoding="utf-8")
        assert "Tester" in log_text
        assert "Catatan uji" in log_text
        assert "cand_test_001" in log_text

        # History appended with before/after metrics and previous registry hash.
        history = registry["promotion_history"]
        assert len(history) == 1
        entry = history[0]
        assert entry["approved_by"] == "Tester"
        assert entry["approval_note"] == "Catatan uji"
        assert entry["candidate_id"] == "cand_test_001"
        assert entry["candidate_dir"] == candidate_dir.as_posix()
        assert len(entry["previous_registry_sha256"]) == 64
        assert set(entry["horizons"]) == {"1", "2", "4"}
        h1 = entry["horizons"]["1"]
        assert h1["before"]["mae"] == pytest.approx(0.50)
        assert h1["after"]["mae"] == pytest.approx(0.40)

    def test_history_is_appended_never_overwritten(self, tmp_path: Path) -> None:
        candidate_dir = _make_candidate(tmp_path)
        registry_path, models_dir = _make_champion(tmp_path)

        _run(candidate_dir, registry_path, models_dir, approval_note="pertama")
        _run(candidate_dir, registry_path, models_dir, approval_note="kedua")

        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        history = registry["promotion_history"]
        assert len(history) == 2
        assert history[0]["approval_note"] == "pertama"
        assert history[1]["approval_note"] == "kedua"

    def test_log_is_appended_not_truncated(self, tmp_path: Path) -> None:
        candidate_dir = _make_candidate(tmp_path)
        registry_path, models_dir = _make_champion(tmp_path)

        _run(candidate_dir, registry_path, models_dir, approval_note=" satu")
        _run(candidate_dir, registry_path, models_dir, approval_note=" dua")

        log_text = (models_dir / "promotion_log.md").read_text(encoding="utf-8")
        assert "satu" in log_text
        assert "dua" in log_text


class TestRefusals:
    def test_refuses_when_a_horizon_is_missing(self, tmp_path: Path) -> None:
        candidate_dir = _make_candidate(tmp_path, horizons=(1, 2))
        registry_path, models_dir = _make_champion(tmp_path)

        with pytest.raises(PromotionRefused) as exc:
            _run(candidate_dir, registry_path, models_dir)

        assert "h=4" in str(exc.value)

        # Nothing was touched.
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        assert "promotion_history" not in registry
        assert registry["models"]["1"]["config_id"] == "Ridge_a10"
        assert not (models_dir / "promotion_log.md").exists()
        assert not (models_dir / "champion_backups").exists()

    def test_refuses_when_candidate_mae_is_more_than_two_percent_worse(self, tmp_path: Path) -> None:
        champion_mae = {1: 0.50, 2: 0.60, 4: 0.80}
        worse = {
            1: 0.50 * (MAX_MAE_REGRESSION_RATIO + 0.05),
            2: 0.55,
            4: 0.70,
        }
        candidate_dir = _make_candidate(tmp_path, maes=worse)
        registry_path, models_dir = _make_champion(tmp_path, maes=champion_mae)

        with pytest.raises(PromotionRefused) as exc:
            _run(candidate_dir, registry_path, models_dir)

        message = str(exc.value)
        assert "2%" in message
        assert "h=1" in message

        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        assert "promotion_history" not in registry
        assert registry["models"]["1"]["mae"] == pytest.approx(0.50)
        assert not (models_dir / "champion_backups").exists()

    def test_allows_candidate_slightly_worse_within_two_percent(self, tmp_path: Path) -> None:
        candidate_dir = _make_candidate(
            tmp_path, maes={1: 0.50 * 1.01, 2: 0.55, 4: 0.70}
        )
        registry_path, models_dir = _make_champion(
            tmp_path, maes={1: 0.50, 2: 0.60, 4: 0.80}
        )

        plan = _run(candidate_dir, registry_path, models_dir)
        assert plan["dry_run"] is False
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        assert len(registry["promotion_history"]) == 1

    def test_refusal_carries_comparison_table(self, tmp_path: Path) -> None:
        """Penolakan harus menyertakan tabel perbandingan untuk audit."""
        champion_mae = {1: 0.50, 2: 0.60, 4: 0.80}
        candidate_dir = _make_candidate(
            tmp_path,
            maes={
                1: 0.50 * (MAX_MAE_REGRESSION_RATIO + 0.05),
                2: 0.55,
                4: 0.70,
            },
        )
        registry_path, models_dir = _make_champion(tmp_path, maes=champion_mae)

        with pytest.raises(PromotionRefused) as exc:
            _run(candidate_dir, registry_path, models_dir)

        assert exc.value.comparison, "penolakan harus membawa tabel perbandingan"
        table = format_comparison_table(exc.value.comparison)
        assert "MENGAWAL" in table
        assert "h=1" in table

    def test_refuses_when_auto_promoted_flag_is_true(self, tmp_path: Path) -> None:
        candidate_dir = _make_candidate(tmp_path, auto_promoted=True)
        registry_path, models_dir = _make_champion(tmp_path)

        with pytest.raises(PromotionRefused) as exc:
            _run(candidate_dir, registry_path, models_dir)

        assert "auto_promoted" in str(exc.value)

    def test_refuses_when_artifact_missing(self, tmp_path: Path) -> None:
        candidate_dir = _make_candidate(tmp_path)
        (candidate_dir / "model_h2.joblib").unlink()
        registry_path, models_dir = _make_champion(tmp_path)

        with pytest.raises(PromotionRefused) as exc:
            _run(candidate_dir, registry_path, models_dir)

        assert "h=2" in str(exc.value)

    def test_refuses_when_artifact_is_not_loadable(self, tmp_path: Path) -> None:
        candidate_dir = _make_candidate(tmp_path)
        (candidate_dir / "model_h1.joblib").write_bytes(b"not-a-joblib-file")
        registry_path, models_dir = _make_champion(tmp_path)

        with pytest.raises(PromotionRefused) as exc:
            _run(candidate_dir, registry_path, models_dir)

        assert "joblib" in str(exc.value)

    def test_refuses_when_candidate_registry_missing(self, tmp_path: Path) -> None:
        candidate_dir = _make_candidate(tmp_path)
        (candidate_dir / "candidate_registry.json").unlink()
        registry_path, models_dir = _make_champion(tmp_path)

        with pytest.raises(PromotionRefused) as exc:
            _run(candidate_dir, registry_path, models_dir)

        assert "candidate_registry.json" in str(exc.value)


class TestDryRun:
    def test_dry_run_writes_nothing(self, tmp_path: Path) -> None:
        candidate_dir = _make_candidate(tmp_path)
        registry_path, models_dir = _make_champion(tmp_path)

        before_registry = registry_path.read_bytes()
        before_models = {
            h: (models_dir / f"model_h{h}.joblib").read_bytes() for h in HORIZONS
        }
        tree_before = sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*"))

        plan = _run(candidate_dir, registry_path, models_dir, dry_run=True)

        assert plan["dry_run"] is True
        assert registry_path.read_bytes() == before_registry
        for horizon in HORIZONS:
            assert (models_dir / f"model_h{horizon}.joblib").read_bytes() == before_models[horizon]
        assert not (models_dir / "promotion_log.md").exists()
        assert not (models_dir / "champion_backups").exists()

        tree_after = sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*"))
        assert tree_before == tree_after

    def test_dry_run_reports_the_comparison(self, tmp_path: Path) -> None:
        candidate_dir = _make_candidate(tmp_path, maes={1: 0.40, 2: 0.55, 4: 0.70})
        registry_path, models_dir = _make_champion(
            tmp_path, maes={1: 0.50, 2: 0.60, 4: 0.80}
        )

        plan = _run(candidate_dir, registry_path, models_dir, dry_run=True)
        table = format_comparison_table(plan["comparison"])
        assert "h=1" in table
        assert "LEBIH BAIK" in table


class TestRepositorySafety:
    def test_real_champion_is_not_modified_by_this_module(self) -> None:
        """Guard: the promotion tests must never write to the repo's models/ihpr.

        A snapshot of the real Champion artifacts is taken at import time
        (before any test in this module runs) and compared afterwards. This is
        independent of git state, so it stays green on a clean checkout, on a
        checkout with local edits, and after a legitimate promotion.
        """
        repo_root = Path(__file__).resolve().parents[1]
        if not (repo_root / "models" / "ihpr" / "registry.json").exists():
            pytest.skip("Champion registry not present in this checkout")

        for rel, expected in _CHAMPION_SNAPSHOT.items():
            path = repo_root / rel
            if not path.exists():
                continue
            assert path.read_bytes() == expected, (
                f"{rel} berubah selama test promotion - tool ini tidak boleh "
                "menyentuh Champion repo"
            )


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
