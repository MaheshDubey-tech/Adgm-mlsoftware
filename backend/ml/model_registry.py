import json
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from ..database import DATA_DIR, DATASETS_DIR, MODELS_DIR
from ..models import ActivityLog, AerodynamicObservation, Dataset, ModelVersion, SensorObservation


def log_activity(db: Session, category: str, title: str, details: str = "", severity: str = "INFO") -> None:
    entry = ActivityLog(category=category, title=title, details=details, severity=severity)
    db.add(entry)
    db.commit()


def next_version_tag(db: Session, domain: str) -> str:
    count = db.query(ModelVersion).filter(ModelVersion.domain == domain).count()
    return f"v1.0.{count}"


def load_dataset_dataframe(db: Session, dataset_id: int, approved_only: bool = True):
    import pandas as pd
    from .aero_engine import prepare_aero_feature_frame

    ds = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not ds:
        raise ValueError(f"Dataset id={dataset_id} not found.")

    if ds.domain == "sensor":
        q = db.query(SensorObservation).filter(SensorObservation.dataset_id == dataset_id)
        if approved_only:
            q = q.filter(SensorObservation.is_approved_for_training.is_(True))
        rows = q.all()
        data = [
            {
                "id": r.id,
                "timestamp_ms": r.timestamp_ms,
                "channel_id": r.channel_id,
                "signal_amplitude": r.signal_amplitude,
                "noise_floor_db": r.noise_floor_db,
                "snr_db": r.snr_db,
                "frequency_drift_hz": r.frequency_drift_hz,
                "sampling_jitter_ms": r.sampling_jitter_ms,
                "harmonic_distortion": r.harmonic_distortion,
                "packet_integrity": r.packet_integrity,
                "temperature_c": r.temperature_c,
                "signal_to_noise_ratio_linear": r.signal_to_noise_ratio_linear,
                "stability_index": r.stability_index,
                "condition_label": r.condition_label,
                "source_origin": r.source_origin,
            }
            for r in rows
        ]
        return pd.DataFrame(data)
    else:
        q = db.query(AerodynamicObservation).filter(AerodynamicObservation.dataset_id == dataset_id)
        if approved_only:
            q = q.filter(AerodynamicObservation.is_approved_for_training.is_(True))
        rows = q.all()
        data = [
            {
                "id": r.id,
                "experiment_id": r.experiment_id,
                "test_body_type": r.test_body_type,
                "air_density_kg_m3": r.air_density_kg_m3,
                "air_velocity_m_s": r.air_velocity_m_s,
                "temperature_k": r.temperature_k,
                "pressure_pa": r.pressure_pa,
                "reference_area_m2": r.reference_area_m2,
                "characteristic_length_m": r.characteristic_length_m,
                "angle_of_attack_deg": r.angle_of_attack_deg,
                "reynolds_number": r.reynolds_number,
                "mach_number": r.mach_number,
                "dynamic_pressure_pa": r.dynamic_pressure_pa,
                "flow_regime": r.flow_regime,
                "drag_coefficient": r.drag_coefficient,
                "drag_force_n": r.drag_force_n,
                "source_origin": r.source_origin,
            }
            for r in rows
        ]
        return prepare_aero_feature_frame(pd.DataFrame(data))


