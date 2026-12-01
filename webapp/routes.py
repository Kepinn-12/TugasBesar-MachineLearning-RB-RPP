import csv
import math
from collections import Counter
from pathlib import Path

from flask import Blueprint, render_template, request
from webapp.services import prediction
from webapp.services.currency import get_usd_idr, convert_usd_to_idr, format_usd, format_idr

web = Blueprint("web", __name__)
DATASET_PATH = Path(__file__).resolve().parents[1] / "data" / "ram_pricing_intelligence_2026.csv"
CONDITION_LABELS = {
    "New": "Baru", "Used": "Bekas pakai", "Open box": "Kemasan sudah dibuka",
    "Excellent - Refurbished": "Dipulihkan — seperti baru",
    "Very Good - Refurbished": "Dipulihkan — sangat baik",
    "For parts or not working": "Tidak berfungsi / untuk suku cadang",
}
UNIT_LABELS = {"Single": "Satu keping", "Dual Kit": "Paket dua keping", "Bulk": "Paket banyak keping"}


def load_dataset_options():
    """Keep raw categories until the team's model preprocessing is finalized."""
    with DATASET_PATH.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    options = {
        field: sorted({row[field].strip() for row in rows if row[field].strip()}, key=str.casefold)
        for field in ("ram_generation", "brand", "condition", "unit_type", "is_bulk_server")
    }
    counts = {
        field: Counter(row[field].strip() for row in rows)
        for field in options
    }
    return options, len(rows), counts


OPTIONS, LISTING_COUNT, CATEGORY_COUNTS = load_dataset_options()


@web.route("/", methods=["GET", "POST"])
def home():
    values = request.form if request.method == "POST" else {}
    errors = []
    submitted = request.method == "POST"
    if submitted:
        if any(values.get(field) not in allowed for field, allowed in OPTIONS.items()):
            errors.append("Pilih semua kategori dari pilihan yang tersedia.")
        for field in ("capacity_gb", "bus_speed_mhz"):
            try:
                number = float(values.get(field, ""))
                if not math.isfinite(number) or number <= 0:
                    raise ValueError
            except (TypeError, ValueError):
                errors.append("Kapasitas dan kecepatan harus berupa angka lebih besar dari nol.")
                break
    quote = get_usd_idr()
    price_usd = None
    price_idr = None
    if submitted and not errors:
        features = {field: values[field] for field in OPTIONS}
        features.update(
            capacity_gb=float(values['capacity_gb']),
            bus_speed_mhz=float(values['bus_speed_mhz']),
            is_bulk_server=int(values['is_bulk_server']),
        )
        estimate = prediction.predict_price_usd(features)
        if estimate is not None:
            if not math.isfinite(float(estimate)) or float(estimate) < 0:
                errors.append("Model belum menghasilkan estimasi harga yang valid.")
            else:
                price_usd = format_usd(estimate)
                if quote is not None:
                    price_idr = format_idr(convert_usd_to_idr(estimate, quote))
    return render_template(
        "index.html", options=OPTIONS, listing_count=LISTING_COUNT,
        condition_labels=CONDITION_LABELS, unit_labels=UNIT_LABELS,
        values=values, errors=errors, submitted=submitted and not errors,
        price_usd=price_usd, price_idr=price_idr, quote=quote,
        formatted_rate=format_idr(quote.rate) if quote else None,
        category_counts=CATEGORY_COUNTS,
    ), 400 if errors else 200
