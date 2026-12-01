"""Prediction service boundary for the model training workstream."""


class PredictionUnavailable(RuntimeError):
    """Raised until the trained pipeline is provided by the training team."""


def predict_price(features):
    """Predict a listing price in USD.

    The web form is ready, but the model artifact and its approved input schema
    have not yet been supplied. Never return a fabricated prediction.
    """
    del features
    raise PredictionUnavailable(
        "Model prediksi belum terhubung. Formulir siap, menunggu pipeline "
        "terlatih dan skema fitur dari tim notebook."
    )