def train_and_register_model(
    db: Session,
    domain: str,
    dataset_id: int,
    model_family: str,
    selected_features: List[str],
    target_column: Optional[str] = None,
    test_split: float = 0.2,
    random_seed: int = 42,
    epochs: int = 60,
    activate_model: bool = True,
    notes: str = "",
) -> Dict[str, Any]:
    ds = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not ds:
        raise ValueError(f"Dataset {dataset_id} not found.")
    if ds.domain != domain:
        raise ValueError(f"Dataset '{ds.name}' belongs to domain '{ds.domain}', not '{domain}'.")

    df = load_dataset_dataframe(db, dataset_id, approved_only=True)
    if df.empty:
        raise ValueError("No approved observations available in this dataset for training.")

    version_tag = next_version_tag(db, domain)
    previous_model = (
        db.query(ModelVersion)
        .filter(ModelVersion.domain == domain)
        .order_by(ModelVersion.id.desc())
        .first()
    )

    if domain == "sensor":
        from .sensor_engine import train_sensor_model

        target = "condition_label"
        result = train_sensor_model(
            df=df,
            selected_features=selected_features,
            model_family=model_family,
            artifact_dir=MODELS_DIR,
            version_tag=version_tag,
            test_split=test_split,
            random_seed=random_seed,
            epochs=epochs,
        )
        m = result["metrics"]
        model_row = ModelVersion(
            version_tag=version_tag,
            domain="sensor",
            model_family=model_family,
            dataset_id=ds.id,
            dataset_name=ds.name,
            target_column=target,
            selected_features_json=json.dumps(result["selected_features"]),
            artifact_path=result["artifact_path"],
            scaler_path=result["scaler_path"],
            train_size=result["train_size"],
            test_size=result["test_size"],
            total_dataset_size=result["total_dataset_size"],
            training_time_ms=result["training_time_ms"],
            random_seed=random_seed,
            is_active=False,
            accuracy=m["accuracy"],
            precision_weighted=m["precision_weighted"],
            recall_weighted=m["recall_weighted"],
            f1_weighted=m["f1_weighted"],
            confusion_matrix_json=json.dumps(m["confusion_matrix"]),
            class_labels_json=json.dumps(m["class_labels"]),
            evaluation_details_json=json.dumps(result["evaluation_details"]),
            notes=notes,
        )
    else:
        from .aero_engine import train_aero_model

        target = target_column or "drag_coefficient"
        result = train_aero_model(
            df=df,
            selected_features=selected_features,
            model_family=model_family,
            target_column=target,
            artifact_dir=MODELS_DIR,
            version_tag=version_tag,
            test_split=test_split,
            random_seed=random_seed,
            epochs=epochs,
        )
        m = result["metrics"]
        model_row = ModelVersion(
            version_tag=version_tag,
            domain="aerodynamic",
            model_family=model_family,
            dataset_id=ds.id,
            dataset_name=ds.name,
            target_column=target,
            selected_features_json=json.dumps(result["selected_features"]),
            artifact_path=result["artifact_path"],
            scaler_path=result["scaler_path"],
            train_size=result["train_size"],
            test_size=result["test_size"],
            total_dataset_size=result["total_dataset_size"],
            training_time_ms=result["training_time_ms"],
            random_seed=random_seed,
            is_active=False,
            mae=m["mae"],
            rmse=m["rmse"],
            r2=m["r2"],
            evaluation_details_json=json.dumps(result["evaluation_details"]),
            notes=notes,
        )

    if activate_model:
        db.query(ModelVersion).filter(ModelVersion.domain == domain).update({"is_active": False})
        model_row.is_active = True

    db.add(model_row)
    db.commit()
    db.refresh(model_row)

    comparison = compare_model_versions(model_row, previous_model)

    metric_summary = (
        f"Acc={model_row.accuracy:.4f}, F1={model_row.f1_weighted:.4f}"
        if domain == "sensor"
        else f"R²={model_row.r2:.4f}, MAE={model_row.mae:.5f}"
    )
    log_activity(
        db,
        category="TRAINING",
        severity="SUCCESS",
        title=f"Trained {domain.title()} {model_family} ({version_tag})",
        details=f"Dataset={ds.name} | N={model_row.total_dataset_size} | {metric_summary} | Time={model_row.training_time_ms:.1f}ms",
    )

    return {
        "model": serialize_model_version(model_row),
        "comparison_with_previous": comparison,
    }


def compare_model_versions(
    current: ModelVersion,
    previous: Optional[ModelVersion],
) -> Optional[Dict[str, Any]]:
    """Compute genuine metric deltas between two model versions of the same domain."""
    if not previous or previous.domain != current.domain:
        return None

    if current.domain == "sensor":
        acc_delta = round((current.accuracy or 0.0) - (previous.accuracy or 0.0), 4)
        f1_delta = round((current.f1_weighted or 0.0) - (previous.f1_weighted or 0.0), 4)
        return {
            "previous_version": previous.version_tag,
            "previous_model_family": previous.model_family,
            "accuracy_delta": acc_delta,
            "f1_delta": f1_delta,
            "dataset_size_delta": current.total_dataset_size - previous.total_dataset_size,
            "status": "improved" if acc_delta > 0 or (acc_delta == 0 and f1_delta > 0) else ("unchanged" if acc_delta == 0 else "regressed"),
        }
    else:
        r2_delta = round((current.r2 or 0.0) - (previous.r2 or 0.0), 5)
        mae_delta = round((current.mae or 0.0) - (previous.mae or 0.0), 5)
        rmse_delta = round((current.rmse or 0.0) - (previous.rmse or 0.0), 5)
        return {
            "previous_version": previous.version_tag,
            "previous_model_family": previous.model_family,
            "r2_delta": r2_delta,
            "mae_delta": mae_delta,
            "rmse_delta": rmse_delta,
            "dataset_size_delta": current.total_dataset_size - previous.total_dataset_size,
            "status": "improved" if mae_delta < 0 or r2_delta > 0 else ("unchanged" if mae_delta == 0 else "regressed"),
        }


