"""Read-only champion model loader with horizon-isolated caching."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import joblib

from prediction_api.config import MODEL_FEATURE_COLS, VALID_HORIZONS

logger = logging.getLogger("prediction_api.model_loader")


class ModelNotFoundError(FileNotFoundError):
    """Raised when a champion model file or registry.json does not exist."""


class ModelLoadError(RuntimeError):
    """Raised when a champion model fails deserialization or contract verification."""


class ChampionModelStore:
    """Thread-safe, read-only model loader caching artifacts by (models_dir, horizon)."""

    def __init__(self, models_dir: Path) -> None:
        self.models_dir = Path(models_dir)
        self._model_cache: dict[tuple[str, int], Any] = {}
        self._registry_cache: tuple[str, int, dict[str, Any]] | None = None

    def load_registry(self) -> dict[str, Any]:
        """Load registry.json in read-only mode, cached by file mtime."""
        reg_path = self.models_dir / "registry.json"
        if not reg_path.exists():
            raise ModelNotFoundError(f"Registry file not found: {reg_path.as_posix()}")

        mtime_ns = reg_path.stat().st_mtime_ns
        resolved = str(reg_path.resolve())
        if (
            self._registry_cache is not None
            and self._registry_cache[0] == resolved
            and self._registry_cache[1] == mtime_ns
        ):
            return self._registry_cache[2]

        try:
            data = json.loads(reg_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ModelLoadError(f"Failed to parse registry.json: {exc}") from exc

        self._registry_cache = (resolved, mtime_ns, data)
        return data

    def _validate_loaded_pipeline(self, model: Any, horizon: int, artifact_path: Path) -> None:
        if not hasattr(model, "predict"):
            raise ModelLoadError(f"Loaded object for h={horizon} has no .predict() method: {artifact_path.name}")

        if hasattr(model, "named_steps") and "pre" in model.named_steps:
            pre = model.named_steps["pre"]
            trained_cols: list[str] = []
            for _, _, cols in getattr(pre, "transformers_", []):
                if isinstance(cols, (list, tuple)):
                    trained_cols.extend(list(cols))
            if trained_cols and trained_cols != MODEL_FEATURE_COLS:
                raise ModelLoadError(
                    f"Feature contract mismatch in {artifact_path.name}: "
                    f"expected {MODEL_FEATURE_COLS}, found {trained_cols}"
                )

    def load_model(self, horizon: int) -> tuple[Any, dict[str, Any]]:
        """Return (cached_pipeline, registry_entry) for the requested horizon."""
        if horizon not in VALID_HORIZONS:
            raise ValueError(f"Unsupported horizon {horizon}; must be one of {VALID_HORIZONS}")

        registry = self.load_registry()
        models_meta = registry.get("models", {})
        h_meta = models_meta.get(str(horizon))
        if not h_meta:
            raise ModelNotFoundError(f"Horizon h={horizon} missing from registry.json")

        # Always resolve filename inside self.models_dir so env overrides work safely
        raw_artifact = h_meta.get("artifact_path") or f"model_h{horizon}.joblib"
        model_path = self.models_dir / Path(raw_artifact).name
        if not model_path.exists():
            raise ModelNotFoundError(f"Champion model file not found: {model_path.as_posix()}")

        cache_key = (str(model_path.resolve()), int(horizon))
        if cache_key not in self._model_cache:
            try:
                loaded = joblib.load(model_path)
            except Exception as exc:
                raise ModelLoadError(f"Failed to load champion model {model_path.name}: {exc}") from exc
            self._validate_loaded_pipeline(loaded, horizon, model_path)
            self._model_cache[cache_key] = loaded
            logger.info("Loaded champion model for h=%s from %s (read-only)", horizon, model_path.name)

        return self._model_cache[cache_key], h_meta

    def clear_cache(self) -> None:
        self._model_cache.clear()
        self._registry_cache = None
