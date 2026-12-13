"""Load the trained Random Forest pipeline and predict a RAM listing price."""

from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from modeling.preprocessing import FEATURE_COLUMNS

MODEL_PATH = Path(__file__).resolve().parents[2] / "artifacts" / "models" / "RandomForest.joblib"


@lru_cache(maxsize=1)
def _load_model():
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"Random Forest model not found at {MODEL_PATH}. Run `python -m modeling.train_models` first."
        )
    return joblib.load(MODEL_PATH)


def predict_price_usd(features):
    """Return a USD estimate from the persisted fitted pipeline."""
    missing = set(FEATURE_COLUMNS).difference(features)
    if missing:
        raise ValueError(f"Missing model features: {', '.join(sorted(missing))}")
    row = pd.DataFrame([{name: features[name] for name in FEATURE_COLUMNS}], columns=FEATURE_COLUMNS)
    return float(_load_model().predict(row)[0])
