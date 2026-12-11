import io
import json
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..database import DATASETS_DIR, get_db
from ..ml.model_registry import log_activity, refresh_dataset_counts, seed_initial_data_and_models
from ..models import AerodynamicObservation, Dataset, ModelVersion
from ..schemas import AeroConditionInput, AeroGenerateRequest, ApproveObservationsRequest

router = APIRouter(prefix="/api/aero", tags=["Aerodynamic Research"])


def _serialize_aero(obs: AerodynamicObservation) -> dict:
    return {
        "id": obs.id,
        "dataset_id": obs.dataset_id,
        "experiment_id": obs.experiment_id,
        "test_body_type": obs.test_body_type,
        "air_density_kg_m3": obs.air_density_kg_m3,
        "air_velocity_m_s": obs.air_velocity_m_s,
        "temperature_k": obs.temperature_k,
        "pressure_pa": obs.pressure_pa,
        "reference_area_m2": obs.reference_area_m2,
        "characteristic_length_m": obs.characteristic_length_m,
        "angle_of_attack_deg": obs.angle_of_attack_deg,
        "reynolds_number": obs.reynolds_number,
        "mach_number": obs.mach_number,
        "dynamic_pressure_pa": obs.dynamic_pressure_pa,
        "flow_regime": obs.flow_regime,
        "drag_coefficient": obs.drag_coefficient,
        "drag_force_n": obs.drag_force_n,
        "predicted_cd": obs.predicted_cd,
        "predicted_drag_force_n": obs.predicted_drag_force_n,
        "source_origin": obs.source_origin,
        "is_approved_for_training": obs.is_approved_for_training,
        "created_at": obs.created_at.isoformat() if obs.created_at else None,
    }


def _get_aero_model(db: Session, model_version_id: Optional[int] = None) -> Optional[ModelVersion]:
    if model_version_id:
        m = db.query(ModelVersion).filter(ModelVersion.id == model_version_id, ModelVersion.domain == "aerodynamic").first()
        if m:
            return m
    m = (
        db.query(ModelVersion)
        .filter(ModelVersion.domain == "aerodynamic", ModelVersion.is_active.is_(True))
        .order_by(ModelVersion.id.desc())
        .first()
    )
    if not m:
        m = (
            db.query(ModelVersion)
            .filter(ModelVersion.domain == "aerodynamic")
            .order_by(ModelVersion.id.desc())
            .first()
        )
    return m


@router.get("/config")
def get_aero_config():
    from ..ml.data_generator import AERO_ALL_FEATURES, TEST_BODY_CONFIGS

    return {
        "test_bodies": list(TEST_BODY_CONFIGS.keys()),
        "body_configs": TEST_BODY_CONFIGS,
        "features": AERO_ALL_FEATURES,
        "safety_scope": "Non-weaponized wind-tunnel calibration & subsonic aerodynamic analytics only.",
    }


@router.get("/observations")
def list_aero_observations(
    dataset_id: Optional[int] = None,
    test_body_type: Optional[str] = None,
    limit: int = 150,
    db: Session = Depends(get_db),
):
    seed_initial_data_and_models(db)
    q = db.query(AerodynamicObservation)
    if dataset_id:
        q = q.filter(AerodynamicObservation.dataset_id == dataset_id)
    if test_body_type and test_body_type != "ALL":
        q = q.filter(AerodynamicObservation.test_body_type == test_body_type)

    total_matching = q.count()
    rows = q.order_by(AerodynamicObservation.id.desc()).limit(min(limit, 500)).all()

    # Attach active ML estimate comparison for scatter / error plots if not stored
    active_model = _get_aero_model(db)
    serialized = [_serialize_aero(r) for r in reversed(rows)]

    if active_model and serialized and active_model.target_column == "drag_coefficient":
        import pandas as pd
        from ..ml.aero_engine import predict_aero_rows

        df_tmp = pd.DataFrame(serialized)
        features = json.loads(active_model.selected_features_json)
        preds = predict_aero_rows(
            df_tmp,
            model_family=active_model.model_family,
            artifact_path=active_model.artifact_path,
            scaler_path=active_model.scaler_path,
            selected_features=features,
        )
        for item, pred_cd in zip(serialized, preds):
            if item["predicted_cd"] is None:
                item["predicted_cd"] = pred_cd
                item["predicted_drag_force_n"] = round(item["dynamic_pressure_pa"] * item["reference_area_m2"] * pred_cd, 4)

    return {
        "total_matching": total_matching,
        "observations": serialized,
        "active_model": {
            "id": active_model.id,
            "version_tag": active_model.version_tag,
            "model_family": active_model.model_family,
            "r2": active_model.r2,
            "mae": active_model.mae,
        }
        if active_model
        else None,
    }


