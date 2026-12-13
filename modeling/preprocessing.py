"""Canonical RAM listing preprocessing shared by notebooks and the web app."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_PATH = PROJECT_ROOT / "data" / "ram_pricing_intelligence_2026.csv"
CLEAN_DATA_PATH = PROJECT_ROOT / "data" / "ram_pricing_Cleaned.csv"
PACKAGING_REVIEW_PATH = PROJECT_ROOT / "artifacts" / "reports" / "packaging_review.csv"

FEATURE_COLUMNS = [
    "ram_generation",
    "brand",
    "condition",
    "capacity_gb",
    "bus_speed_mhz",
    "unit_type",
    "type",
    "is_bulk_server",
]
CATEGORICAL_FEATURES = ["ram_generation", "brand", "condition", "unit_type", "type"]
TARGET_COLUMN = "price"

_CAPACITY_THEN_COUNT = re.compile(
    r"(?<![\w.])(?P<capacity>\d+(?:\.\d+)?)\s*gb\s*[x×*]\s*(?P<count>\d+)(?!\d)",
    re.IGNORECASE,
)
_COUNT_THEN_CAPACITY = re.compile(
    r"(?<!\d)(?P<count>\d+)\s*[x×*]\s*(?P<capacity>\d+(?:\.\d+)?)\s*gb\b",
    re.IGNORECASE,
)

_BRAND_MAP = [
    (r"mixed|various|assorted|universal|major brand|^mb$|^ram$|unbranded|generic|does not apply|^lpx$|^sp$|^tsp$|,|/|samsung cisco|hp kingston", "Mixed/Unknown"),
    (r"g[.\s]*skill|^gskill|puskill|aorus", "G.Skill"),
    (r"corsair|corsiar", "Corsair"),
    (r"samsung", "Samsung"),
    (r"s\.?k\.?\s?hynix|^hynix|skhynix", "SK hynix"),
    (r"micron|ballistix|crucial", "Crucial/Micron"),
    (r"kingston|hyperx|^viper$", "Kingston"),
    (r"team\s?group|^team$|t-?force|delta|^teamgroup", "Team Group"),
    (r"patriot", "Patriot"),
    (r"adata|xpg", "ADATA"),
    (r"v[\s\-]?color|xfinity", "V-Color"),
    (r"klevv", "Klevv"),
    (r"^hp|hewlett|hpe", "HP"),
    (r"dell", "Dell"),
    (r"lenovo", "Lenovo"),
    (r"geil", "GeIL"),
    (r"apacer", "Apacer"),
    (r"ramaxel", "Ramaxel"),
    (r"kingbank|kingfast|kingspec", "Kingbank"),
]


def _package_matches(title: object) -> list[tuple[float, int]]:
    text = str(title or "")
    return [
        (float(match.group("capacity")), int(match.group("count")))
        for pattern in (_CAPACITY_THEN_COUNT, _COUNT_THEN_CAPACITY)
        for match in pattern.finditer(text)
    ]


def parse_explicit_package(title: object) -> tuple[float, int] | None:
    """Return per-module GB and module count only for one unambiguous pattern."""
    matches = _package_matches(title)
    unique_matches = set(matches)
    if len(unique_matches) != 1:
        return None
    capacity, count = unique_matches.pop()
    if capacity > 0 and count > 0:
        return capacity, count
    return None


def _unit_type_for_count(count: int) -> str:
    if count == 1:
        return "Single"
    if count == 2:
        return "Dual Kit"
    return "Bulk"


def _clean_brand(value: object) -> str:
    if pd.isna(value):
        return "Mixed/Unknown"
    brand = str(value).strip()
    for pattern, normalized in _BRAND_MAP:
        if re.search(pattern, brand, flags=re.IGNORECASE):
            return normalized
    return brand or "Mixed/Unknown"


def _infer_form_factor(row: pd.Series) -> str:
    title = str(row.get("title", ""))
    old_type = "" if pd.isna(row.get("type")) else str(row.get("type"))
    text = f"{title} {old_type}"
    if re.search(r"so[-\s]?dimm|csodimm|260[-\s]?pin|262[-\s]?pin|laptop|notebook|camm", text, re.I):
        return "SODIMM"
    if re.search(r"rdimm|lrdimm|\breg(istered)?\b|ecc reg|server", text, re.I):
        return "RDIMM"
    if re.search(r"udimm|u-dimm|dimm|desktop|288", text, re.I):
        return "UDIMM"

    mpn = "" if pd.isna(row.get("mpn")) else str(row.get("mpn"))
    product_text = f"{title} {mpn}"
    if re.search(r"\bM471|\bCMS[AX]|KF\d{3}S\d|MT[AC]\w*HZ|HMA\w{3,6}S\d", product_text, re.I):
        return "SODIMM"
    if re.search(r"\bM393|\bM321|\bM391|MT[AC]\w*PZ|HMA\w{3,6}R\d", product_text, re.I):
        return "RDIMM"
    if re.search(r"\bM378|\bM323|\bCM[KHRVWT]\w{2,}|KF\d{3}C\d|MT[AC]\w*AZ|F[45]-\d{4}J|\bAX[45]U|\bCP[24]K|HMA\w{3,6}U\d|\bFF\dD|\bFLBD", product_text, re.I):
        return "UDIMM"
    if re.search(r"vengeance|dominator|trident|flare x5|ripjaws|\bdelta\b|t-?force|vulcan|fury (beast|renegade)|\bxpg\b|lancer|spectrix|crucial pro|viper|\bblade\b|cras|panther|ballistix|overclocking|gaming", product_text, re.I):
        return "UDIMM"
    return "Unknown"


def _impute_by_group(data: pd.DataFrame, column: str, levels: list[list[str]], min_size: int = 5) -> pd.Series:
    result = data[column].copy()
    for keys in levels:
        grouped = data.groupby(keys, dropna=False)[column]
        stats = grouped.agg(["count", "median"])
        stats = stats.loc[stats["count"] >= min_size, "median"]
        if len(keys) == 1:
            lookup = data[keys[0]].map(stats)
        else:
            key_index = pd.MultiIndex.from_frame(data[keys])
            lookup = pd.Series(stats.reindex(key_index).to_numpy(), index=data.index)
        result = result.fillna(lookup)
    return result.fillna(data[column].median())


def preprocess_ram_data(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Clean listings and return model-ready rows plus an explicit-pack audit."""
    required = set(FEATURE_COLUMNS + [TARGET_COLUMN, "title"])
    missing = required.difference(raw.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {', '.join(sorted(missing))}")

    frame = raw.copy()
    audit_rows: list[dict[str, object]] = []
    review_rows: list[dict[str, object]] = []
    review_indices: list[object] = []
    for index, row in frame.iterrows():
        matches = set(_package_matches(row["title"]))
        if len(matches) > 1:
            review_indices.append(index)
            review_rows.append({
                "source_index": index,
                "title": row["title"],
                "capacity_gb": row["capacity_gb"],
                "unit_type": row["unit_type"],
                "candidate_packages": "; ".join(f"{capacity:g}GB x {count}" for capacity, count in sorted(matches)),
            })
            continue
        parsed = parse_explicit_package(row["title"])
        if parsed is None:
            continue
        per_module_gb, module_count = parsed
        total_gb = per_module_gb * module_count
        inferred_unit = _unit_type_for_count(module_count) if module_count >= 2 else row["unit_type"]
        if row["capacity_gb"] != total_gb or row["unit_type"] != inferred_unit:
            audit_rows.append({
                "source_index": index,
                "title": row["title"],
                "module_capacity_gb": per_module_gb,
                "module_count": module_count,
                "old_capacity_gb": row["capacity_gb"],
                "new_capacity_gb": total_gb,
                "old_unit_type": row["unit_type"],
                "new_unit_type": inferred_unit,
                "price": row[TARGET_COLUMN],
            })
        frame.at[index, "capacity_gb"] = total_gb
        frame.at[index, "unit_type"] = inferred_unit

    if review_indices:
        frame = frame.drop(index=review_indices)

    frame["brand"] = frame["brand"].map(_clean_brand)
    frame["type"] = frame.apply(_infer_form_factor, axis=1)
    frame["capacity_gb"] = pd.to_numeric(frame["capacity_gb"], errors="coerce")
    frame["bus_speed_mhz"] = pd.to_numeric(frame["bus_speed_mhz"], errors="coerce")

    frame["bus_speed_mhz"] = _impute_by_group(
        frame,
        "bus_speed_mhz",
        [["ram_generation", "brand", "unit_type"], ["ram_generation", "brand"], ["ram_generation"]],
    )
    frame["capacity_gb"] = _impute_by_group(
        frame,
        "capacity_gb",
        [["ram_generation", "brand", "unit_type"], ["ram_generation", "unit_type"], ["ram_generation"]],
    )

    cleaned = frame[FEATURE_COLUMNS + [TARGET_COLUMN]].copy()
    cleaned["is_bulk_server"] = pd.to_numeric(cleaned["is_bulk_server"], errors="raise").astype(int)
    cleaned[TARGET_COLUMN] = pd.to_numeric(cleaned[TARGET_COLUMN], errors="raise")
    if cleaned[FEATURE_COLUMNS + [TARGET_COLUMN]].isna().any().any():
        raise ValueError("Preprocessing left missing values in model inputs or target")
    if (cleaned[["capacity_gb", "bus_speed_mhz", TARGET_COLUMN]] <= 0).any().any():
        raise ValueError("Capacity, bus speed, and price must be positive")

    audit = pd.DataFrame(audit_rows)
    review = pd.DataFrame(review_rows)
    return cleaned.reset_index(drop=True), audit, review


def preprocess_file(
    raw_path: Path = RAW_DATA_PATH,
    clean_path: Path = CLEAN_DATA_PATH,
    review_path: Path = PACKAGING_REVIEW_PATH,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    raw = pd.read_csv(raw_path)
    cleaned, audit, review = preprocess_ram_data(raw)
    clean_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(clean_path, index=False)
    review_path.parent.mkdir(parents=True, exist_ok=True)
    review.to_csv(review_path, index=False)
    return cleaned, audit, review


if __name__ == "__main__":
    dataset, corrections, review = preprocess_file()
    print(f"Saved {len(dataset)} model-ready listings to {CLEAN_DATA_PATH}")
    print(f"Corrected explicit package labels: {len(corrections)}")
    print(f"Ambiguous package titles needing manual review: {len(review)}")
    if not corrections.empty:
        print(corrections[["source_index", "module_count", "old_capacity_gb", "new_capacity_gb", "old_unit_type", "new_unit_type", "price"]].head(10).to_string(index=False))
    print(f"Review list: {PACKAGING_REVIEW_PATH}")
