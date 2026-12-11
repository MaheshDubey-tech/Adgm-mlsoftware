import io
import sys
import time
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

STUDIO_DIR = Path(__file__).resolve().parent.parent.parent / "adgm_research_studio"
if str(STUDIO_DIR) not in sys.path:
    sys.path.insert(0, str(STUDIO_DIR))

from core.config import EVIDENCE_DESCRIPTIONS, EVIDENCE_LEVELS, SCOPE_NOTICE  # noqa: E402
from database.db import (  # noqa: E402
    add_literature_ref,
    delete_experiment,
    delete_literature_ref,
    delete_vv_record,
    fetch_all,
    init_db,
    register_dataset,
    save_embedded_benchmark,
    save_experiment,
    save_ml_benchmark,
    save_simulation_run,
    upsert_vv_record,
)

router = APIRouter(prefix="/api/studio", tags=["ADGM Research Studio"])

_DB_READY = False


def _ensure_db():
    global _DB_READY
    if not _DB_READY:
        init_db()
        _DB_READY = True


# ---------------- Pydantic Schemas ----------------
class ExperimentCreate(BaseModel):
    experiment_code: str
    module: str
    title: str
    evidence_level: str = "Proposed"
    notes: str = ""


class MLRunRequest(BaseModel):
    dataset_choice: str = "Wine Recognition (UCI Public)"
    model_name: str = "Logistic Regression"
    feature_cols: Optional[List[str]] = None
    test_size: float = Field(default=0.25, ge=0.1, le=0.45)
    random_state: int = 42
    epochs: int = Field(default=80, ge=10, le=300)
    run_all: bool = False


class PerfRunRequest(BaseModel):
    model_file_path: str
    model_name: str
    dataset_name: str
    iterations: int = Field(default=200, ge=20, le=2000)


class CantileverRequest(BaseModel):
    length_m: float = Field(default=1.2, gt=0.05, le=20.0)
    youngs_modulus_gpa: float = Field(default=68.9, gt=0.5, le=1000.0)
    width_m: float = Field(default=0.05, gt=0.001, le=2.0)
    height_m: float = Field(default=0.03, gt=0.001, le=2.0)
    tip_load_n: float = Field(default=250.0, ge=0.0, le=100000.0)
    distributed_load_n_m: float = Field(default=40.0, ge=0.0, le=50000.0)
    num_nodes: int = Field(default=61, ge=15, le=251)
    save_to_db: bool = False


class HeatRequest(BaseModel):
    length_m: float = Field(default=0.4, gt=0.02, le=5.0)
    alpha_mm2_s: float = Field(default=68.9, gt=0.5, le=500.0)
    t_init_c: float = 25.0
    t_left_c: float = 160.0
    t_right_c: float = 35.0
    total_time_s: float = Field(default=120.0, gt=1.0, le=3600.0)
    nx: int = Field(default=51, ge=15, le=121)
    nt: int = Field(default=120, ge=10, le=600)
    scheme: str = "Crank-Nicolson (Implicit)"
    save_to_db: bool = False


class SignalRequest(BaseModel):
    waveform_type: str = "Multi-Tone Sinusoid"
    sample_rate_hz: float = Field(default=1000.0, ge=200.0, le=5000.0)
    duration_s: float = 1.0
    base_freq_hz: float = Field(default=14.0, ge=1.0, le=100.0)
    target_snr_db: float = Field(default=12.0, ge=-10.0, le=45.0)
    filter_type: str = "Butterworth Low-Pass"
    cutoff_hz: float = Field(default=45.0, ge=2.0, le=400.0)
    window_len: int = Field(default=15, ge=5, le=75)
    seed: int = 42


class VVCreateRequest(BaseModel):
    experiment_id: str
    research_objective: str
    mathematical_model: str
    input_parameters: str
    reference_source: str
    expected_result: str
    actual_result: str
    absolute_error: Optional[float] = None
    relative_error_pct: Optional[float] = None
    uncertainty: str
    validation_status: str
    limitations: str


class SensitivityRequest(BaseModel):
    length_m: float = 1.2
    youngs_modulus_gpa: float = 68.9
    tip_load_n: float = 250.0
    modulus_uncertainty_pct: float = 3.0
    load_uncertainty_pct: float = 2.5


