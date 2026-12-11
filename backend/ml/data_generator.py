import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

SENSOR_CLASSES = ["Normal", "Signal Interference", "Sensor Anomaly"]

SENSOR_RAW_FEATURES = [
    "signal_amplitude",
    "noise_floor_db",
    "snr_db",
    "frequency_drift_hz",
    "sampling_jitter_ms",
    "harmonic_distortion",
    "packet_integrity",
    "temperature_c",
]

SENSOR_ENGINEERED_FEATURES = [
    "signal_to_noise_ratio_linear",
    "stability_index",
]

SENSOR_ALL_FEATURES = SENSOR_RAW_FEATURES + SENSOR_ENGINEERED_FEATURES

TEST_BODY_CONFIGS: Dict[str, Dict[str, float]] = {
    "NACA-0012 Airfoil": {
        "cd0": 0.014,
        "k_alpha": 0.0014,
        "re_sensitivity": 0.16,
        "default_length_m": 0.25,
        "default_area_m2": 0.08,
        "body_code": 0.0,
    },
    "Calibration Sphere": {
        "cd0": 0.47,
        "k_alpha": 0.0001,
        "re_sensitivity": 0.28,
        "default_length_m": 0.15,
        "default_area_m2": 0.0177,
        "body_code": 1.0,
    },
    "Pitot-Static Probe": {
        "cd0": 0.11,
        "k_alpha": 0.0007,
        "re_sensitivity": 0.12,
        "default_length_m": 0.30,
        "default_area_m2": 0.003,
        "body_code": 2.0,
    },
    "Blunt Cylinder Probe": {
        "cd0": 1.12,
        "k_alpha": 0.0002,
        "re_sensitivity": 0.22,
        "default_length_m": 0.10,
        "default_area_m2": 0.025,
        "body_code": 3.0,
    },
    "Research Lifting Body": {
        "cd0": 0.048,
        "k_alpha": 0.0018,
        "re_sensitivity": 0.15,
        "default_length_m": 0.45,
        "default_area_m2": 0.12,
        "body_code": 4.0,
    },
}

AERO_ALL_FEATURES = [
    "air_density_kg_m3",
    "air_velocity_m_s",
    "temperature_k",
    "pressure_pa",
    "reference_area_m2",
    "characteristic_length_m",
    "angle_of_attack_deg",
    "reynolds_number",
    "mach_number",
    "dynamic_pressure_pa",
    "body_type_code",
]


def extract_sensor_features(df: pd.DataFrame) -> pd.DataFrame:
    """Compute derived signal-quality features for sensor telemetry."""
    out = df.copy()
    snr_clipped = np.clip(out["snr_db"].astype(float), -30.0, 80.0)
    out["signal_to_noise_ratio_linear"] = np.round(np.power(10.0, snr_clipped / 10.0), 4)

    stability = (out["packet_integrity"].astype(float) * 100.0) / (
        1.0
        + 0.15 * np.abs(out["sampling_jitter_ms"].astype(float))
        + 0.08 * np.abs(out["frequency_drift_hz"].astype(float))
        + 0.12 * np.abs(out["harmonic_distortion"].astype(float))
    )
    out["stability_index"] = np.round(np.clip(stability, 0.0, 100.0), 4)
    return out