def serialize_model_version(m: ModelVersion) -> Dict[str, Any]:
    return {
        "id": m.id,
        "version_tag": m.version_tag,
        "domain": m.domain,
        "model_family": m.model_family,
        "dataset_id": m.dataset_id,
        "dataset_name": m.dataset_name,
        "target_column": m.target_column,
        "selected_features": json.loads(m.selected_features_json),
        "train_size": m.train_size,
        "test_size": m.test_size,
        "total_dataset_size": m.total_dataset_size,
        "training_time_ms": m.training_time_ms,
        "random_seed": m.random_seed,
        "is_active": m.is_active,
        "accuracy": m.accuracy,
        "precision_weighted": m.precision_weighted,
        "recall_weighted": m.recall_weighted,
        "f1_weighted": m.f1_weighted,
        "confusion_matrix": json.loads(m.confusion_matrix_json) if m.confusion_matrix_json else None,
        "class_labels": json.loads(m.class_labels_json) if m.class_labels_json else None,
        "mae": m.mae,
        "rmse": m.rmse,
        "r2": m.r2,
        "evaluation_details": json.loads(m.evaluation_details_json or "{}"),
        "notes": m.notes,
        "created_at": m.created_at.isoformat() if m.created_at else None,
    }


def refresh_dataset_counts(db: Session, dataset_id: int) -> None:
    ds = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not ds:
        return
    if ds.domain == "sensor":
        total = db.query(SensorObservation).filter(SensorObservation.dataset_id == dataset_id).count()
        approved = (
            db.query(SensorObservation)
            .filter(
                SensorObservation.dataset_id == dataset_id,
                SensorObservation.is_approved_for_training.is_(True),
                SensorObservation.condition_label.isnot(None),
            )
            .count()
        )
        origins = {
            r[0]
            for r in db.query(SensorObservation.source_origin)
            .filter(SensorObservation.dataset_id == dataset_id)
            .distinct()
            .all()
        }
    else:
        total = db.query(AerodynamicObservation).filter(AerodynamicObservation.dataset_id == dataset_id).count()
        approved = (
            db.query(AerodynamicObservation)
            .filter(
                AerodynamicObservation.dataset_id == dataset_id,
                AerodynamicObservation.is_approved_for_training.is_(True),
            )
            .count()
        )
        origins = {
            r[0]
            for r in db.query(AerodynamicObservation.source_origin)
            .filter(AerodynamicObservation.dataset_id == dataset_id)
            .distinct()
            .all()
        }

    ds.row_count = total
    ds.approved_count = approved
    if origins == {"synthetic"}:
        ds.source_type = "synthetic"
    elif "synthetic" in origins and len(origins) > 1:
        ds.source_type = "mixed"
    elif len(origins) > 0:
        ds.source_type = "experimental"
    db.commit()