class LiteratureCreateRequest(BaseModel):
    title: str
    authors: str
    pub_year: int = 2023
    venue: str = "Journal / Conference"
    doi_or_url: str = "N/A"
    methodology: str = "N/A"
    findings: str = "N/A"
    limitations: str = "N/A"
    relevance: str = "N/A"


class StudioReportRequest(BaseModel):
    title: str = "ADGM Research Studio — Engineering & ML Validation Report"
    author: str = "ADGM Engineering Research Group"
    conclusions: str = ""


# ---------------- Endpoints ----------------
@router.get("/overview")
def studio_overview():
    _ensure_db()
    datasets = fetch_all("datasets")
    experiments = fetch_all("experiments")
    ml_runs = fetch_all("ml_benchmarks")
    emb_runs = fetch_all("embedded_benchmarks")
    sim_runs = fetch_all("simulation_runs")
    vv_rows = fetch_all("vv_records")

    counts_map = {lvl: 0 for lvl in EVIDENCE_LEVELS}
    for e in experiments:
        counts_map[e["evidence_level"]] = counts_map.get(e["evidence_level"], 0) + 1
    for r in ml_runs:
        counts_map[r["evidence_level"]] = counts_map.get(r["evidence_level"], 0) + 1
    for r in emb_runs:
        counts_map[r["evidence_level"]] = counts_map.get(r["evidence_level"], 0) + 1
    for s in sim_runs:
        counts_map[s["evidence_level"]] = counts_map.get(s["evidence_level"], 0) + 1
    for v in vv_rows:
        counts_map[v["validation_status"]] = counts_map.get(v["validation_status"], 0) + 1

    return {
        "scope_notice": SCOPE_NOTICE,
        "evidence_levels": EVIDENCE_LEVELS,
        "evidence_descriptions": EVIDENCE_DESCRIPTIONS,
        "counts": {
            "completed_executions": len(ml_runs) + len(emb_runs) + len(sim_runs),
            "ml_runs": len(ml_runs),
            "perf_runs": len(emb_runs),
            "sim_runs": len(sim_runs),
            "vv_runs": len(vv_rows),
            "datasets": len(datasets),
            "pending_validation": sum(1 for e in experiments if e["evidence_level"] == "Proposed")
            + sum(1 for v in vv_rows if v["validation_status"] in ("Proposed", "Simulated")),
            "independently_validated": sum(1 for v in vv_rows if v["validation_status"] == "Independently validated"),
        },
        "evidence_breakdown": [{"level": k, "count": v} for k, v in counts_map.items()],
        "experiments": experiments,
        "latest_ml": ml_runs[:5],
        "latest_sims": sim_runs[:5],
    }


@router.post("/experiments")
def create_studio_experiment(payload: ExperimentCreate):
    _ensure_db()
    if payload.evidence_level not in EVIDENCE_LEVELS:
        raise HTTPException(status_code=400, detail="Invalid evidence level")
    save_experiment(
        payload.experiment_code,
        payload.module,
        payload.title,
        payload.evidence_level,
        {"defined_by": "researcher"},
        {"status": payload.evidence_level},
        payload.notes,
    )
    return {"status": "ok"}


@router.delete("/experiments/{experiment_id}")
def remove_studio_experiment(experiment_id: int):
    _ensure_db()
    delete_experiment(experiment_id)
    return {"status": "ok"}


@router.get("/ml/datasets")
def get_ml_datasets_info(choice: str = "Wine Recognition (UCI Public)"):
    from ml_benchmarks.datasets import inspect_dataframe, load_benign_dataset
    from ml_benchmarks.trainer import SUPPORTED_MODELS

    _ensure_db()
    df, target_col, meta = load_benign_dataset(choice)
    info = inspect_dataframe(df, target_col)
    register_dataset(
        name=meta["name"],
        provenance=meta["provenance"],
        is_synthetic=meta["is_synthetic"],
        row_count=len(df),
        feature_count=len(info["numeric_features"]),
        target_column=target_col,
        file_path=meta.get("file_path", "sklearn.datasets"),
        description=meta["description"],
    )
    history = fetch_all("ml_benchmarks")
    return {
        "available_datasets": [
            "Wine Recognition (UCI Public)",
            "Breast Cancer Diagnostic (UCI Public)",
            "Iris Botanical (UCI Public)",
            "Synthetic Environmental Calibration (Demo)",
        ],
        "supported_models": SUPPORTED_MODELS,
        "meta": meta,
        "inspection": {
            "row_count": info["row_count"],
            "column_count": info["column_count"],
            "total_missing": info["total_missing"],
            "missing_table": info["missing_table"].to_dict(orient="records"),
            "class_distribution": [
                {"name": k, "count": v} for k, v in info["class_distribution"].items()
            ],
            "numeric_features": info["numeric_features"],
            "preview_rows": df.head(6).to_dict(orient="records"),
        },
        "history": history,
    }


