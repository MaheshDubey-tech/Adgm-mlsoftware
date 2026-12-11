from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..ml.model_registry import seed_initial_data_and_models, serialize_model_version
from ..models import ActivityLog, AerodynamicObservation, Dataset, ModelVersion, SensorObservation

router = APIRouter(prefix="/api/overview", tags=["Overview"])


@router.get("")
def get_command_overview(db: Session = Depends(get_db)):
    seed_initial_data_and_models(db)
    datasets = db.query(Dataset).order_by(Dataset.id.asc()).all()
    sensor_models = (
        db.query(ModelVersion)
        .filter(ModelVersion.domain == "sensor")
        .order_by(ModelVersion.id.desc())
        .all()
    )
    aero_models = (
        db.query(ModelVersion)
        .filter(ModelVersion.domain == "aerodynamic")
        .order_by(ModelVersion.id.desc())
        .all()
    )

    active_sensor = next((m for m in sensor_models if m.is_active), sensor_models[0] if sensor_models else None)
    active_aero = next((m for m in aero_models if m.is_active), aero_models[0] if aero_models else None)

    total_sensor_obs = db.query(SensorObservation).count()
    total_aero_obs = db.query(AerodynamicObservation).count()

    # Sensor condition breakdown
    condition_rows = (
        db.query(SensorObservation.condition_label, func.count(SensorObservation.id))
        .group_by(SensorObservation.condition_label)
        .all()
    )
    sensor_status_breakdown = {
        (lbl if lbl else "Unlabeled"): int(cnt) for lbl, cnt in condition_rows
    }

    # Mean SNR and Stability Index for overall sensor health
    avg_snr = db.query(func.avg(SensorObservation.snr_db)).scalar() or 0.0
    avg_stability = db.query(func.avg(SensorObservation.stability_index)).scalar() or 0.0
    pending_approval_sensor = (
        db.query(SensorObservation)
        .filter(SensorObservation.is_approved_for_training.is_(False))
        .count()
    )
    pending_approval_aero = (
        db.query(AerodynamicObservation)
        .filter(AerodynamicObservation.is_approved_for_training.is_(False))
        .count()
    )

    recent_experiments = [
        serialize_model_version(m)
        for m in db.query(ModelVersion).order_by(ModelVersion.id.desc()).limit(6).all()
    ]

    logs = db.query(ActivityLog).order_by(ActivityLog.id.desc()).limit(15).all()
    activity = [
        {
            "id": l.id,
            "category": l.category,
            "severity": l.severity,
            "title": l.title,
            "details": l.details,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in logs
    ]

    return {
        "system_status": "OPERATIONAL",
        "training_status": "READY",
        "active_models": {
            "sensor": serialize_model_version(active_sensor) if active_sensor else None,
            "aerodynamic": serialize_model_version(active_aero) if active_aero else None,
        },
        "counts": {
            "total_datasets": len(datasets),
            "total_models": len(sensor_models) + len(aero_models),
            "sensor_observations": total_sensor_obs,
            "aero_observations": total_aero_obs,
            "total_records": total_sensor_obs + total_aero_obs,
            "pending_approval": pending_approval_sensor + pending_approval_aero,
        },
        "sensor_health": {
            "avg_snr_db": round(float(avg_snr), 2),
            "avg_stability_index": round(float(avg_stability), 2),
            "breakdown": sensor_status_breakdown,
        },
        "recent_experiments": recent_experiments,
        "activity_logs": activity,
    }
