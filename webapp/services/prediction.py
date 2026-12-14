"""Run one of the team's exported models and return its USD estimate."""

from functools import lru_cache
from pathlib import Path
from pickle import UnpicklingError

MODEL_DIR = Path(__file__).resolve().parents[2] / "artifacts" / "models"
DEFAULT_MODEL = "random_forest"
MODELS = {
    "random_forest": {"name": "Random Forest", "filename": "RandomForest.joblib"},
    "linear_regression": {"name": "Linear Regression", "filename": "LinearReggressi.joblib"},
}


class PredictionUnavailable(RuntimeError):
    """The saved model could not produce a prediction."""


@lru_cache(maxsize=len(MODELS))
def _load_model(model_key):
    import joblib

    return joblib.load(MODEL_DIR / MODELS[model_key]["filename"])


def predict_price_usd(features, model_key=DEFAULT_MODEL):
    """Predict from one row with the columns used during training."""
    try:
        import pandas as pd

        model = _load_model(model_key)
        row = pd.DataFrame([features], columns=list(model.feature_names_in_))
        # TransformedTargetRegressor returns the price on the original scale.
        return float(model.predict(row)[0])
    except (AttributeError, EOFError, ImportError, OSError, UnpicklingError, ValueError) as exc:
        raise PredictionUnavailable("Model prediction failed.") from exc