@router.post("/ml/run")
def run_studio_ml_benchmark(payload: MLRunRequest):
    from ml_benchmarks.datasets import inspect_dataframe, load_benign_dataset
    from ml_benchmarks.trainer import SUPPORTED_MODELS, train_and_evaluate_classifier

    _ensure_db()
    df, target_col, meta = load_benign_dataset(payload.dataset_choice)
    info = inspect_dataframe(df, target_col)
    features = payload.feature_cols or info["numeric_features"]
    models_to_run = SUPPORTED_MODELS if payload.run_all else [payload.model_name]

    results = []
    for m_name in models_to_run:
        res = train_and_evaluate_classifier(
            df=df,
            feature_cols=features,
            target_col=target_col,
            model_name=m_name,
            test_size=payload.test_size,
            random_state=payload.random_state,
            epochs=payload.epochs,
        )
        exp_code = f"MLB-{int(time.time() * 100) % 100000}-{m_name[:3].upper()}"
        save_ml_benchmark(
            {
                "experiment_code": exp_code,
                "dataset_name": meta["name"],
                "dataset_provenance": meta["provenance"],
                "model_name": m_name,
                "accuracy": res["accuracy"],
                "precision_w": res["precision_w"],
                "recall_w": res["recall_w"],
                "f1_w": res["f1_w"],
                "train_time_ms": res["train_time_ms"],
                "inference_time_ms": res["inference_time_ms"],
                "train_size": res["train_size"],
                "test_size": res["test_size"],
                "confusion_matrix": res["confusion_matrix"],
                "class_labels": res["class_labels"],
                "model_file_path": res["model_file_path"],
                "evidence_level": "Measured",
            }
        )
        results.append(
            {
                "experiment_code": exp_code,
                "model_name": res["model_name"],
                "accuracy": res["accuracy"],
                "precision_w": res["precision_w"],
                "recall_w": res["recall_w"],
                "f1_w": res["f1_w"],
                "train_time_ms": res["train_time_ms"],
                "inference_time_ms": res["inference_time_ms"],
                "train_size": res["train_size"],
                "test_size": res["test_size"],
                "confusion_matrix": res["confusion_matrix"],
                "class_labels": res["class_labels"],
                "model_file_path": res["model_file_path"],
                "loss_curve": [
                    {"epoch": i + 1, "loss": round(v, 5)}
                    for i, v in enumerate(res["loss_curve"])
                ],
            }
        )
    return {"results": results, "history": fetch_all("ml_benchmarks")}


