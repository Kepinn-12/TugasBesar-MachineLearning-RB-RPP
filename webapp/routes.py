import csv
import math
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from flask import Blueprint, current_app, render_template, request
from webapp.services import prediction
from webapp.services.currency import get_usd_idr, convert_usd_to_idr, format_usd, format_idr

web = Blueprint("web", __name__)
DATASET_PATH = Path(__file__).resolve().parents[1] / "data" / "ram_pricing_Cleaned.csv"
MODULE_TYPES = ("UDIMM", "SODIMM", "RDIMM", "Unknown")
# Product specifications from an actual CSV listing; no price is used.
EXAMPLE_VALUES = {
    "ram_generation": "DDR4", "brand": "Corsair", "capacity_gb": "16",
    "bus_speed_mhz": "3200", "condition": "New", "unit_type": "Dual Kit",
    "type": "UDIMM", "is_bulk_server": "0",
}


def load_dataset_options():
    """Read the categorical choices from the cleaned training data."""
    with DATASET_PATH.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    options = {
        field: sorted({row[field].strip() for row in rows if row[field].strip()}, key=str.casefold)
        for field in ("ram_generation", "brand", "condition", "unit_type", "type", "is_bulk_server")
    }
    # The source listing for the single "RDMM" row describes an RDIMM.
    options["type"] = [value for value in MODULE_TYPES if value in options["type"]]
    options["unit_type"] = [value for value in ("Single", "Dual Kit") if value in options["unit_type"]]
    return options


OPTIONS = load_dataset_options()


@web.route("/", methods=["GET", "POST"])
def home():
    action = request.form.get("action", "predict")
    model_key = request.form.get("model", prediction.DEFAULT_MODEL)
    values = request.form.to_dict() if request.method == "POST" else {}
    form_message = ""
    if request.method == "POST" and action == "example":
        values = EXAMPLE_VALUES.copy()
        form_message = "Contoh dari dataset sudah diisi. Kamu bisa mengubahnya sebelum mengecek estimasi."
    elif request.method == "POST" and action == "clear":
        values = {}
        form_message = "Isian spesifikasi sudah dikosongkan."
    errors = []
    field_errors = {}
    status = 200
    submitted = request.method == "POST" and action not in ("example", "clear")
    if submitted:
        if model_key not in prediction.MODELS:
            field_errors["model"] = "Pilih model prediksi."
        if values.get("brand") not in OPTIONS["brand"]:
            field_errors["brand"] = "Pilih brand dari daftar saran."
        category_messages = {
            "ram_generation": "Pilih generasi RAM.", "condition": "Pilih kondisi barang.",
            "unit_type": "Pilih jenis paket.", "type": "Pilih jenis modul RAM.",
            "is_bulk_server": "Pilih kategori bulk / server.",
        }
        for field, message in category_messages.items():
            if values.get(field) not in OPTIONS[field]:
                field_errors[field] = message
        for field in ("capacity_gb", "bus_speed_mhz"):
            try:
                number = float(values.get(field, ""))
                if not math.isfinite(number) or number <= 0 or not number.is_integer():
                    raise ValueError
            except (TypeError, ValueError):
                label = "Kapasitas" if field == "capacity_gb" else "Kecepatan"
                field_errors[field] = f"{label} harus berupa bilangan bulat lebih besar dari nol."
    quote = get_usd_idr()
    price_usd = None
    price_idr = None
    history_record = None
    if field_errors:
        status = 400
    if submitted and not field_errors:
        features = {field: values[field] for field in OPTIONS}
        features.update(
            capacity_gb=float(values['capacity_gb']),
            bus_speed_mhz=float(values['bus_speed_mhz']),
            is_bulk_server=int(values['is_bulk_server']),
        )
        try:
            estimate = prediction.predict_price_usd(features, model_key)
        except prediction.PredictionUnavailable:
            current_app.logger.exception("Could not run the RAM price model")
            errors.append("Model belum bisa menghitung estimasi. Coba lagi nanti.")
            status = 503
        else:
            if not math.isfinite(estimate) or estimate < 0:
                errors.append("Model belum menghasilkan estimasi harga yang valid.")
                status = 422
            else:
                price_usd = format_usd(estimate)
                if quote is not None:
                    price_idr = format_idr(convert_usd_to_idr(estimate, quote))
                history_record = {
                    "id": uuid4().hex,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "inputs": {**features, "model": model_key},
                    "price_usd": price_usd, "price_idr": price_idr,
                    "rate_date": quote.date.isoformat() if quote else None,
                }
    return render_template(
        "index.html", options=OPTIONS, models=prediction.MODELS, model_key=model_key,
        values=values, errors=errors, field_errors=field_errors,
        price_usd=price_usd, price_idr=price_idr, quote=quote,
        formatted_rate=format_idr(quote.rate) if quote else None,
        example_values=EXAMPLE_VALUES, form_message=form_message,
        history_record=history_record,
    ), status
