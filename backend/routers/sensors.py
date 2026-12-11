import io
import json
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..database import DATASETS_DIR, get_db
from ..ml.model_registry import log_activity, refresh_dataset_counts, seed_initial_data_and_models
from ..models import Dataset, ModelVersion, SensorObservation
from ..schemas import ApproveObservationsRequest, SensorGenerateRequest, SensorObservationCreate

router = APIRouter(prefix="/api/sensors", tags=["Sensor Intelligence"])


def _serialize_sensor(obs: SensorObservation) -> dict:
    return {
        "id": obs.id,
        "dataset_id": obs.dataset_id,
        "timestamp_ms": obs.timestamp_ms,
        "channel_id": obs.channel_id,
        "signal_amplitude": obs.signal_amplitude,
        "noise_floor_db": obs.noise_floor_db,
        "snr_db": obs.snr_db,
        "frequency_drift_hz": obs.frequency_drift_hz,
        "sampling_jitter_ms": obs.sampling_jitter_ms,
        "harmonic_distortion": obs.harmonic_distortion,
        "packet_integrity": obs.packet_integrity,
        "temperature_c": obs.temperature_c,
        "signal_to_noise_ratio_linear": obs.signal_to_noise_ratio_linear,
        "stability_index": obs.stability_index,
        "condition_label": obs.condition_label,
        "predicted_label": obs.predicted_label,
        "prediction_confidence": obs.prediction_confidence,
        "source_origin": obs.source_origin,
        "is_approved_for_training": obs.is_approved_for_training,
        "is_valid": obs.is_valid,
        "validation_notes": obs.validation_notes,
        "created_at": obs.created_at.isoformat() if obs.created_at else None,
    }


def _get_active_sensor_model(db: Session) -> Optional[ModelVersion]:
    m = (
        db.query(ModelVersion)
        .filter(ModelVersion.domain == "sensor", ModelVersion.is_active.is_(True))
        .order_by(ModelVersion.id.desc())
        .first()
    )
    if not m:
        m = (
            db.query(ModelVersion)
            .filter(ModelVersion.domain == "sensor")
            .order_by(ModelVersion.id.desc())
            .first()
        )
    return m


@router.get("/observations")
def list_sensor_observations(
    dataset_id: Optional[int] = None,
    condition_label: Optional[str] = None,
    limit: int = 120,
    db: Session = Depends(get_db),
):
    seed_initial_data_and_models(db)
    q = db.query(SensorObservation)
    if dataset_id:
        q = q.filter(SensorObservation.dataset_id == dataset_id)
    if condition_label and condition_label != "ALL":
        q = q.filter(SensorObservation.condition_label == condition_label)

    total_matching = q.count()
    rows = q.order_by(SensorObservation.id.desc()).limit(min(limit, 500)).all()
    rows_chrono = list(reversed(rows))

    # Signal quality summary
    if rows_chrono:
        avg_snr = sum(r.snr_db for r in rows_chrono) / len(rows_chrono)
        avg_jitter = sum(r.sampling_jitter_ms for r in rows_chrono) / len(rows_chrono)
        avg_integrity = sum(r.packet_integrity for r in rows_chrono) / len(rows_chrono)
        avg_stability = sum(r.stability_index for r in rows_chrono) / len(rows_chrono)
        anomaly_cnt = sum(1 for r in rows_chrono if (r.condition_label or r.predicted_label) == "Sensor Anomaly")
        interf_cnt = sum(1 for r in rows_chrono if (r.condition_label or r.predicted_label) == "Signal Interference")
        normal_cnt = sum(1 for r in rows_chrono if (r.condition_label or r.predicted_label) == "Normal")
    else:
        avg_snr = avg_jitter = avg_integrity = avg_stability = 0.0
        anomaly_cnt = interf_cnt = normal_cnt = 0

    return {
        "total_matching": total_matching,
        "observations": [_serialize_sensor(r) for r in rows_chrono],
        "summary": {
            "avg_snr_db": round(avg_snr, 2),
            "avg_jitter_ms": round(avg_jitter, 2),
            "avg_packet_integrity": round(avg_integrity, 4),
            "avg_stability_index": round(avg_stability, 2),
            "normal_count": normal_cnt,
            "interference_count": interf_cnt,
            "anomaly_count": anomaly_cnt,
        },
    }