@router.post("/ml/upload-csv")
async def run_studio_csv_ml(
    file: UploadFile = File(...),
    target_column: str = Form(...),
    model_name: str = Form("Random Forest"),
    is_synthetic: bool = Form(False),
):
    import pandas as pd
    from ml_benchmarks.datasets import inspect_dataframe
    from ml_benchmarks.trainer import train_and_evaluate_classifier

    _ensure_db()
    content = await file.read()
    df = pd.read_csv(io.BytesIO(content))
    if target_column not in df.columns:
        raise HTTPException(status_code=400, detail=f"Target column '{target_column}' not found.")
    info = inspect_dataframe(df, target_column)
    register_dataset(
        name=file.filename or "Uploaded CSV",
        provenance="User-uploaded CSV file",
        is_synthetic=is_synthetic,
        row_count=len(df),
        feature_count=len(info["numeric_features"]),
        target_column=target_column,
        file_path=file.filename or "upload.csv",
        description=f"Uploaded CSV ({len(df)} rows)",
    )
    res = train_and_evaluate_classifier(
        df=df,
        feature_cols=info["numeric_features"],
        target_col=target_column,
        model_name=model_name,
    )
    exp_code = f"MLB-CSV-{int(time.time()) % 100000}"
    save_ml_benchmark(
        {
            "experiment_code": exp_code,
            "dataset_name": file.filename or "Uploaded CSV",
            "dataset_provenance": "User-uploaded CSV file",
            "model_name": model_name,
            "accuracy": res["accuracy"],
            "precision_w": res["precision_w"],
            "recall_w": res["recall_w"],
            "f1_w": res["f1_w"],
            "train_time_ms": res["train_time_ms"],
            "inference_time_ms": res["inference_time_ms"],
            "train_size": res["train_size"],
            "test_size": res["test_size"],
            "confusion_matrix": res["confusion_matrix"],
            "class_labels": res["class_labels"],
            "model_file_path": res["model_file_path"],
            "evidence_level": "Measured",
        }
    )
    return {"experiment_code": exp_code, "result": {k: v for k, v in res.items() if k != "X_test_sample"}}


@router.get("/perf/info")
def studio_perf_info():
    from ml_benchmarks.profiler import get_host_hardware_info

    _ensure_db()
    ml_models = [m for m in fetch_all("ml_benchmarks") if Path(m["model_file_path"]).exists()]
    return {
        "hardware": get_host_hardware_info(),
        "available_models": ml_models,
        "history": fetch_all("embedded_benchmarks"),
    }


@router.post("/perf/run")
def run_studio_perf(payload: PerfRunRequest):
    from ml_benchmarks.profiler import profile_model_latency

    _ensure_db()
    try:
        res = profile_model_latency(payload.model_file_path, iterations=payload.iterations)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    save_embedded_benchmark(
        {
            "model_name": payload.model_name,
            "dataset_name": payload.dataset_name,
            "execution_environment": res["execution_environment"],
            "iterations": res["iterations_completed"],
            "mean_latency_ms": res["mean_latency_ms"],
            "median_latency_ms": res["median_latency_ms"],
            "p95_latency_ms": res["p95_latency_ms"],
            "throughput_sps": res["throughput_sps"],
            "cv_percent": res["cv_percent"],
            "process_memory_mb": res["process_memory_mb"],
            "model_size_kb": res["model_size_kb"],
            "hardware_info": res["hardware_info"],
            "evidence_level": "Measured",
        }
    )
    return {
        "result": {
            **res,
            "trace": [{"iter": i + 1, "latency_ms": v} for i, v in enumerate(res["latencies_ms"])],
        },
        "history": fetch_all("embedded_benchmarks"),
    }


@router.get("/sim/presets")
def get_simulation_presets():
    from simulations.cantilever_beam import MATERIALS_E_GPA
    from simulations.heat_conduction import THERMAL_MATERIALS

    return {
        "beam_materials": MATERIALS_E_GPA,
        "thermal_materials": THERMAL_MATERIALS,
    }