def generate_synthetic_sensor_dataset(
    count: int = 360,
    seed: int = 42,
    interference_ratio: float = 0.25,
    anomaly_ratio: float = 0.20,
) -> pd.DataFrame:
    """Generate a reproducible synthetic aerospace sensor telemetry dataset."""
    rng = np.random.default_rng(seed)
    n_interference = max(1, int(round(count * interference_ratio)))
    n_anomaly = max(1, int(round(count * anomaly_ratio)))
    n_normal = max(1, count - n_interference - n_anomaly)

    rows: List[Dict[str, Any]] = []
    channels = ["CH-01", "CH-02", "CH-03", "CH-04"]

    def make_normal(idx: int) -> Dict[str, Any]:
        return {
            "timestamp_ms": float(1000 + idx * 50),
            "channel_id": channels[idx % len(channels)],
            "signal_amplitude": float(np.round(rng.normal(5.0, 0.45), 4)),
            "noise_floor_db": float(np.round(rng.normal(-86.0, 3.8), 4)),
            "snr_db": float(np.round(rng.normal(35.5, 4.5), 4)),
            "frequency_drift_hz": float(np.round(rng.normal(0.0, 2.2), 4)),
            "sampling_jitter_ms": float(np.round(np.abs(rng.normal(0.55, 0.35)), 4)),
            "harmonic_distortion": float(np.round(np.clip(rng.normal(1.2, 0.6), 0.1, 10.0), 4)),
            "packet_integrity": float(np.round(np.clip(rng.normal(0.985, 0.015), 0.85, 1.0), 4)),
            "temperature_c": float(np.round(rng.normal(28.0, 5.5), 4)),
            "condition_label": "Normal",
            "source_origin": "synthetic",
        }

    def make_interference(idx: int) -> Dict[str, Any]:
        drift_sign = 1.0 if rng.random() > 0.5 else -1.0
        return {
            "timestamp_ms": float(1000 + idx * 50),
            "channel_id": channels[idx % len(channels)],
            "signal_amplitude": float(np.round(rng.normal(4.85, 0.95), 4)),
            "noise_floor_db": float(np.round(rng.normal(-59.0, 6.2), 4)),
            "snr_db": float(np.round(rng.normal(15.5, 4.8), 4)),
            "frequency_drift_hz": float(np.round(drift_sign * rng.normal(18.0, 8.0), 4)),
            "sampling_jitter_ms": float(np.round(np.clip(rng.normal(2.2, 0.9), 0.2, 20.0), 4)),
            "harmonic_distortion": float(np.round(np.clip(rng.normal(9.5, 3.4), 1.5, 40.0), 4)),
            "packet_integrity": float(np.round(np.clip(rng.normal(0.86, 0.06), 0.5, 0.99), 4)),
            "temperature_c": float(np.round(rng.normal(33.0, 7.0), 4)),
            "condition_label": "Signal Interference",
            "source_origin": "synthetic",
        }

    def make_anomaly(idx: int) -> Dict[str, Any]:
        mode = idx % 3
        if mode == 0:
            amp = float(rng.normal(1.4, 0.5))  # Dropout
        elif mode == 1:
            amp = float(rng.normal(10.6, 1.4))  # Overvoltage spike
        else:
            amp = float(rng.normal(4.9, 2.2))  # Erratic amplitude
        drift_sign = 1.0 if rng.random() > 0.5 else -1.0
        return {
            "timestamp_ms": float(1000 + idx * 50),
            "channel_id": channels[idx % len(channels)],
            "signal_amplitude": float(np.round(np.clip(amp, 0.1, 20.0), 4)),
            "noise_floor_db": float(np.round(rng.normal(-68.0, 10.0), 4)),
            "snr_db": float(np.round(rng.normal(12.0, 7.0), 4)),
            "frequency_drift_hz": float(np.round(drift_sign * rng.normal(52.0, 18.0), 4)),
            "sampling_jitter_ms": float(np.round(np.clip(rng.normal(9.8, 3.8), 1.2, 50.0), 4)),
            "harmonic_distortion": float(np.round(np.clip(rng.normal(16.0, 6.5), 2.0, 65.0), 4)),
            "packet_integrity": float(np.round(np.clip(rng.normal(0.66, 0.14), 0.15, 0.96), 4)),
            "temperature_c": float(np.round(rng.normal(64.0, 15.0), 4)),
            "condition_label": "Sensor Anomaly",
            "source_origin": "synthetic",
        }

    labels_order = (
        ["Normal"] * n_normal
        + ["Signal Interference"] * n_interference
        + ["Sensor Anomaly"] * n_anomaly
    )
    rng.shuffle(labels_order)

    for i, lbl in enumerate(labels_order):
        if lbl == "Normal":
            rows.append(make_normal(i))
        elif lbl == "Signal Interference":
            rows.append(make_interference(i))
        else:
            rows.append(make_anomaly(i))

    df = pd.DataFrame(rows)
    return extract_sensor_features(df)