@router.post("/analyze")
def analyze_manual_sensor_observation(
    payload: SensorObservationCreate,
    db: Session = Depends(get_db),
):
    import pandas as pd
    from ..ml.data_generator import SENSOR_CLASSES, validate_and_clean_sensor_df
    from ..ml.sensor_engine import predict_sensor_rows

    raw_df = pd.DataFrame(
        [
            {
                "timestamp_ms": payload.timestamp_ms,
                "channel_id": payload.channel_id,
                "signal_amplitude": payload.signal_amplitude,
                "noise_floor_db": payload.noise_floor_db,
                "snr_db": payload.snr_db,
                "frequency_drift_hz": payload.frequency_drift_hz,
                "sampling_jitter_ms": payload.sampling_jitter_ms,
                "harmonic_distortion": payload.harmonic_distortion,
                "packet_integrity": payload.packet_integrity,
                "temperature_c": payload.temperature_c,
                "condition_label": payload.condition_label,
                "source_origin": payload.source_origin,
            }
        ]
    )
    cleaned_df, validation_summary = validate_and_clean_sensor_df(raw_df)
    row = cleaned_df.iloc[0]

    active_model = _get_active_sensor_model(db)
    prediction = None
    if active_model:
        features = json.loads(active_model.selected_features_json)
        preds = predict_sensor_rows(
            cleaned_df,
            model_family=active_model.model_family,
            artifact_path=active_model.artifact_path,
            scaler_path=active_model.scaler_path,
            selected_features=features,
        )
        prediction = preds[0]
        prediction["model_version"] = active_model.version_tag
        prediction["model_family"] = active_model.model_family

    # Determine target dataset
    ds_id = payload.dataset_id
    if not ds_id:
        ds = db.query(Dataset).filter(Dataset.domain == "sensor").order_by(Dataset.id.asc()).first()
        if not ds:
            raise HTTPException(status_code=404, detail="No sensor dataset exists.")
        ds_id = ds.id

    assigned_label = payload.condition_label if payload.condition_label in SENSOR_CLASSES else None
    obs = SensorObservation(
        dataset_id=ds_id,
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
        condition_label=assigned_label,
        predicted_label=prediction["predicted_label"] if prediction else None,
        prediction_confidence=prediction["confidence"] if prediction else None,
        source_origin=payload.source_origin,
        is_approved_for_training=bool(payload.approve_for_training and assigned_label is not None),
        is_valid=bool(row["is_valid"]),
        validation_notes=str(row["validation_notes"]),
    )
    db.add(obs)
    db.commit()
    db.refresh(obs)
    refresh_dataset_counts(db, ds_id)

    severity = "WARNING" if (prediction and prediction["predicted_label"] != "Normal") else "INFO"
    log_activity(
        db,
        category="INFERENCE",
        severity=severity,
        title=f"Sensor Analysis ({obs.channel_id}): {prediction['predicted_label'] if prediction else 'Recorded'}",
        details=f"SNR={obs.snr_db:.1f}dB, Stability={obs.stability_index:.1f}, Confidence={prediction['confidence']*100:.1f}%" if prediction else "Saved observation",
    )

    return {
        "observation": _serialize_sensor(obs),
        "prediction": prediction,
        "validation": validation_summary,
    }


@router.post("/generate")
def generate_sensor_data(payload: SensorGenerateRequest, db: Session = Depends(get_db)):
    import pandas as pd
    from ..ml.data_generator import generate_synthetic_sensor_dataset

    df = generate_synthetic_sensor_dataset(
        count=payload.count,
        seed=payload.seed,
        interference_ratio=payload.interference_ratio,
        anomaly_ratio=payload.anomaly_ratio,
    )

    if payload.append_to_dataset_id:
        ds = db.query(Dataset).filter(Dataset.id == payload.append_to_dataset_id, Dataset.domain == "sensor").first()
        if not ds:
            raise HTTPException(status_code=404, detail="Target sensor dataset not found.")
    else:
        name = payload.dataset_name or f"Sensor-Synth-Seed{payload.seed}-{payload.count}"
        existing = db.query(Dataset).filter(Dataset.name == name).first()
        if existing:
            name = f"{name}-{pd.Timestamp.utcnow().strftime('%H%M%S')}"
        csv_path = DATASETS_DIR / f"{name}.csv"
        df.to_csv(csv_path, index=False)
        ds = Dataset(
            name=name,
            domain="sensor",
            source_type="synthetic",
            description=f"Synthetic sensor telemetry (N={payload.count}, seed={payload.seed}).",
            file_path=str(csv_path),
            row_count=len(df),
            approved_count=len(df),
            validation_summary=json.dumps({"seed": payload.seed, "cleaned_rows": len(df)}),
        )
        db.add(ds)
        db.commit()
        db.refresh(ds)

    objs = [
        SensorObservation(
            dataset_id=ds.id,
            timestamp_ms=float(r["timestamp_ms"]),
            channel_id=str(r["channel_id"]),
            signal_amplitude=float(r["signal_amplitude"]),
            noise_floor_db=float(r["noise_floor_db"]),
            snr_db=float(r["snr_db"]),
            frequency_drift_hz=float(r["frequency_drift_hz"]),
            sampling_jitter_ms=float(r["sampling_jitter_ms"]),
            harmonic_distortion=float(r["harmonic_distortion"]),
            packet_integrity=float(r["packet_integrity"]),
            temperature_c=float(r["temperature_c"]),
            signal_to_noise_ratio_linear=float(r["signal_to_noise_ratio_linear"]),
            stability_index=float(r["stability_index"]),
            condition_label=str(r["condition_label"]),
            source_origin="synthetic",
            is_approved_for_training=True,
            is_valid=True,
            validation_notes="OK",
        )
        for _, r in df.iterrows()
    ]
    db.bulk_save_objects(objs)
    db.commit()
    refresh_dataset_counts(db, ds.id)

    log_activity(
        db,
        category="DATA",
        severity="SUCCESS",
        title=f"Generated {len(df)} Synthetic Sensor Records",
        details=f"Dataset '{ds.name}' (seed={payload.seed})",
    )

    return {
        "dataset_id": ds.id,
        "dataset_name": ds.name,
        "inserted_rows": len(df),
        "class_distribution": df["condition_label"].value_counts().to_dict(),
    }


