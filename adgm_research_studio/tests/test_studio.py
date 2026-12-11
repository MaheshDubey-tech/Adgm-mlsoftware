import sys
from pathlib import Path

STUDIO_ROOT = Path(__file__).resolve().parent.parent
PYDEPS_DIR = STUDIO_ROOT / ".pydeps"
for p in (str(STUDIO_ROOT), str(PYDEPS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np
import pytest

from database.db import fetch_all, init_db, register_dataset, save_embedded_benchmark, save_ml_benchmark, save_simulation_run, upsert_vv_record
from ml_benchmarks.datasets import inspect_dataframe, load_benign_dataset
from ml_benchmarks.profiler import profile_model_latency
from ml_benchmarks.trainer import train_and_evaluate_classifier
from reports.pdf_generator import export_studio_csv_bundle, generate_studio_pdf_report
from signal_quality.processor import run_signal_quality_experiment
from simulations.cantilever_beam import simulate_cantilever_beam
from simulations.heat_conduction import simulate_heat_conduction_1d
from validation.engine import cantilever_sensitivity_and_uncertainty


def test_cantilever_beam_accuracy():
    res = simulate_cantilever_beam(
        length_m=1.0,
        youngs_modulus_gpa=200.0,
        width_m=0.04,
        height_m=0.02,
        tip_load_n=100.0,
        distributed_load_n_m=0.0,
        num_nodes=81,
    )
    # Analytical: P L^3 / (3 E I)
    I = 0.04 * (0.02 ** 3) / 12.0
    expected_mm = (100.0 * (1.0 ** 3) / (3.0 * 200e9 * I)) * 1000.0
    assert abs(res["tip_deflection_analytical_mm"] - expected_mm) < 1e-4
    assert res["max_abs_error_mm"] < 0.02


def test_heat_conduction_crank_nicolson_and_stability():
    res = simulate_heat_conduction_1d(
        length_m=0.4,
        alpha_mm2_s=68.9,
        t_init_c=20.0,
        t_left_c=100.0,
        t_right_c=20.0,
        total_time_s=80.0,
        nx=41,
        nt=100,
        scheme="Crank-Nicolson (Implicit)",
    )
    assert res["stability_ok"] is True
    assert res["rmse_c"] < 1.0
    assert res["T_final_numerical_c"][0] == pytest.approx(100.0)
    assert res["T_final_numerical_c"][-1] == pytest.approx(20.0)

    # Verify Explicit FTCS detects instability when Fo > 0.5
    unstable = simulate_heat_conduction_1d(
        length_m=0.2,
        alpha_mm2_s=111.0,
        total_time_s=100.0,
        nx=51,
        nt=10,
        scheme="Explicit FTCS",
    )
    assert unstable["fourier_number"] > 0.5
    assert unstable["stability_ok"] is False


def test_signal_quality_filtering_improves_snr():
    out = run_signal_quality_experiment(
        waveform_type="Multi-Tone Sinusoid",
        sample_rate_hz=1000.0,
        base_freq_hz=12.0,
        target_snr_db=8.0,
        filter_type="Butterworth Low-Pass",
        cutoff_hz=45.0,
    )
    m = out["metrics"]
    assert m["snr_output_db"] > m["snr_input_db"]
    assert m["rmse_reconstructed"] < m["rmse_noisy"]
    assert m["correlation_reconstructed"] > m["correlation_noisy"]


def test_ml_benchmark_profiler_vv_and_exports(tmp_path):
    init_db()
    df, target_col, meta = load_benign_dataset("Wine Recognition (UCI Public)")
    info = inspect_dataframe(df, target_col)
    assert info["row_count"] == 178
    assert info["total_missing"] == 0

    register_dataset(
        name=meta["name"],
        provenance=meta["provenance"],
        is_synthetic=meta["is_synthetic"],
        row_count=len(df),
        feature_count=len(info["numeric_features"]),
        target_column=target_col,
        file_path="sklearn.datasets",
        description=meta["description"],
    )

    res = train_and_evaluate_classifier(
        df=df,
        feature_cols=info["numeric_features"],
        target_col=target_col,
        model_name="Logistic Regression",
        test_size=0.25,
        random_state=42,
    )
    assert res["accuracy"] >= 0.85

    save_ml_benchmark(
        {
            "experiment_code": "MLB-QA-TEST",
            "dataset_name": meta["name"],
            "dataset_provenance": meta["provenance"],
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
            "evidence_level": "Measured",
        }
    )

    prof = profile_model_latency(res["model_file_path"], iterations=50)
    assert prof["iterations_completed"] == 50
    assert prof["median_latency_ms"] > 0
    assert "Host Computer" in prof["execution_environment"]
    save_embedded_benchmark(
        {
            "model_name": res["model_name"],
            "dataset_name": meta["name"],
            "execution_environment": prof["execution_environment"],
            "iterations": prof["iterations_completed"],
            "mean_latency_ms": prof["mean_latency_ms"],
            "median_latency_ms": prof["median_latency_ms"],
            "p95_latency_ms": prof["p95_latency_ms"],
            "throughput_sps": prof["throughput_sps"],
            "cv_percent": prof["cv_percent"],
            "process_memory_mb": prof["process_memory_mb"],
            "model_size_kb": prof["model_size_kb"],
            "hardware_info": prof["hardware_info"],
            "evidence_level": "Measured",
        }
    )

    # Sensitivity & UQ
    uq = cantilever_sensitivity_and_uncertainty(1.2, 68.9, 0.05, 0.03, 250.0, n_mc=100)
    assert uq["mc_ci95_low_mm"] < uq["mc_mean_mm"] < uq["mc_ci95_high_mm"]

    # Simulation 1 + Simulation 2 + V&V save
    sim_res = simulate_cantilever_beam(1.2, 68.9, 0.05, 0.03, 250.0, 40.0, 61)
    save_simulation_run(
        {
            "study_name": "Cantilever Beam Deflection",
            "experiment_code": "SIM-QA-BEAM",
            "parameters": {"L_m": 1.2},
            "max_abs_error": sim_res["max_abs_error_mm"],
            "rmse": sim_res["rmse_mm"],
            "summary": {"tip_mm": sim_res["tip_deflection_analytical_mm"]},
            "evidence_level": "Simulated",
        }
    )
    heat_res = simulate_heat_conduction_1d(0.4, 68.9, 25.0, 160.0, 35.0, 120.0, 51, 120, "Crank-Nicolson (Implicit)")
    save_simulation_run(
        {
            "study_name": "1D Transient Heat Conduction",
            "experiment_code": "SIM-QA-HEAT",
            "parameters": {"L_m": 0.4, "alpha_mm2_s": 68.9, "Fo": heat_res["fourier_number"]},
            "max_abs_error": heat_res["max_abs_error_c"],
            "rmse": heat_res["rmse_c"],
            "summary": {"final_midpoint_c": heat_res["final_midpoint_temp_c"]},
            "evidence_level": "Simulated",
        }
    )
    upsert_vv_record(
        {
            "experiment_id": "VV-QA-BEAM",
            "research_objective": "QA analytical vs numerical cantilever verification",
            "mathematical_model": "EI*y''=M(x)",
            "input_parameters": "L=1.2m, E=68.9GPa, P=250N",
            "reference_source": "Euler-Bernoulli theory",
            "expected_result": f"{sim_res['tip_deflection_analytical_mm']:.4f} mm",
            "actual_result": f"{sim_res['tip_deflection_numerical_mm']:.4f} mm",
            "absolute_error": sim_res["max_abs_error_mm"],
            "relative_error_pct": sim_res["rel_tip_error_pct"],
            "uncertainty": "Discretization O(dx^2)",
            "validation_status": "Simulated",
            "limitations": "Small deflection theory",
        }
    )

    # Test PDF and CSV exports
    pdf_info = generate_studio_pdf_report(title="QA Studio Report", author="ADGM QA")
    pdf_bytes = Path(pdf_info["file_path"]).read_bytes()
    assert pdf_bytes[:4] == b"%PDF"

    csv_info = export_studio_csv_bundle()
    assert Path(csv_info["file_path"]).exists()
    assert csv_info["row_count"] >= 4


def test_all_streamlit_pages_render():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(STUDIO_ROOT / "app.py"), default_timeout=30)
    at.run()
    assert not at.exception

    sections = [
        "A. Research Overview",
        "B. Independent ML Benchmark Lab",
        "C. Embedded Performance Lab",
        "D. Engineering Simulation Lab",
        "E. Signal Quality Research",
        "F. Verification & Validation Centre",
        "G. Research Literature Centre",
        "H. Research Reports (PDF / CSV)",
        "Conceptual System Visualization",
    ]
    for sec in sections:
        btn = [b for b in at.sidebar.button if b.key == f"nav_{sec}"][0]
        btn.click().run()
        assert not at.exception, f"Runtime exception on page '{sec}': {at.exception}"

    # Verify interactive ML training button & Confusion Matrix rendering
    [b for b in at.sidebar.button if b.key == "nav_B. Independent ML Benchmark Lab"][0].click().run()
    train_btn = [b for b in at.button if "Train Selected Model" in b.label][0]
    train_btn.click().run()
    assert not at.exception

    # Verify PDF generation button
    [b for b in at.sidebar.button if b.key == "nav_H. Research Reports (PDF / CSV)"][0].click().run()
    at.form_submit_button[0].click().run()
    assert not at.exception

