import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..ml.model_registry import (
    compare_model_versions,
    log_activity,
    seed_initial_data_and_models,
    serialize_model_version,
    train_and_register_model,
)
from ..models import AerodynamicObservation, Dataset, ModelVersion, SensorObservation
from ..schemas import TrainModelRequest

router = APIRouter(prefix="/api/ml", tags=["Machine Learning Lab"])


@router.get("/options")
def get_ml_lab_options(db: Session = Depends(get_db)):
    from ..ml.aero_engine import AERO_MODEL_FAMILIES
    from ..ml.data_generator import AERO_ALL_FEATURES, SENSOR_ALL_FEATURES
    from ..ml.sensor_engine import SENSOR_MODEL_FAMILIES

    seed_initial_data_and_models(db)
    datasets = db.query(Dataset).order_by(Dataset.id.asc()).all()
    ds_list = []
    for d in datasets:
        if d.domain == "sensor":
            synth_cnt = db.query(SensorObservation).filter(SensorObservation.dataset_id == d.id, SensorObservation.source_origin == "synthetic").count()
            exp_cnt = db.query(SensorObservation).filter(SensorObservation.dataset_id == d.id, SensorObservation.source_origin != "synthetic").count()
        else:
            synth_cnt = db.query(AerodynamicObservation).filter(AerodynamicObservation.dataset_id == d.id, AerodynamicObservation.source_origin == "synthetic").count()
            exp_cnt = db.query(AerodynamicObservation).filter(AerodynamicObservation.dataset_id == d.id, AerodynamicObservation.source_origin != "synthetic").count()
        ds_list.append(
            {
                "id": d.id,
                "name": d.name,
                "domain": d.domain,
                "source_type": d.source_type,
                "description": d.description,
                "row_count": d.row_count,
                "approved_count": d.approved_count,
                "synthetic_count": synth_cnt,
                "experimental_count": exp_cnt,
                "validation_summary": json.loads(d.validation_summary or "{}"),
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
        )

    return {
        "datasets": ds_list,
        "sensor": {
            "features": SENSOR_ALL_FEATURES,
            "model_families": SENSOR_MODEL_FAMILIES,
            "targets": ["condition_label"],
        },
        "aerodynamic": {
            "features": AERO_ALL_FEATURES,
            "model_families": AERO_MODEL_FAMILIES,
            "targets": ["drag_coefficient", "drag_force_n"],
        },
    }


@router.get("/models")
def list_model_versions(domain: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(ModelVersion)
    if domain in ("sensor", "aerodynamic"):
        q = q.filter(ModelVersion.domain == domain)
    rows = q.order_by(ModelVersion.id.desc()).all()
    return {"models": [serialize_model_version(m) for m in rows]}


@router.post("/train")
def train_model_endpoint(payload: TrainModelRequest, db: Session = Depends(get_db)):
    try:
        result = train_and_register_model(
            db=db,
            domain=payload.domain,
            dataset_id=payload.dataset_id,
            model_family=payload.model_family,
            selected_features=payload.selected_features,
            target_column=payload.target_column,
            test_split=payload.test_split,
            random_seed=payload.random_seed,
            epochs=payload.epochs,
            activate_model=payload.activate_model,
            notes=payload.notes,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Training error: {exc}")


@router.post("/models/{model_id}/activate")
def activate_model_version(model_id: int, db: Session = Depends(get_db)):
    m = db.query(ModelVersion).filter(ModelVersion.id == model_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Model version not found.")
    db.query(ModelVersion).filter(ModelVersion.domain == m.domain).update({"is_active": False})
    m.is_active = True
    db.commit()
    db.refresh(m)

    log_activity(
        db,
        category="SYSTEM",
        severity="INFO",
        title=f"Activated {m.domain.title()} Model {m.version_tag}",
        details=f"Model family: {m.model_family}",
    )
    return {"model": serialize_model_version(m)}


@router.get("/compare")
def compare_models(model_a_id: int, model_b_id: int, db: Session = Depends(get_db)):
    a = db.query(ModelVersion).filter(ModelVersion.id == model_a_id).first()
    b = db.query(ModelVersion).filter(ModelVersion.id == model_b_id).first()
    if not a or not b:
        raise HTTPException(status_code=404, detail="One or both model versions not found.")
    if a.domain != b.domain:
        raise HTTPException(status_code=400, detail="Can only compare models from the same domain.")

    return {
        "model_a": serialize_model_version(a),
        "model_b": serialize_model_version(b),
        "delta": compare_model_versions(b, a),
    }
