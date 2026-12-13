"""Single selected model integration point.

The notebook team must provide one fitted pipeline with its preprocessing,
feature schema and target units. This interface expects a nonnegative price in
USD after reversing any target scaling/log transform. Currency conversion is
handled separately; the UI never compares models.
"""


def predict_price_usd(features):
    """Return the chosen pipeline's USD prediction, or None until integrated."""
    return None
