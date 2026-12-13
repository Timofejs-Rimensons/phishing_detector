import json
import logging
from dataclasses import dataclass, field
from pathlib import Path

import joblib

logger = logging.getLogger("phishing_api")


@dataclass
class LoadedModel:
    model: object | None = None
    phishing_column: int = 1
    metadata: dict = field(default_factory=dict)
    error: str | None = None

    @property
    def ready(self) -> bool:
        return self.model is not None


def load_model(model_dir: Path) -> LoadedModel:
    """Loads model.joblib and metadata.json. Never raises: a failure is kept so /health can report it."""
    model_file = model_dir / "model.joblib"
    try:
        model = joblib.load(model_file)
        phishing_column = list(model.classes_).index(1)
    except Exception as exc:
        logger.error("Could not load the model from %s: %s", model_file, exc)
        return LoadedModel(error=f"Could not load {model_file}: {exc}")

    metadata_file = model_dir / "metadata.json"
    metadata = json.loads(metadata_file.read_text()) if metadata_file.exists() else {}
    return LoadedModel(model=model, phishing_column=phishing_column, metadata=metadata)
