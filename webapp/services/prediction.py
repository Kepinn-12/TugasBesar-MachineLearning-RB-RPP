"""Run the team's exported Random Forest model and return its USD estimate."""

from functools import lru_cache
from pathlib import Path
from pickle import UnpicklingError

MODEL_PATH = Path(__file__).resolve().parents[2] / "artifacts" / "models" / "LinearReggressi.joblib"


class PredictionUnavailable(RuntimeError):
    """The saved model could not produce a prediction."""


@lru_cache(maxsize=1)
def _load_model():
    import joblib

    return joblib.load(MODEL_PATH)


def predict_price_usd(features):
    """Predict from one row with the columns used during training."""
    try:
        import pandas as pd

        model = _load_model()
        row = pd.DataFrame([features], columns=list(model.feature_names_in_))
        # TransformedTargetRegressor returns the price on the original scale.
        return float(model.predict(row)[0])
    except (AttributeError, EOFError, ImportError, OSError, UnpicklingError, ValueError) as exc:
        raise PredictionUnavailable("Model prediction failed.") from exc