@router.post("/upload-csv")
async def upload_sensor_csv(
    file: UploadFile = File(...),
    dataset_name: Optional[str] = Form(None),
    dataset_id: Optional[int] = Form(None),
    approve_for_training: bool = Form(True),
    db: Session = Depends(get_db),
):
    import pandas as pd
    from ..ml.data_generator import validate_and_clean_sensor_df
    from ..ml.sensor_engine import predict_sensor_rows

    content = await file.read()
    try:
        raw_df = pd.read_csv(io.BytesIO(content))
        cleaned_df, summary = validate_and_clean_sensor_df(raw_df)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"CSV validation failed: {exc}")

    if dataset_id:
        ds = db.query(Dataset).filter(Dataset.id == dataset_id, Dataset.domain == "sensor").first()
        if not ds:
            raise HTTPException(status_code=404, detail="Target sensor dataset not found.")
    else:
        name = dataset_name or f"CSV-{file.filename or 'sensor'}-{pd.Timestamp.utcnow().strftime('%H%M%S')}"
        csv_path = DATASETS_DIR / f"{name.replace(' ', '_')}.csv"
        cleaned_df.to_csv(csv_path, index=False)
        ds = Dataset(
            name=name,
            domain="sensor",
            source_type="experimental",
            description=f"Ingested CSV sensor telemetry from {file.filename}.",
            file_path=str(csv_path),
            validation_summary=json.dumps(summary),
        )
        db.add(ds)
        db.commit()
        db.refresh(ds)

    active_model = _get_active_sensor_model(db)
    preds = None
    if active_model and not cleaned_df.empty:
        features = json.loads(active_model.selected_features_json)
        preds = predict_sensor_rows(
            cleaned_df,
            model_family=active_model.model_family,
            artifact_path=active_model.artifact_path,
            scaler_path=active_model.scaler_path,
            selected_features=features,
        )

    objs = []
    for idx, row in cleaned_df.iterrows():
        pred = preds[idx] if preds else None
        lbl = row["condition_label"] if pd.notna(row["condition_label"]) else None
        objs.append(
            SensorObservation(
                dataset_id=ds.id,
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
                condition_label=lbl,
                predicted_label=pred["predicted_label"] if pred else None,
                prediction_confidence=pred["confidence"] if pred else None,
                source_origin="csv_experimental",
                is_approved_for_training=bool(approve_for_training and lbl is not None),
                is_valid=bool(row["is_valid"]),
                validation_notes=str(row["validation_notes"]),
            )
        )

    db.bulk_save_objects(objs)
    db.commit()
    refresh_dataset_counts(db, ds.id)

    log_activity(
        db,
        category="DATA",
        severity="SUCCESS",
        title=f"Ingested Sensor CSV '{file.filename}'",
        details=f"Cleaned {summary['cleaned_rows']} rows ({summary['missing_values_imputed']} imputed, {summary['out_of_range_flagged']} flagged).",
    )

    return {
        "dataset_id": ds.id,
        "dataset_name": ds.name,
        "validation_summary": summary,
        "inserted_rows": len(objs),
    }


@router.post("/approve")
def approve_sensor_observations(payload: ApproveObservationsRequest, db: Session = Depends(get_db)):
    if payload.domain != "sensor":
        raise HTTPException(status_code=400, detail="Expected sensor domain.")
    rows = db.query(SensorObservation).filter(SensorObservation.id.in_(payload.observation_ids)).all()
    updated = 0
    dataset_ids = set()
    for r in rows:
        # Only labeled observations can be approved for supervised training
        if payload.approve and not r.condition_label and r.predicted_label:
            r.condition_label = r.predicted_label
        if r.condition_label:
            r.is_approved_for_training = payload.approve
            updated += 1
            dataset_ids.add(r.dataset_id)
    db.commit()
    for ds_id in dataset_ids:
        refresh_dataset_counts(db, ds_id)

    log_activity(
        db,
        category="DATA",
        severity="INFO",
        title=f"{'Approved' if payload.approve else 'Unapproved'} {updated} Sensor Observation(s)",
        details="Updated training pool eligibility for controlled model improvement.",
    )
    return {"updated_count": updated}