@router.post("/analyze")
def analyze_aerodynamic_condition(payload: AeroConditionInput, db: Session = Depends(get_db)):
    import numpy as np
    import pandas as pd
    from ..ml.aero_engine import predict_aero_rows
    from ..ml.data_generator import compute_aerodynamic_physics

    phys = compute_aerodynamic_physics(
        test_body_type=payload.test_body_type,
        air_density_kg_m3=payload.air_density_kg_m3,
        air_velocity_m_s=payload.air_velocity_m_s,
        temperature_k=payload.temperature_k,
        pressure_pa=payload.pressure_pa,
        reference_area_m2=payload.reference_area_m2,
        characteristic_length_m=payload.characteristic_length_m,
        angle_of_attack_deg=payload.angle_of_attack_deg,
    )

    model = _get_aero_model(db, payload.model_version_id)
    ml_cd = None
    ml_drag_force = None

    single_row = {
        "test_body_type": payload.test_body_type,
        "air_density_kg_m3": payload.air_density_kg_m3,
        "air_velocity_m_s": payload.air_velocity_m_s,
        "temperature_k": payload.temperature_k,
        "pressure_pa": payload.pressure_pa,
        "reference_area_m2": payload.reference_area_m2,
        "characteristic_length_m": payload.characteristic_length_m,
        "angle_of_attack_deg": payload.angle_of_attack_deg,
        "reynolds_number": phys["reynolds_number"],
        "mach_number": phys["mach_number"],
        "dynamic_pressure_pa": phys["dynamic_pressure_pa"],
        "body_type_code": phys["body_type_code"],
    }

    if model:
        features = json.loads(model.selected_features_json)
        pred_val = predict_aero_rows(
            pd.DataFrame([single_row]),
            model_family=model.model_family,
            artifact_path=model.artifact_path,
            scaler_path=model.scaler_path,
            selected_features=features,
        )[0]
        if model.target_column == "drag_coefficient":
            ml_cd = pred_val
            ml_drag_force = round(phys["dynamic_pressure_pa"] * payload.reference_area_m2 * ml_cd, 4)
        else:
            ml_drag_force = pred_val
            denom = max(1e-6, phys["dynamic_pressure_pa"] * payload.reference_area_m2)
            ml_cd = round(ml_drag_force / denom, 5)

    # Error analysis against experimental measurement (if provided) or reference physics model
    reference_cd = payload.measured_cd if payload.measured_cd is not None else phys["reference_cd"]
    reference_force = phys["dynamic_pressure_pa"] * payload.reference_area_m2 * reference_cd
    reference_source = "experimental_measured" if payload.measured_cd is not None else "analytical_reference"

    error_analysis = None
    if ml_cd is not None:
        abs_cd_err = abs(reference_cd - ml_cd)
        pct_cd_err = (abs_cd_err / max(1e-6, reference_cd)) * 100.0
        abs_force_err = abs(reference_force - (ml_drag_force or 0.0))
        error_analysis = {
            "reference_source": reference_source,
            "reference_cd": round(reference_cd, 5),
            "ml_estimated_cd": round(ml_cd, 5),
            "abs_cd_error": round(abs_cd_err, 5),
            "pct_cd_error": round(pct_cd_err, 2),
            "reference_drag_force_n": round(reference_force, 4),
            "ml_estimated_drag_force_n": ml_drag_force,
            "abs_force_error_n": round(abs_force_err, 4),
        }

    # Controlled Velocity Sweep (15 to 115 m/s) for airflow comparison chart
    velocities = np.linspace(15.0, 115.0, 15)
    sweep_rows = []
    sweep_inputs = []
    for v in velocities:
        p_v = compute_aerodynamic_physics(
            test_body_type=payload.test_body_type,
            air_density_kg_m3=payload.air_density_kg_m3,
            air_velocity_m_s=float(v),
            temperature_k=payload.temperature_k,
            pressure_pa=payload.pressure_pa,
            reference_area_m2=payload.reference_area_m2,
            characteristic_length_m=payload.characteristic_length_m,
            angle_of_attack_deg=payload.angle_of_attack_deg,
        )
        sweep_inputs.append(
            {
                "test_body_type": payload.test_body_type,
                "air_density_kg_m3": payload.air_density_kg_m3,
                "air_velocity_m_s": round(float(v), 2),
                "temperature_k": payload.temperature_k,
                "pressure_pa": payload.pressure_pa,
                "reference_area_m2": payload.reference_area_m2,
                "characteristic_length_m": payload.characteristic_length_m,
                "angle_of_attack_deg": payload.angle_of_attack_deg,
                "reynolds_number": p_v["reynolds_number"],
                "mach_number": p_v["mach_number"],
                "dynamic_pressure_pa": p_v["dynamic_pressure_pa"],
                "body_type_code": p_v["body_type_code"],
            }
        )
        sweep_rows.append(
            {
                "velocity_m_s": round(float(v), 1),
                "reynolds_k": round(p_v["reynolds_number"] / 1000.0, 1),
                "flow_regime": p_v["flow_regime"],
                "reference_cd": round(p_v["reference_cd"], 5),
                "reference_drag_n": round(p_v["reference_drag_force_n"], 3),
                "dynamic_pressure_pa": round(p_v["dynamic_pressure_pa"], 1),
            }
        )

    if model and sweep_inputs:
        features = json.loads(model.selected_features_json)
        sweep_preds = predict_aero_rows(
            pd.DataFrame(sweep_inputs),
            model_family=model.model_family,
            artifact_path=model.artifact_path,
            scaler_path=model.scaler_path,
            selected_features=features,
        )
        for row_s, p_val, inp_s in zip(sweep_rows, sweep_preds, sweep_inputs):
            if model.target_column == "drag_coefficient":
                row_s["ml_cd"] = p_val
                row_s["ml_drag_n"] = round(inp_s["dynamic_pressure_pa"] * payload.reference_area_m2 * p_val, 3)
            else:
                row_s["ml_drag_n"] = p_val
                row_s["ml_cd"] = round(p_val / max(1e-6, inp_s["dynamic_pressure_pa"] * payload.reference_area_m2), 5)

    saved_obs = None
    if payload.save_observation:
        ds_id = payload.dataset_id
        if not ds_id:
            ds = db.query(Dataset).filter(Dataset.domain == "aerodynamic").order_by(Dataset.id.asc()).first()
            ds_id = ds.id if ds else None
        if ds_id:
            obs = AerodynamicObservation(
                dataset_id=ds_id,
                experiment_id=payload.experiment_id,
                test_body_type=payload.test_body_type,
                air_density_kg_m3=payload.air_density_kg_m3,
                air_velocity_m_s=payload.air_velocity_m_s,
                temperature_k=payload.temperature_k,
                pressure_pa=payload.pressure_pa,
                reference_area_m2=payload.reference_area_m2,
                characteristic_length_m=payload.characteristic_length_m,
                angle_of_attack_deg=payload.angle_of_attack_deg,
                reynolds_number=round(phys["reynolds_number"], 2),
                mach_number=round(phys["mach_number"], 5),
                dynamic_pressure_pa=round(phys["dynamic_pressure_pa"], 3),
                flow_regime=phys["flow_regime"],
                drag_coefficient=round(reference_cd, 5),
                drag_force_n=round(reference_force, 4),
                predicted_cd=ml_cd,
                predicted_drag_force_n=ml_drag_force,
                source_origin="experimental" if payload.measured_cd is not None else "manual",
                is_approved_for_training=bool(payload.approve_for_training),
            )
            db.add(obs)
            db.commit()
            db.refresh(obs)
            refresh_dataset_counts(db, ds_id)
            saved_obs = _serialize_aero(obs)

            log_activity(
                db,
                category="INFERENCE",
                severity="INFO",
                title=f"Wind-Tunnel Experiment {payload.experiment_id} Logged",
                details=f"{payload.test_body_type} @ {payload.air_velocity_m_s}m/s | Re={phys['reynolds_number']:.0f} ({phys['flow_regime']}) | Cd_ref={reference_cd:.4f}",
            )

    return {
        "experiment_id": payload.experiment_id,
        "test_body_type": payload.test_body_type,
        "physics": {
            "reynolds_number": round(phys["reynolds_number"], 2),
            "mach_number": round(phys["mach_number"], 5),
            "dynamic_pressure_pa": round(phys["dynamic_pressure_pa"], 3),
            "dynamic_viscosity_pa_s": round(phys["dynamic_viscosity_pa_s"], 8),
            "flow_regime": phys["flow_regime"],
            "reference_cd": round(phys["reference_cd"], 5),
            "reference_drag_force_n": round(phys["reference_drag_force_n"], 4),
        },
        "ml_estimate": {
            "model_version": model.version_tag,
            "model_family": model.model_family,
            "predicted_cd": ml_cd,
            "predicted_drag_force_n": ml_drag_force,
        }
        if model
        else None,
        "error_analysis": error_analysis,
        "velocity_sweep": sweep_rows,
        "saved_observation": saved_obs,
    }