@router.post("/sim/cantilever")
def run_cantilever_sim(payload: CantileverRequest):
    from simulations.cantilever_beam import simulate_cantilever_beam

    _ensure_db()
    res = simulate_cantilever_beam(
        length_m=payload.length_m,
        youngs_modulus_gpa=payload.youngs_modulus_gpa,
        width_m=payload.width_m,
        height_m=payload.height_m,
        tip_load_n=payload.tip_load_n,
        distributed_load_n_m=payload.distributed_load_n_m,
        num_nodes=payload.num_nodes,
    )
    saved_code = None
    if payload.save_to_db:
        saved_code = f"SIM-BEAM-{int(time.time()) % 100000}"
        save_simulation_run(
            {
                "study_name": "Cantilever Beam Deflection",
                "experiment_code": saved_code,
                "parameters": payload.model_dump(),
                "max_abs_error": res["max_abs_error_mm"],
                "rmse": res["rmse_mm"],
                "summary": {
                    "tip_analytical_mm": res["tip_deflection_analytical_mm"],
                    "tip_numerical_mm": res["tip_deflection_numerical_mm"],
                },
                "evidence_level": "Simulated",
            }
        )
        upsert_vv_record(
            {
                "experiment_id": saved_code,
                "research_objective": "Verify finite-difference cantilever deflection against Euler-Bernoulli theory",
                "mathematical_model": "EI * y''(x) = M(x)",
                "input_parameters": f"L={payload.length_m}m, E={payload.youngs_modulus_gpa}GPa, P={payload.tip_load_n}N, N={payload.num_nodes}",
                "reference_source": "Closed-form Euler-Bernoulli analytical equation",
                "expected_result": f"{res['tip_deflection_analytical_mm']:.4f} mm",
                "actual_result": f"{res['tip_deflection_numerical_mm']:.4f} mm",
                "absolute_error": res["max_abs_error_mm"],
                "relative_error_pct": res["rel_tip_error_pct"],
                "uncertainty": "Discretization O(dx^2)",
                "validation_status": "Simulated",
                "limitations": "Assumes small linear-elastic deflections without shear deformation.",
            }
        )

    profile = [
        {
            "x_m": round(float(x), 4),
            "analytical_mm": round(float(-ya), 5),
            "numerical_mm": round(float(-yn), 5),
            "abs_error_mm": round(float(err), 6),
        }
        for x, ya, yn, err in zip(
            res["x_m"],
            res["deflection_analytical_mm"],
            res["deflection_numerical_mm"],
            res["abs_error_mm"],
        )
    ]
    return {
        "saved_code": saved_code,
        "metrics": {
            "tip_deflection_analytical_mm": res["tip_deflection_analytical_mm"],
            "tip_deflection_numerical_mm": res["tip_deflection_numerical_mm"],
            "max_abs_error_mm": res["max_abs_error_mm"],
            "rmse_mm": res["rmse_mm"],
            "rel_tip_error_pct": res["rel_tip_error_pct"],
            "max_bending_stress_mpa": res["max_bending_stress_mpa"],
        },
        "equations": res["equations"],
        "assumptions": res["assumptions"],
        "profile": profile,
    }


