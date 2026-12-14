"""Single selected model integration point.

The notebook team must provide one fitted pipeline with its preprocessing,
feature schema and target units. This interface expects a nonnegative price in
USD after reversing any target scaling/log transform. Currency conversion is
handled separately; the UI never compares models.
"""

from pathlib import Path
import joblib
import pandas as pd

MODEL_PATH = Path(__file__).resolve().parents[2] /"artifacts"/ "models" / "LinearReggressi.joblib"
_model = joblib.load(MODEL_PATH)


def predict_price_usd(features):
    """Predict the price in USD for the given features."""
    row = pd.DataFrame([features])
    return float(_model.predict(row)[0])
