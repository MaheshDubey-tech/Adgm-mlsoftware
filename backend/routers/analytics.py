from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..ml.model_registry import serialize_model_version
from ..models import AerodynamicObservation, ModelVersion, SensorObservation

router = APIRouter(prefix="/api/analytics", tags=["Performance Analytics"])


@router.get("/performance")
def get_performance_analytics(db: Session = Depends(get_db)):
    sensor_models = (
        db.query(ModelVersion)
        .filter(ModelVersion.domain == "sensor")
        .order_by(ModelVersion.id.asc())
        .all()
    )
    aero_models = (
        db.query(ModelVersion)
        .filter(ModelVersion.domain == "aerodynamic")
        .order_by(ModelVersion.id.asc())
        .all()
    )

    sensor_history = [
        {
            "id": m.id,
            "version": m.version_tag,
            "label": f"{m.version_tag} ({m.model_family[:6]})",
            "model_family": m.model_family,
            "accuracy": round((m.accuracy or 0) * 100, 2),
            "precision": round((m.precision_weighted or 0) * 100, 2),
            "recall": round((m.recall_weighted or 0) * 100, 2),
            "f1": round((m.f1_weighted or 0) * 100, 2),
            "dataset_size": m.total_dataset_size,
            "training_time_ms": m.training_time_ms,
            "is_active": m.is_active,
        }
        for m in sensor_models
    ]

    aero_history = [
        {
            "id": m.id,
            "version": m.version_tag,
            "label": f"{m.version_tag} ({m.model_family[:6]})",
            "model_family": m.model_family,
            "target": m.target_column,
            "mae": m.mae,
            "rmse": m.rmse,
            "r2": round((m.r2 or 0) * 100, 2),
            "r2_raw": m.r2,
            "dataset_size": m.total_dataset_size,
            "training_time_ms": m.training_time_ms,
            "is_active": m.is_active,
        }
        for m in aero_models
    ]

    # Training data distributions from SQLite
    sensor_dist_rows = (
        db.query(SensorObservation.condition_label, SensorObservation.source_origin, func.count(SensorObservation.id))
        .group_by(SensorObservation.condition_label, SensorObservation.source_origin)
        .all()
    )
    sensor_distribution = {}
    for lbl, origin, cnt in sensor_dist_rows:
        key = lbl or "Unlabeled"
        if key not in sensor_distribution:
            sensor_distribution[key] = {"label": key, "synthetic": 0, "experimental": 0, "total": 0}
        if origin == "synthetic":
            sensor_distribution[key]["synthetic"] += int(cnt)
        else:
            sensor_distribution[key]["experimental"] += int(cnt)
        sensor_distribution[key]["total"] += int(cnt)

    aero_regime_rows = (
        db.query(AerodynamicObservation.flow_regime, AerodynamicObservation.source_origin, func.count(AerodynamicObservation.id))
        .group_by(AerodynamicObservation.flow_regime, AerodynamicObservation.source_origin)
        .all()
    )
    aero_distribution = {}
    for regime, origin, cnt in aero_regime_rows:
        if regime not in aero_distribution:
            aero_distribution[regime] = {"regime": regime, "synthetic": 0, "experimental": 0, "total": 0}
        if origin == "synthetic":
            aero_distribution[regime]["synthetic"] += int(cnt)
        else:
            aero_distribution[regime]["experimental"] += int(cnt)
        aero_distribution[regime]["total"] += int(cnt)

    aero_body_rows = (
        db.query(AerodynamicObservation.test_body_type, func.count(AerodynamicObservation.id), func.avg(AerodynamicObservation.drag_coefficient))
        .group_by(AerodynamicObservation.test_body_type)
        .all()
    )
    aero_body_distribution = [
        {"body": b, "count": int(cnt), "avg_cd": round(float(avg_cd or 0), 4)}
        for b, cnt, avg_cd in aero_body_rows
    ]

    return {
        "sensor_history": sensor_history,
        "aero_history": aero_history,
        "sensor_models_full": [serialize_model_version(m) for m in reversed(sensor_models)],
        "aero_models_full": [serialize_model_version(m) for m in reversed(aero_models)],
        "distributions": {
            "sensor_classes": list(sensor_distribution.values()),
            "aero_regimes": list(aero_distribution.values()),
            "aero_bodies": aero_body_distribution,
        },
    }
