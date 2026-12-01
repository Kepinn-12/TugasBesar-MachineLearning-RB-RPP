"""HTTP routes for the RAM price prediction web application."""

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from webapp.services.currency import CurrencyRateUnavailable, get_usd_idr_rate
from webapp.services.prediction import PredictionUnavailable, predict_price

web = Blueprint("web", __name__)

GENERATIONS = ("DDR3", "DDR4", "DDR5")
CONDITIONS = (
    "New",
    "Used",
    "Open box",
    "Excellent - Refurbished",
    "For parts or not working",
    "Very Good - Refurbished",
)
UNIT_TYPES = ("Single", "Dual Kit", "Bulk")


@web.get("/")
def index():
    return render_template(
        "index.html",
        generations=GENERATIONS,
        conditions=CONDITIONS,
        unit_types=UNIT_TYPES,
        form_data={},
    )


@web.post("/predict")
def predict():
    form_data = request.form.to_dict()
    try:
        features = _validated_features(form_data)
        price_usd = predict_price(features)
    except (ValueError, PredictionUnavailable) as exc:
        flash(str(exc), "error")
        return _render_form(form_data), 400 if isinstance(exc, ValueError) else 503

    return render_template(
        "index.html",
        generations=GENERATIONS,
        conditions=CONDITIONS,
        unit_types=UNIT_TYPES,
        form_data=form_data,
        prediction_usd=price_usd,
    )


@web.get("/api/exchange-rate")
def exchange_rate():
    try:
        return jsonify(get_usd_idr_rate())
    except CurrencyRateUnavailable as exc:
        return jsonify({"error": str(exc)}), 503


def _validated_features(form_data):
    generation = form_data.get("ram_generation", "").strip()
    brand = form_data.get("brand", "").strip()
    condition = form_data.get("condition", "").strip()
    unit_type = form_data.get("unit_type", "").strip()

    if generation not in GENERATIONS:
        raise ValueError("Pilih generasi RAM yang tersedia.")
    if not brand or len(brand) > 100:
        raise ValueError("Merek wajib diisi (maksimal 100 karakter).")
    if condition not in CONDITIONS:
        raise ValueError("Pilih kondisi RAM yang tersedia.")
    if unit_type not in UNIT_TYPES:
        raise ValueError("Pilih konfigurasi RAM yang tersedia.")

    try:
        capacity_gb = float(form_data.get("capacity_gb", ""))
    except ValueError as exc:
        raise ValueError("Kapasitas harus berupa angka.") from exc
    if not 0 < capacity_gb <= 1024:
        raise ValueError("Kapasitas harus lebih dari 0 dan maksimal 1.024 GB.")

    speed_raw = form_data.get("bus_speed_mhz", "").strip()
    bus_speed_mhz = None
    if speed_raw:
        try:
            bus_speed_mhz = float(speed_raw)
        except ValueError as exc:
            raise ValueError("Kecepatan bus harus berupa angka.") from exc
        if not 0 < bus_speed_mhz <= 9000:
            raise ValueError("Kecepatan bus harus lebih dari 0 dan maksimal 9.000 MHz.")

    return {
        "ram_generation": generation,
        "brand": brand,
        "condition": condition,
        "capacity_gb": capacity_gb,
        "bus_speed_mhz": bus_speed_mhz,
        "unit_type": unit_type,
    }


def _render_form(form_data):
    return render_template(
        "index.html",
        generations=GENERATIONS,
        conditions=CONDITIONS,
        unit_types=UNIT_TYPES,
        form_data=form_data,
    )
