from pathlib import Path
from typing import Any, Dict, Tuple
import numpy as np
import pandas as pd
from sklearn.datasets import load_breast_cancer, load_iris, load_wine

from core.config import DATASETS_DIR


def load_benign_dataset(choice: str) -> Tuple[pd.DataFrame, str, Dict[str, Any]]:
    """Load a benign public benchmark dataset or a clearly labeled synthetic calibration dataset."""
    if choice == "Wine Recognition (UCI Public)":
        raw = load_wine(as_frame=True)
        df = raw.frame.copy()
        target_map = {i: str(name) for i, name in enumerate(raw.target_names)}
        df["target_class"] = df["target"].map(target_map)
        df = df.drop(columns=["target"])
        meta = {
            "name": "Wine Recognition (UCI Public)",
            "provenance": "Independently published UCI public benchmark (via scikit-learn)",
            "is_synthetic": False,
            "target_column": "target_class",
            "description": "178 chemical analysis samples across 3 cultivars (13 numeric features).",
        }
        return df, "target_class", meta

    if choice == "Breast Cancer Diagnostic (UCI Public)":
        raw = load_breast_cancer(as_frame=True)
        df = raw.frame.copy()
        target_map = {i: str(name) for i, name in enumerate(raw.target_names)}
        df["target_class"] = df["target"].map(target_map)
        df = df.drop(columns=["target"])
        meta = {
            "name": "Breast Cancer Diagnostic (UCI Public)",
            "provenance": "Independently published UCI Wisconsin diagnostic dataset (via scikit-learn)",
            "is_synthetic": False,
            "target_column": "target_class",
            "description": "569 digitized fine-needle aspirate samples (30 numeric features, 2 classes).",
        }
        return df, "target_class", meta

    if choice == "Iris Botanical (UCI Public)":
        raw = load_iris(as_frame=True)
        df = raw.frame.copy()
        target_map = {i: str(name) for i, name in enumerate(raw.target_names)}
        df["target_class"] = df["target"].map(target_map)
        df = df.drop(columns=["target"])
        meta = {
            "name": "Iris Botanical (UCI Public)",
            "provenance": "Independently published UCI Iris benchmark (via scikit-learn)",
            "is_synthetic": False,
            "target_column": "target_class",
            "description": "150 botanical sepal/petal measurements across 3 species (4 features).",
        }
        return df, "target_class", meta

    # Benign synthetic environmental telemetry calibration dataset (clearly marked synthetic)
    rng = np.random.default_rng(42)
    n_per_class = 200
    rows = []
    specs = [
        ("Nominal Calibration", 22.0, 101.3, 45.0, 0.25, 0.08, 38.0),
        ("Thermal Drift", 44.5, 99.8, 28.0, 0.95, 0.35, 24.0),
        ("Humidity Bias", 25.0, 100.5, 84.0, 0.55, 0.62, 27.0),
    ]
    for label, temp_m, press_m, hum_m, volt_m, ripple_m, snr_m in specs:
        for _ in range(n_per_class):
            rows.append(
                {
                    "ambient_temp_c": round(float(rng.normal(temp_m, 4.2)), 4),
                    "barometric_kpa": round(float(rng.normal(press_m, 1.4)), 4),
                    "relative_humidity_pct": round(float(np.clip(rng.normal(hum_m, 7.5), 5.0, 99.0)), 4),
                    "reference_voltage_drift_mv": round(float(rng.normal(volt_m, 0.22)), 4),
                    "supply_ripple_rms": round(float(np.abs(rng.normal(ripple_m, 0.14))), 4),
                    "signal_to_noise_db": round(float(rng.normal(snr_m, 3.8)), 4),
                    "target_class": label,
                }
            )
    df = pd.DataFrame(rows).sample(frac=1.0, random_state=42).reset_index(drop=True)
    csv_path = DATASETS_DIR / "synthetic_env_calibration.csv"
    df.to_csv(csv_path, index=False)
    meta = {
        "name": "Synthetic Environmental Calibration (Demo)",
        "provenance": "Synthetic Gaussian laboratory proxy dataset (generated locally, seed=42)",
        "is_synthetic": True,
        "target_column": "target_class",
        "file_path": str(csv_path),
        "description": "600 synthetic environmental calibration samples across 3 benign operating states.",
    }
    return df, "target_class", meta


def inspect_dataframe(df: pd.DataFrame, target_col: str) -> Dict[str, Any]:
    """Return missing-value summary, feature types, and class distribution."""
    missing_per_col = df.isna().sum()
    missing_df = pd.DataFrame(
        {
            "column": missing_per_col.index,
            "missing_count": missing_per_col.values,
            "missing_pct": np.round((missing_per_col.values / max(1, len(df))) * 100.0, 2),
            "dtype": [str(df[c].dtype) for c in missing_per_col.index],
        }
    )
    class_counts = df[target_col].astype(str).value_counts().to_dict() if target_col in df.columns else {}
    numeric_features = [c for c in df.columns if c != target_col and pd.api.types.is_numeric_dtype(df[c])]
    return {
        "row_count": int(len(df)),
        "column_count": int(df.shape[1]),
        "total_missing": int(missing_per_col.sum()),
        "missing_table": missing_df,
        "class_distribution": class_counts,
        "numeric_features": numeric_features,
    }