def seed_initial_data_and_models(db: Session) -> None:
    """Seed reproducible baseline datasets, sample CSVs, and initial ML models on first boot."""
    existing_datasets = db.query(Dataset).count()
    if existing_datasets > 0:
        return

    from .data_generator import (
        AERO_ALL_FEATURES,
        SENSOR_ALL_FEATURES,
        generate_synthetic_aero_dataset,
        generate_synthetic_sensor_dataset,
    )

    # 1. Sensor baseline dataset
    sensor_df = generate_synthetic_sensor_dataset(count=420, seed=42)
    sample_sensor_path = DATA_DIR / "sample_sensor_telemetry.csv"
    sensor_df.to_csv(sample_sensor_path, index=False)
    sensor_ds_path = DATASETS_DIR / "adgm_sensor_baseline_v1.csv"
    sensor_df.to_csv(sensor_ds_path, index=False)

    sensor_ds = Dataset(
        name="ADGM-Sensor-Baseline-v1",
        domain="sensor",
        source_type="synthetic",
        description="Reproducible multi-channel aerospace telemetry baseline (Normal, Signal Interference, Sensor Anomaly).",
        file_path=str(sensor_ds_path),
        row_count=len(sensor_df),
        approved_count=len(sensor_df),
        validation_summary=json.dumps({
            "initial_rows": len(sensor_df),
            "cleaned_rows": len(sensor_df),
            "duplicates_removed": 0,
            "missing_values_imputed": 0,
            "out_of_range_flagged": 0,
            "seed": 42,
        }),
    )
    db.add(sensor_ds)
    db.commit()
    db.refresh(sensor_ds)

    sensor_objs = [
        SensorObservation(
            dataset_id=sensor_ds.id,
            timestamp_ms=float(row["timestamp_ms"]),
            channel_id=str(row["channel_id"]),
            signal_amplitude=float(row["signal_amplitude"]),
            noise_floor_db=float(row["noise_floor_db"]),
            snr_db=float(row["snr_db"]),
            frequency_drift_hz=float(row["frequency_drift_hz"]),
            sampling_jitter_ms=float(row["sampling_jitter_ms"]),
            harmonic_distortion=float(row["harmonic_distortion"]),
            packet_integrity=float(row["packet_integrity"]),
            temperature_c=float(row["temperature_c"]),
            signal_to_noise_ratio_linear=float(row["signal_to_noise_ratio_linear"]),
            stability_index=float(row["stability_index"]),
            condition_label=str(row["condition_label"]),
            source_origin="synthetic",
            is_approved_for_training=True,
            is_valid=True,
            validation_notes="OK",
        )
        for _, row in sensor_df.iterrows()
    ]
    db.bulk_save_objects(sensor_objs)
    db.commit()

    # 2. Aerodynamic wind-tunnel baseline dataset
    aero_df = generate_synthetic_aero_dataset(count=360, seed=42, source_type="synthetic")
    sample_aero_path = DATA_DIR / "sample_wind_tunnel_aero.csv"
    aero_df.to_csv(sample_aero_path, index=False)
    aero_ds_path = DATASETS_DIR / "adgm_wind_tunnel_baseline_v1.csv"
    aero_df.to_csv(aero_ds_path, index=False)

    aero_ds = Dataset(
        name="ADGM-WindTunnel-Baseline-v1",
        domain="aerodynamic",
        source_type="synthetic",
        description="Non-weaponized subsonic wind-tunnel calibration dataset across 5 research test bodies.",
        file_path=str(aero_ds_path),
        row_count=len(aero_df),
        approved_count=len(aero_df),
        validation_summary=json.dumps({
            "initial_rows": len(aero_df),
            "cleaned_rows": len(aero_df),
            "duplicates_removed": 0,
            "missing_values_imputed": 0,
            "seed": 42,
        }),
    )
    db.add(aero_ds)
    db.commit()
    db.refresh(aero_ds)

    aero_objs = [
        AerodynamicObservation(
            dataset_id=aero_ds.id,
            experiment_id=str(row["experiment_id"]),
            test_body_type=str(row["test_body_type"]),
            air_density_kg_m3=float(row["air_density_kg_m3"]),
            air_velocity_m_s=float(row["air_velocity_m_s"]),
            temperature_k=float(row["temperature_k"]),
            pressure_pa=float(row["pressure_pa"]),
            reference_area_m2=float(row["reference_area_m2"]),
            characteristic_length_m=float(row["characteristic_length_m"]),
            angle_of_attack_deg=float(row["angle_of_attack_deg"]),
            reynolds_number=float(row["reynolds_number"]),
            mach_number=float(row["mach_number"]),
            dynamic_pressure_pa=float(row["dynamic_pressure_pa"]),
            flow_regime=str(row["flow_regime"]),
            drag_coefficient=float(row["drag_coefficient"]),
            drag_force_n=float(row["drag_force_n"]),
            source_origin="synthetic",
            is_approved_for_training=True,
        )
        for _, row in aero_df.iterrows()
    ]
    db.bulk_save_objects(aero_objs)
    db.commit()

    log_activity(
        db,
        category="SYSTEM",
        severity="INFO",
        title="Initialized ADGM Baseline Datasets",
        details=f"Seeded {len(sensor_df)} sensor observations and {len(aero_df)} wind-tunnel aerodynamic records (seed=42).",
    )

    # 3. Train baseline models for immediate demonstration
    train_and_register_model(
        db=db,
        domain="sensor",
        dataset_id=sensor_ds.id,
        model_family="RandomForest",
        selected_features=SENSOR_ALL_FEATURES,
        test_split=0.2,
        random_seed=42,
        activate_model=True,
        notes="Initial baseline Sensor Intelligence classifier (seeded synthetic dataset).",
    )

    train_and_register_model(
        db=db,
        domain="aerodynamic",
        dataset_id=aero_ds.id,
        model_family="GradientBoostingRegressor",
        selected_features=AERO_ALL_FEATURES,
        target_column="drag_coefficient",
        test_split=0.2,
        random_seed=42,
        activate_model=True,
        notes="Initial baseline Aerodynamic Drag Coefficient (Cd) estimator (seeded wind-tunnel dataset).",
    )
