from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..database import REPORTS_DIR, get_db
from ..ml.model_registry import log_activity, serialize_model_version
from ..models import AerodynamicObservation, Dataset, ModelVersion, SensorObservation
from ..schemas import ReportRequest

router = APIRouter(prefix="/api/reports", tags=["Research Reports"])


@router.get("/preview")
def get_report_preview(db: Session = Depends(get_db)):
    datasets = db.query(Dataset).all()
    sensor_models = db.query(ModelVersion).filter(ModelVersion.domain == "sensor").order_by(ModelVersion.id.desc()).all()
    aero_models = db.query(ModelVersion).filter(ModelVersion.domain == "aerodynamic").order_by(ModelVersion.id.desc()).all()

    sensor_synth = db.query(SensorObservation).filter(SensorObservation.source_origin == "synthetic").count()
    sensor_exp = db.query(SensorObservation).filter(SensorObservation.source_origin != "synthetic").count()
    aero_synth = db.query(AerodynamicObservation).filter(AerodynamicObservation.source_origin == "synthetic").count()
    aero_exp = db.query(AerodynamicObservation).filter(AerodynamicObservation.source_origin != "synthetic").count()

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    generated_files = sorted(
        [
            {
                "filename": p.name,
                "size_kb": round(p.stat().st_size / 1024.0, 1),
                "download_url": f"/api/reports/download/{p.name}",
            }
            for p in REPORTS_DIR.glob("*.pdf")
        ],
        key=lambda x: x["filename"],
        reverse=True,
    )

    return {
        "provenance": {
            "sensor_synthetic": sensor_synth,
            "sensor_experimental": sensor_exp,
            "aero_synthetic": aero_synth,
            "aero_experimental": aero_exp,
        },
        "dataset_count": len(datasets),
        "sensor_models": [serialize_model_version(m) for m in sensor_models],
        "aero_models": [serialize_model_version(m) for m in aero_models],
        "existing_reports": generated_files,
    }


@router.post("/generate")
def create_research_report(payload: ReportRequest, db: Session = Depends(get_db)):
    from ..services.report_generator import generate_research_pdf

    info = generate_research_pdf(
        db=db,
        title=payload.title,
        author=payload.author,
        include_sensor_model_id=payload.include_sensor_model_id,
        include_aero_model_id=payload.include_aero_model_id,
        notes=payload.notes,
    )
    log_activity(
        db,
        category="REPORT",
        severity="SUCCESS",
        title=f"Generated Research PDF: {info['filename']}",
        details=f"Sensor(synth={info['synthetic_sensor_count']}, exp={info['experimental_sensor_count']}) | Aero(synth={info['synthetic_aero_count']}, exp={info['experimental_aero_count']})",
    )
    return {
        **info,
        "download_url": f"/api/reports/download/{info['filename']}",
    }


@router.get("/download/{filename}")
def download_research_report(filename: str):
    safe_name = Path(filename).name
    target = REPORTS_DIR / safe_name
    if not target.exists() or target.suffix.lower() != ".pdf":
        raise HTTPException(status_code=404, detail="Report PDF not found.")
    return FileResponse(
        path=str(target),
        media_type="application/pdf",
        filename=safe_name,
    )