def validate_and_clean_sensor_df(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Validate, clean, and compute derived features for ingested sensor CSV data."""
    working = df.copy()
    initial_rows = len(working)
    warnings: List[str] = []

    missing_cols = [c for c in SENSOR_RAW_FEATURES if c not in working.columns]
    if missing_cols:
        raise ValueError(f"Missing required sensor columns: {', '.join(missing_cols)}")

    if "timestamp_ms" not in working.columns:
        working["timestamp_ms"] = np.arange(1000.0, 1000.0 + len(working) * 50.0, 50.0)
        warnings.append("Missing 'timestamp_ms' column; generated monotonic timestamps.")
    if "channel_id" not in working.columns:
        working["channel_id"] = "CH-01"
    if "source_origin" not in working.columns:
        working["source_origin"] = "csv_experimental"

    before_dedup = len(working)
    working = working.drop_duplicates().reset_index(drop=True)
    duplicates_removed = before_dedup - len(working)

    missing_imputed = 0
    numeric_cols = ["timestamp_ms"] + SENSOR_RAW_FEATURES
    for col in numeric_cols:
        working[col] = pd.to_numeric(working[col], errors="coerce")
        na_count = int(working[col].isna().sum())
        if na_count > 0:
            missing_imputed += na_count
            median_val = working[col].median()
            fill_val = 0.0 if pd.isna(median_val) else float(median_val)
            working[col] = working[col].fillna(fill_val)
            warnings.append(f"Imputed {na_count} missing/non-numeric value(s) in '{col}'.")

    # Range validation bounds
    bounds = {
        "signal_amplitude": (-50.0, 50.0),
        "noise_floor_db": (-140.0, 20.0),
        "snr_db": (-30.0, 90.0),
        "frequency_drift_hz": (-500.0, 500.0),
        "sampling_jitter_ms": (0.0, 200.0),
        "harmonic_distortion": (0.0, 100.0),
        "packet_integrity": (0.0, 1.0),
        "temperature_c": (-60.0, 150.0),
    }
    flagged_count = 0
    working["is_valid"] = True
    working["validation_notes"] = "OK"

    for idx, row in working.iterrows():
        notes = []
        for col, (lo, hi) in bounds.items():
            val = float(row[col])
            if val < lo or val > hi:
                notes.append(f"{col}={val:.2f} out of [{lo}, {hi}]")
                working.at[idx, col] = float(np.clip(val, lo, hi))
        if notes:
            flagged_count += 1
            working.at[idx, "is_valid"] = False
            working.at[idx, "validation_notes"] = "; ".join(notes)[:250]

    if "condition_label" in working.columns:
        valid_set = set(SENSOR_CLASSES)
        working["condition_label"] = working["condition_label"].apply(
            lambda x: str(x).strip() if pd.notna(x) and str(x).strip() in valid_set else None
        )
    else:
        working["condition_label"] = None

    working = extract_sensor_features(working)

    summary = {
        "initial_rows": initial_rows,
        "cleaned_rows": len(working),
        "duplicates_removed": duplicates_removed,
        "missing_values_imputed": missing_imputed,
        "out_of_range_flagged": flagged_count,
        "labeled_rows": int(working["condition_label"].notna().sum()),
        "warnings": warnings,
    }
    return working, summary


def compute_dynamic_viscosity_air(temperature_k: float) -> float:
    """Compute dynamic viscosity of air using Sutherland's formula (Pa*s)."""
    t0 = 273.15
    mu0 = 1.716e-5
    s_const = 110.4
    t = max(100.0, float(temperature_k))
    return mu0 * ((t / t0) ** 1.5) * ((t0 + s_const) / (t + s_const))


def compute_aerodynamic_physics(
    test_body_type: str,
    air_density_kg_m3: float,
    air_velocity_m_s: float,
    temperature_k: float,
    pressure_pa: float,
    reference_area_m2: float,
    characteristic_length_m: float,
    angle_of_attack_deg: float,
) -> Dict[str, Any]:
    """Compute non-weaponized wind-tunnel aerodynamic flow quantities."""
    mu = compute_dynamic_viscosity_air(temperature_k)
    reynolds = (air_density_kg_m3 * air_velocity_m_s * characteristic_length_m) / mu
    gamma = 1.4
    r_air = 287.058
    speed_of_sound = math.sqrt(gamma * r_air * max(100.0, temperature_k))
    mach = air_velocity_m_s / speed_of_sound
    dynamic_pressure = 0.5 * air_density_kg_m3 * (air_velocity_m_s ** 2)

    if reynolds < 2.0e5:
        flow_regime = "Laminar"
    elif reynolds < 5.0e5:
        flow_regime = "Transitional"
    else:
        flow_regime = "Turbulent"

    cfg = TEST_BODY_CONFIGS.get(test_body_type, TEST_BODY_CONFIGS["NACA-0012 Airfoil"])
    # Reference semi-empirical Cd model for wind-tunnel research bodies
    re_safe = max(1e3, reynolds)
    re_factor = 1.0 + cfg["re_sensitivity"] * ((1.0e5 / re_safe) ** 0.22 - 1.0)

    # Sphere / Cylinder drag crisis transition around Re ~ 3e5
    crisis_factor = 1.0
    if test_body_type in ("Calibration Sphere", "Blunt Cylinder Probe"):
        crisis_drop = 0.38 / (1.0 + math.exp(-(reynolds - 3.0e5) / 5.5e4))
        crisis_factor = 1.0 - crisis_drop

    # Subsonic compressibility correction (Prandtl-Glauert clamped safely below M=0.8)
    m_clamped = min(mach, 0.78)
    comp_factor = 1.0 / math.sqrt(max(0.25, 1.0 - (m_clamped ** 2)))

    aoa_term = cfg["k_alpha"] * (angle_of_attack_deg ** 2)
    pressure_adj = 1.0 + 0.015 * ((pressure_pa - 101325.0) / 101325.0)

    ref_cd = max(0.008, (cfg["cd0"] * re_factor * crisis_factor * comp_factor + aoa_term) * pressure_adj)
    ref_drag_force = dynamic_pressure * reference_area_m2 * ref_cd

    return {
        "dynamic_viscosity_pa_s": mu,
        "reynolds_number": float(reynolds),
        "mach_number": float(mach),
        "dynamic_pressure_pa": float(dynamic_pressure),
        "flow_regime": flow_regime,
        "reference_cd": float(ref_cd),
        "reference_drag_force_n": float(ref_drag_force),
        "body_type_code": cfg["body_code"],
    }


def generate_synthetic_aero_dataset(
    count: int = 320,
    seed: int = 42,
    source_type: str = "synthetic",
) -> pd.DataFrame:
    """Generate a reproducible wind-tunnel dataset for non-weaponized test bodies."""
    rng = np.random.default_rng(seed)
    body_names = list(TEST_BODY_CONFIGS.keys())
    rows: List[Dict[str, Any]] = []

    for i in range(count):
        body = body_names[i % len(body_names)]
        cfg = TEST_BODY_CONFIGS[body]
        temp_k = float(np.round(rng.uniform(268.0, 322.0), 2))
        pressure_pa = float(np.round(rng.uniform(86000.0, 112000.0), 1))
        # Ideal gas density rho = P / (R * T) with slight humidity perturbation
        density = (pressure_pa / (287.058 * temp_k)) * float(rng.normal(1.0, 0.012))
        density = float(np.round(np.clip(density, 0.75, 1.55), 4))
        velocity = float(np.round(rng.uniform(12.0, 115.0), 3))
        area = float(np.round(cfg["default_area_m2"] * rng.uniform(0.75, 1.30), 5))
        length = float(np.round(cfg["default_length_m"] * rng.uniform(0.80, 1.25), 4))
        aoa = float(np.round(rng.uniform(-6.0, 14.0), 2))

        phys = compute_aerodynamic_physics(
            test_body_type=body,
            air_density_kg_m3=density,
            air_velocity_m_s=velocity,
            temperature_k=temp_k,
            pressure_pa=pressure_pa,
            reference_area_m2=area,
            characteristic_length_m=length,
            angle_of_attack_deg=aoa,
        )

        # Realistic wind-tunnel balance sensor noise (~2.5%)
        cd_measured = max(0.006, phys["reference_cd"] * float(rng.normal(1.0, 0.025)))
        drag_force = phys["dynamic_pressure_pa"] * area * cd_measured

        rows.append(
            {
                "experiment_id": f"WT-{seed}-{i + 1:04d}",
                "test_body_type": body,
                "air_density_kg_m3": density,
                "air_velocity_m_s": velocity,
                "temperature_k": temp_k,
                "pressure_pa": pressure_pa,
                "reference_area_m2": area,
                "characteristic_length_m": length,
                "angle_of_attack_deg": aoa,
                "reynolds_number": round(phys["reynolds_number"], 2),
                "mach_number": round(phys["mach_number"], 5),
                "dynamic_pressure_pa": round(phys["dynamic_pressure_pa"], 3),
                "flow_regime": phys["flow_regime"],
                "drag_coefficient": round(cd_measured, 5),
                "drag_force_n": round(drag_force, 4),
                "source_origin": source_type,
            }
        )

    return pd.DataFrame(rows)


def validate_and_clean_aero_df(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Validate and clean uploaded aerodynamic CSV observations."""
    working = df.copy()
    initial_rows = len(working)
    required = [
        "air_density_kg_m3",
        "air_velocity_m_s",
        "temperature_k",
        "pressure_pa",
        "reference_area_m2",
        "drag_coefficient",
    ]
    missing_cols = [c for c in required if c not in working.columns]
    if missing_cols:
        raise ValueError(f"Missing required aerodynamic columns: {', '.join(missing_cols)}")

    if "experiment_id" not in working.columns:
        working["experiment_id"] = [f"EXP-CSV-{i+1:04d}" for i in range(len(working))]
    if "test_body_type" not in working.columns:
        working["test_body_type"] = "NACA-0012 Airfoil"
    if "characteristic_length_m" not in working.columns:
        working["characteristic_length_m"] = 0.25
    if "angle_of_attack_deg" not in working.columns:
        working["angle_of_attack_deg"] = 0.0
    if "source_origin" not in working.columns:
        working["source_origin"] = "experimental"

    before_dedup = len(working)
    working = working.drop_duplicates().reset_index(drop=True)
    duplicates_removed = before_dedup - len(working)

    missing_imputed = 0
    num_cols = [
        "air_density_kg_m3",
        "air_velocity_m_s",
        "temperature_k",
        "pressure_pa",
        "reference_area_m2",
        "characteristic_length_m",
        "angle_of_attack_deg",
        "drag_coefficient",
    ]
    for col in num_cols:
        working[col] = pd.to_numeric(working[col], errors="coerce")
        na_cnt = int(working[col].isna().sum())
        if na_cnt > 0:
            missing_imputed += na_cnt
            med = working[col].median()
            working[col] = working[col].fillna(1.0 if pd.isna(med) else float(med))

    re_list, mach_list, q_list, regime_list, force_list = [], [], [], [], []
    for _, row in working.iterrows():
        body = str(row["test_body_type"])
        if body not in TEST_BODY_CONFIGS:
            body = "NACA-0012 Airfoil"
        phys = compute_aerodynamic_physics(
            test_body_type=body,
            air_density_kg_m3=float(row["air_density_kg_m3"]),
            air_velocity_m_s=float(row["air_velocity_m_s"]),
            temperature_k=float(row["temperature_k"]),
            pressure_pa=float(row["pressure_pa"]),
            reference_area_m2=float(row["reference_area_m2"]),
            characteristic_length_m=float(row["characteristic_length_m"]),
            angle_of_attack_deg=float(row["angle_of_attack_deg"]),
        )
        re_list.append(round(phys["reynolds_number"], 2))
        mach_list.append(round(phys["mach_number"], 5))
        q_list.append(round(phys["dynamic_pressure_pa"], 3))
        regime_list.append(phys["flow_regime"])
        force_list.append(round(phys["dynamic_pressure_pa"] * float(row["reference_area_m2"]) * float(row["drag_coefficient"]), 4))

    working["reynolds_number"] = re_list
    working["mach_number"] = mach_list
    working["dynamic_pressure_pa"] = q_list
    working["flow_regime"] = regime_list
    if "drag_force_n" not in working.columns:
        working["drag_force_n"] = force_list

    summary = {
        "initial_rows": initial_rows,
        "cleaned_rows": len(working),
        "duplicates_removed": duplicates_removed,
        "missing_values_imputed": missing_imputed,
        "warnings": [],
    }
    return working, summary