@router.post("/sim/heat")
def run_heat_sim(payload: HeatRequest):
    from simulations.heat_conduction import simulate_heat_conduction_1d

    _ensure_db()
    res = simulate_heat_conduction_1d(
        length_m=payload.length_m,
        alpha_mm2_s=payload.alpha_mm2_s,
        t_init_c=payload.t_init_c,
        t_left_c=payload.t_left_c,
        t_right_c=payload.t_right_c,
        total_time_s=payload.total_time_s,
        nx=payload.nx,
        nt=payload.nt,
        scheme=payload.scheme,
    )
    saved_code = None
    if payload.save_to_db:
        saved_code = f"SIM-HEAT-{int(time.time()) % 100000}"
        save_simulation_run(
            {
                "study_name": "1D Transient Heat Conduction",
                "experiment_code": saved_code,
                "parameters": {**payload.model_dump(), "Fo": res["fourier_number"]},
                "max_abs_error": res["max_abs_error_c"],
                "rmse": res["rmse_c"],
                "summary": {"final_midpoint_c": res["final_midpoint_temp_c"], "stability_ok": res["stability_ok"]},
                "evidence_level": "Simulated",
            }
        )
        ref_mid = float(res["mid_analytical_t_c"][-1])
        rel_err = (abs(res["final_midpoint_temp_c"] - ref_mid) / max(1e-9, abs(ref_mid))) * 100.0
        upsert_vv_record(
            {
                "experiment_id": saved_code,
                "research_objective": "Validate 1D transient thermal diffusion PDE solver against Fourier series",
                "mathematical_model": "dT/dt = alpha * d²T/dx²",
                "input_parameters": f"L={payload.length_m}m, alpha={payload.alpha_mm2_s}mm²/s, {payload.scheme}",
                "reference_source": "60-term Fourier sine series analytical solution",
                "expected_result": f"{ref_mid:.3f} C (midpoint)",
                "actual_result": f"{res['final_midpoint_temp_c']:.3f} C (midpoint)",
                "absolute_error": res["max_abs_error_c"],
                "relative_error_pct": round(rel_err, 5),
                "uncertainty": f"Fo={res['fourier_number']:.4f}",
                "validation_status": "Simulated",
                "limitations": "Assumes 1D insulated lateral surface and constant thermal diffusivity.",
            }
        )

    spatial = [
        {
            "x_m": round(float(x), 4),
            "analytical_c": round(float(ta), 3),
            "numerical_c": round(float(tn), 3),
        }
        for x, ta, tn in zip(res["x_m"], res["T_final_analytical_c"], res["T_final_numerical_c"])
    ]
    step_t = max(1, len(res["t_grid_s"]) // 60)
    temporal = [
        {
            "t_s": round(float(res["t_grid_s"][i]), 2),
            "q1_c": round(float(res["T_history_c"][i, res["q1_idx"]]), 3),
            "mid_num_c": round(float(res["T_history_c"][i, res["mid_idx"]]), 3),
            "mid_ana_c": round(float(res["mid_analytical_t_c"][i]), 3),
            "q3_c": round(float(res["T_history_c"][i, res["q3_idx"]]), 3),
        }
        for i in range(0, len(res["t_grid_s"]), step_t)
    ]
    return {
        "saved_code": saved_code,
        "fourier_number": res["fourier_number"],
        "stability_ok": res["stability_ok"],
        "stability_note": res["stability_note"],
        "max_abs_error_c": res["max_abs_error_c"],
        "rmse_c": res["rmse_c"],
        "final_midpoint_temp_c": res["final_midpoint_temp_c"],
        "equations": res["equations"],
        "spatial": spatial,
        "temporal": temporal,
    }


@router.post("/signal/run")
def run_studio_signal(payload: SignalRequest):
    from signal_quality.processor import FILTER_TYPES, WAVEFORM_TYPES, run_signal_quality_experiment

    out = run_signal_quality_experiment(
        waveform_type=payload.waveform_type,
        sample_rate_hz=payload.sample_rate_hz,
        duration_s=payload.duration_s,
        base_freq_hz=payload.base_freq_hz,
        target_snr_db=payload.target_snr_db,
        filter_type=payload.filter_type,
        cutoff_hz=payload.cutoff_hz,
        window_len=payload.window_len,
        seed=payload.seed,
    )
    step = max(1, len(out["t_s"]) // 180)
    time_series = [
        {
            "t_s": round(float(out["t_s"][i]), 4),
            "clean": round(float(out["clean"][i]), 4),
            "noisy": round(float(out["noisy"][i]), 4),
            "reconstructed": round(float(out["reconstructed"][i]), 4),
        }
        for i in range(0, len(out["t_s"]), step)
    ]
    max_f = min(250.0, payload.sample_rate_hz * 0.5)
    spectrum = [
        {
            "freq_hz": round(float(f), 2),
            "clean_db": round(float(fc), 2),
            "noisy_db": round(float(fn), 2),
            "filtered_db": round(float(ff), 2),
        }
        for f, fc, fn, ff in zip(out["freqs_hz"], out["fft_clean_db"], out["fft_noisy_db"], out["fft_filtered_db"])
        if f <= max_f
    ]
    comparison = []
    for f_name in FILTER_TYPES:
        r = run_signal_quality_experiment(
            waveform_type=payload.waveform_type,
            sample_rate_hz=payload.sample_rate_hz,
            duration_s=payload.duration_s,
            base_freq_hz=payload.base_freq_hz,
            target_snr_db=payload.target_snr_db,
            filter_type=f_name,
            cutoff_hz=payload.cutoff_hz,
            window_len=payload.window_len,
            seed=payload.seed,
        )["metrics"]
        comparison.append({"filter": f_name, **r})

    return {
        "waveforms": WAVEFORM_TYPES,
        "filters": FILTER_TYPES,
        "metrics": out["metrics"],
        "time_series": time_series,
        "spectrum": spectrum,
        "comparison": comparison,
    }


@router.get("/vv")
def list_vv_records():
    _ensure_db()
    return {"records": fetch_all("vv_records"), "evidence_levels": EVIDENCE_LEVELS}


@router.post("/vv")
def create_vv_record(payload: VVCreateRequest):
    _ensure_db()
    if payload.validation_status not in EVIDENCE_LEVELS:
        raise HTTPException(status_code=400, detail="Invalid validation_status")
    upsert_vv_record(payload.model_dump())
    return {"records": fetch_all("vv_records")}


@router.delete("/vv/{experiment_id}")
def remove_vv_record(experiment_id: str):
    _ensure_db()
    delete_vv_record(experiment_id)
    return {"records": fetch_all("vv_records")}


@router.post("/vv/sensitivity")
def run_vv_sensitivity(payload: SensitivityRequest):
    import numpy as np
    from validation.engine import cantilever_sensitivity_and_uncertainty, heat_sensitivity_analysis

    uq = cantilever_sensitivity_and_uncertainty(
        length_m=payload.length_m,
        youngs_modulus_gpa=payload.youngs_modulus_gpa,
        width_m=0.05,
        height_m=0.03,
        tip_load_n=payload.tip_load_n,
        modulus_uncertainty_pct=payload.modulus_uncertainty_pct,
        load_uncertainty_pct=payload.load_uncertainty_pct,
    )
    h_sens = heat_sensitivity_analysis(0.4, 68.9, 25.0, 160.0, 35.0, 120.0)
    hist_counts, hist_edges = np.histogram(uq["mc_samples_mm"], bins=18)
    mc_hist = [
        {"bin": f"{hist_edges[i]:.2f}", "count": int(hist_counts[i])}
        for i in range(len(hist_counts))
    ]
    return {
        "mc_mean_mm": uq["mc_mean_mm"],
        "mc_std_mm": uq["mc_std_mm"],
        "mc_ci95_low_mm": uq["mc_ci95_low_mm"],
        "mc_ci95_high_mm": uq["mc_ci95_high_mm"],
        "sweep": [
            {
                "length_m": round(float(l), 3),
                "analytical_mm": round(float(a), 4),
                "numerical_mm": round(float(n), 4),
            }
            for l, a, n in zip(uq["lengths_m"], uq["sweep_analytical_mm"], uq["sweep_numerical_mm"])
        ],
        "mc_histogram": mc_hist,
        "heat_sweep": [
            {"alpha_mm2_s": round(float(a), 1), "midpoint_c": round(float(t), 2)}
            for a, t in zip(h_sens["alphas_mm2_s"], h_sens["midpoint_temps_c"])
        ],
    }


@router.get("/literature")
def list_literature():
    _ensure_db()
    return {"references": fetch_all("literature_refs", order_by="pub_year DESC, id DESC")}


@router.post("/literature")
def create_literature(payload: LiteratureCreateRequest):
    _ensure_db()
    add_literature_ref(payload.model_dump())
    return {"references": fetch_all("literature_refs", order_by="pub_year DESC, id DESC")}


@router.delete("/literature/{ref_id}")
def remove_literature(ref_id: int):
    _ensure_db()
    delete_literature_ref(ref_id)
    return {"references": fetch_all("literature_refs", order_by="pub_year DESC, id DESC")}


@router.get("/reports/history")
def list_studio_reports():
    _ensure_db()
    return {"history": fetch_all("report_history")}


@router.post("/reports/pdf")
def create_studio_pdf(payload: StudioReportRequest):
    from reports.pdf_generator import generate_studio_pdf_report

    _ensure_db()
    info = generate_studio_pdf_report(
        title=payload.title,
        author=payload.author,
        conclusions=payload.conclusions,
    )
    return {
        **info,
        "download_url": f"/api/studio/reports/download/{info['filename']}",
        "history": fetch_all("report_history"),
    }


@router.get("/reports/csv")
def download_studio_csv():
    from reports.pdf_generator import export_studio_csv_bundle

    _ensure_db()
    info = export_studio_csv_bundle()
    return FileResponse(path=info["file_path"], media_type="text/csv", filename=info["filename"])


@router.get("/reports/download/{filename}")
def download_studio_file(filename: str):
    from core.config import REPORTS_DIR as STUDIO_REPORTS_DIR

    safe = Path(filename).name
    target = STUDIO_REPORTS_DIR / safe
    if not target.exists():
        raise HTTPException(status_code=404, detail="Report not found.")
    media = "application/pdf" if target.suffix == ".pdf" else "text/csv"
    return FileResponse(path=str(target), media_type=media, filename=safe)