@router.post("/generate")
def generate_aero_data(payload: AeroGenerateRequest, db: Session = Depends(get_db)):
    import pandas as pd
    from ..ml.data_generator import generate_synthetic_aero_dataset

    df = generate_synthetic_aero_dataset(
        count=payload.count,
        seed=payload.seed,
        source_type=payload.source_type,
    )

    if payload.append_to_dataset_id:
        ds = db.query(Dataset).filter(Dataset.id == payload.append_to_dataset_id, Dataset.domain == "aerodynamic").first()
        if not ds:
            raise HTTPException(status_code=404, detail="Target aerodynamic dataset not found.")
    else:
        name = payload.dataset_name or f"WindTunnel-Seed{payload.seed}-{payload.count}"
        existing = db.query(Dataset).filter(Dataset.name == name).first()
        if existing:
            name = f"{name}-{pd.Timestamp.utcnow().strftime('%H%M%S')}"
        csv_path = DATASETS_DIR / f"{name}.csv"
        df.to_csv(csv_path, index=False)
        ds = Dataset(
            name=name,
            domain="aerodynamic",
            source_type=payload.source_type,
            description=f"Wind-tunnel aerodynamic dataset (N={payload.count}, seed={payload.seed}).",
            file_path=str(csv_path),
            row_count=len(df),
            approved_count=len(df),
            validation_summary=json.dumps({"seed": payload.seed, "cleaned_rows": len(df)}),
        )
        db.add(ds)
        db.commit()
        db.refresh(ds)

    objs = [
        AerodynamicObservation(
            dataset_id=ds.id,
            experiment_id=str(r["experiment_id"]),
            test_body_type=str(r["test_body_type"]),
            air_density_kg_m3=float(r["air_density_kg_m3"]),
            air_velocity_m_s=float(r["air_velocity_m_s"]),
            temperature_k=float(r["temperature_k"]),
            pressure_pa=float(r["pressure_pa"]),
            reference_area_m2=float(r["reference_area_m2"]),
            characteristic_length_m=float(r["characteristic_length_m"]),
            angle_of_attack_deg=float(r["angle_of_attack_deg"]),
            reynolds_number=float(r["reynolds_number"]),
            mach_number=float(r["mach_number"]),
            dynamic_pressure_pa=float(r["dynamic_pressure_pa"]),
            flow_regime=str(r["flow_regime"]),
            drag_coefficient=float(r["drag_coefficient"]),
            drag_force_n=float(r["drag_force_n"]),
            source_origin=payload.source_type,
            is_approved_for_training=True,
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
        title=f"Generated {len(df)} Aerodynamic Wind-Tunnel Records",
        details=f"Dataset '{ds.name}' (seed={payload.seed})",
    )

    return {
        "dataset_id": ds.id,
        "dataset_name": ds.name,
        "inserted_rows": len(df),
        "flow_regime_distribution": df["flow_regime"].value_counts().to_dict(),
    }


@router.post("/upload-csv")
async def upload_aero_csv(
    file: UploadFile = File(...),
    dataset_name: Optional[str] = Form(None),
    dataset_id: Optional[int] = Form(None),
    approve_for_training: bool = Form(True),
    db: Session = Depends(get_db),
):
    import pandas as pd
    from ..ml.data_generator import validate_and_clean_aero_df

    content = await file.read()
    try:
        raw_df = pd.read_csv(io.BytesIO(content))
        cleaned_df, summary = validate_and_clean_aero_df(raw_df)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"CSV validation failed: {exc}")

    if dataset_id:
        ds = db.query(Dataset).filter(Dataset.id == dataset_id, Dataset.domain == "aerodynamic").first()
        if not ds:
            raise HTTPException(status_code=404, detail="Target aerodynamic dataset not found.")
    else:
        name = dataset_name or f"AeroCSV-{file.filename or 'tunnel'}-{pd.Timestamp.utcnow().strftime('%H%M%S')}"
        csv_path = DATASETS_DIR / f"{name.replace(' ', '_')}.csv"
        cleaned_df.to_csv(csv_path, index=False)
        ds = Dataset(
            name=name,
            domain="aerodynamic",
            source_type="experimental",
            description=f"Experimental wind-tunnel CSV uploaded from {file.filename}.",
            file_path=str(csv_path),
            validation_summary=json.dumps(summary),
        )
        db.add(ds)
        db.commit()
        db.refresh(ds)

    objs = [
        AerodynamicObservation(
            dataset_id=ds.id,
            experiment_id=str(r["experiment_id"]),
            test_body_type=str(r["test_body_type"]),
            air_density_kg_m3=float(r["air_density_kg_m3"]),
            air_velocity_m_s=float(r["air_velocity_m_s"]),
            temperature_k=float(r["temperature_k"]),
            pressure_pa=float(r["pressure_pa"]),
            reference_area_m2=float(r["reference_area_m2"]),
            characteristic_length_m=float(r["characteristic_length_m"]),
            angle_of_attack_deg=float(r["angle_of_attack_deg"]),
            reynolds_number=float(r["reynolds_number"]),
            mach_number=float(r["mach_number"]),
            dynamic_pressure_pa=float(r["dynamic_pressure_pa"]),
            flow_regime=str(r["flow_regime"]),
            drag_coefficient=float(r["drag_coefficient"]),
            drag_force_n=float(r["drag_force_n"]),
            source_origin="experimental",
            is_approved_for_training=bool(approve_for_training),
        )
        for _, r in cleaned_df.iterrows()
    ]
    db.bulk_save_objects(objs)
    db.commit()
    refresh_dataset_counts(db, ds.id)

    log_activity(
        db,
        category="DATA",
        severity="SUCCESS",
        title=f"Ingested Aerodynamic CSV '{file.filename}'",
        details=f"Cleaned {summary['cleaned_rows']} rows.",
    )

    return {
        "dataset_id": ds.id,
        "dataset_name": ds.name,
        "validation_summary": summary,
        "inserted_rows": len(objs),
    }


@router.post("/approve")
def approve_aero_observations(payload: ApproveObservationsRequest, db: Session = Depends(get_db)):
    if payload.domain != "aerodynamic":
        raise HTTPException(status_code=400, detail="Expected aerodynamic domain.")
    rows = db.query(AerodynamicObservation).filter(AerodynamicObservation.id.in_(payload.observation_ids)).all()
    dataset_ids = set()
    for r in rows:
        r.is_approved_for_training = payload.approve
        dataset_ids.add(r.dataset_id)
    db.commit()
    for ds_id in dataset_ids:
        refresh_dataset_counts(db, ds_id)
    return {"updated_count": len(rows)}
