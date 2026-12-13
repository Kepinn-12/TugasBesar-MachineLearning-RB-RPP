"""Train and evaluate the regression models used by the RAM price app."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from sklearn.linear_model import LinearRegression

from modeling.preprocessing import (
    CATEGORICAL_FEATURES,
    CLEAN_DATA_PATH,
    FEATURE_COLUMNS,
    PROJECT_ROOT,
    TARGET_COLUMN,
    preprocess_file,
)

ARTIFACT_DIR = PROJECT_ROOT / "artifacts" / "models"
METRICS_PATH = ARTIFACT_DIR / "model_metrics.json"
RANDOM_STATE = 42
CV_FOLDS = 5
NUMERIC_LOG_FEATURES = ["capacity_gb", "bus_speed_mhz"]

MODEL_ARTIFACTS = {
    "linear_regression": "LinearReggressi.joblib",
    "random_forest": "RandomForest.joblib",
}


def _preprocessor(scale_bulk_flag: bool) -> ColumnTransformer:
    log_numeric = Pipeline([
        ("log", FunctionTransformer(np.log1p, feature_names_out="one-to-one")),
        ("scale", StandardScaler()),
    ])
    bulk_transformer = StandardScaler() if scale_bulk_flag else "passthrough"
    return ColumnTransformer([
        ("numeric_log", log_numeric, NUMERIC_LOG_FEATURES),
        ("bulk_server", bulk_transformer, ["is_bulk_server"]),
        ("categorical", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
    ])


def build_models() -> dict[str, TransformedTargetRegressor]:
    """Return fresh estimators matching the persisted model contracts."""
    linear = TransformedTargetRegressor(
        regressor=Pipeline([
            ("preprocessor", _preprocessor(scale_bulk_flag=True)),
            ("model", LinearRegression()),
        ]),
        func=np.log1p,
        inverse_func=np.expm1,
    )
    forest = TransformedTargetRegressor(
        regressor=Pipeline([
            ("preprocessor", _preprocessor(scale_bulk_flag=False)),
            ("model", RandomForestRegressor(
                n_estimators=200,
                min_samples_split=2,
                min_samples_leaf=2,
                max_features=0.8,
                max_depth=15,
                random_state=RANDOM_STATE,
                n_jobs=-1,
            )),
        ]),
        func=np.log1p,
        inverse_func=np.expm1,
    )
    return {"linear_regression": linear, "random_forest": forest}


def _feature_groups(features: pd.DataFrame) -> np.ndarray:
    """Give identical input specifications one shared cross-validation group."""
    return pd.util.hash_pandas_object(features.astype(str), index=False).to_numpy()


def _out_of_fold_predictions(name: str, features: pd.DataFrame, target: pd.Series) -> np.ndarray:
    """Evaluate each row with a model that did not train on the same input spec."""
    groups = _feature_groups(features)
    splitter = GroupKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    predictions = np.empty(len(features), dtype=float)
    for train_indices, test_indices in splitter.split(features, target, groups):
        estimator = build_models()[name]
        estimator.fit(features.iloc[train_indices], target.iloc[train_indices])
        predictions[test_indices] = estimator.predict(features.iloc[test_indices])
    return predictions


def _measure(name: str, predictions: np.ndarray, y_test: pd.Series) -> dict[str, float | str]:
    predictions = np.maximum(predictions, 0)
    actual = y_test.to_numpy(dtype=float)
    absolute_percentage_error = np.abs(predictions - actual) / actual
    return {
        "model": name,
        "cv_mae_usd": float(mean_absolute_error(actual, predictions)),
        "cv_rmse_usd": float(np.sqrt(mean_squared_error(actual, predictions))),
        "cv_r2": float(r2_score(actual, predictions)),
        "cv_median_absolute_percentage_error": float(np.median(absolute_percentage_error)),
        "cv_p90_absolute_percentage_error": float(np.quantile(absolute_percentage_error, 0.9)),
    }


def train_models(
    model_names: Iterable[str] | None = None,
    *,
    clean_path: Path = CLEAN_DATA_PATH,
    artifact_dir: Path = ARTIFACT_DIR,
    refresh_preprocessing: bool = False,
) -> pd.DataFrame:
    """Evaluate with grouped cross-validation, then refit selected models on all rows."""
    if refresh_preprocessing or not clean_path.exists():
        preprocess_file(clean_path=clean_path)

    data = pd.read_csv(clean_path)
    required = set(FEATURE_COLUMNS + [TARGET_COLUMN])
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"Clean dataset is missing columns: {', '.join(sorted(missing))}")
    if data[list(required)].isna().any().any():
        raise ValueError("Clean dataset contains missing model values")

    selected = list(model_names) if model_names is not None else list(MODEL_ARTIFACTS)
    unknown = set(selected).difference(MODEL_ARTIFACTS)
    if unknown:
        raise ValueError(f"Unknown model names: {', '.join(sorted(unknown))}")

    features = data[FEATURE_COLUMNS]
    target = data[TARGET_COLUMN].astype(float)
    results: list[dict[str, float | str]] = []
    artifact_dir.mkdir(parents=True, exist_ok=True)

    for name in selected:
        predictions = _out_of_fold_predictions(name, features, target)
        result = _measure(name, predictions, target)
        result.update({
            "evaluation_rows": int(len(target)),
            "cv_folds": CV_FOLDS,
            "split_method": "GroupKFold by identical model input features",
        })
        results.append(result)

        production_estimator = build_models()[name]
        production_estimator.fit(features, target)
        # Exercise the persisted input schema before writing the artifact.
        production_estimator.predict(features.iloc[:1])
        joblib.dump(production_estimator, artifact_dir / MODEL_ARTIFACTS[name])

    existing_results = {}
    if METRICS_PATH.exists() and not refresh_preprocessing:
        try:
            existing_results = {row["model"]: row for row in json.loads(METRICS_PATH.read_text(encoding="utf-8"))}
        except (ValueError, KeyError, TypeError):
            existing_results = {}
    existing_results.update({row["model"]: row for row in results})
    METRICS_PATH.write_text(json.dumps(list(existing_results.values()), indent=2), encoding="utf-8")
    return pd.DataFrame(results)


if __name__ == "__main__":
    _, _, review = preprocess_file()
    print(f"Preprocessed dataset: {CLEAN_DATA_PATH}")
    print(f"Ambiguous package titles for review: {len(review)}")
    print(train_models())
    print(f"Metrics: {METRICS_PATH}")
