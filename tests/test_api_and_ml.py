import io
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base, get_db
from backend.main import app
from backend.ml.data_generator import (
    compute_aerodynamic_physics,
    generate_synthetic_sensor_dataset,
    validate_and_clean_sensor_df,
)
from backend.ml.model_registry import seed_initial_data_and_models


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    db_file = tmp_path_factory.mktemp("adgm_test_db") / "test_adgm.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()
    try:
        seed_initial_data_and_models(db)
    finally:
        db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def test_health_and_overview(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["platform"] in ("ADGM Research Studio", "ADGM INTELLIGENCE")

    ov = client.get("/api/overview")
    assert ov.status_code == 200
    body = ov.json()
    assert body["counts"]["sensor_observations"] >= 420
    assert body["counts"]["aero_observations"] >= 360
    assert body["active_models"]["sensor"] is not None
    assert body["active_models"]["aerodynamic"] is not None
    assert 0.5 <= body["active_models"]["sensor"]["accuracy"] <= 1.0
    assert body["active_models"]["aerodynamic"]["r2"] > 0.7


def test_sensor_validation_cleaning_and_manual_inference(client):
    df = generate_synthetic_sensor_dataset(count=30, seed=7)
    df.loc[0, "snr_db"] = None
    df.loc[1, "packet_integrity"] = 1.8
    cleaned, summary = validate_and_clean_sensor_df(df)
    assert summary["missing_values_imputed"] == 1
    assert summary["out_of_range_flagged"] == 1
    assert bool(cleaned.loc[1, "is_valid"]) is False

    res = client.post(
        "/api/sensors/analyze",
        json={
            "channel_id": "CH-TEST",
            "signal_amplitude": 5.0,
            "noise_floor_db": -85.0,
            "snr_db": 35.0,
            "frequency_drift_hz": 1.2,
            "sampling_jitter_ms": 0.5,
            "harmonic_distortion": 1.1,
            "packet_integrity": 0.99,
            "temperature_c": 26.0,
            "condition_label": "Normal",
            "approve_for_training": False,
        },
    )
    assert res.status_code == 200
    data = res.json()
    obs_id = data["observation"]["id"]
    assert data["observation"]["is_approved_for_training"] is False
    assert data["prediction"]["predicted_label"] in ("Normal", "Signal Interference", "Sensor Anomaly")

    # Approve observation for controlled model improvement
    app_res = client.post(
        "/api/sensors/approve",
        json={"domain": "sensor", "observation_ids": [obs_id], "approve": True},
    )
    assert app_res.status_code == 200
    assert app_res.json()["updated_count"] == 1


def test_sensor_csv_upload_and_ml_training_pytorch(client):
    df = generate_synthetic_sensor_dataset(count=60, seed=19)
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    up = client.post(
        "/api/sensors/upload-csv",
        files={"file": ("test_sensors.csv", io.BytesIO(csv_bytes), "text/csv")},
        data={"dataset_name": "Pytest-Sensor-CSV", "approve_for_training": "true"},
    )
    assert up.status_code == 200
    ds_id = up.json()["dataset_id"]
    assert up.json()["inserted_rows"] == 60

    train = client.post(
        "/api/ml/train",
        json={
            "domain": "sensor",
            "dataset_id": ds_id,
            "model_family": "PyTorchMLP",
            "selected_features": [
                "signal_amplitude",
                "noise_floor_db",
                "snr_db",
                "frequency_drift_hz",
                "sampling_jitter_ms",
                "harmonic_distortion",
                "packet_integrity",
                "stability_index",
            ],
            "test_split": 0.25,
            "random_seed": 42,
            "epochs": 30,
            "activate_model": False,
        },
    )
    assert train.status_code == 200
    payload = train.json()
    model = payload["model"]
    assert model["model_family"] == "PyTorchMLP"
    assert model["confusion_matrix"] is not None
    assert model["train_size"] + model["test_size"] == 60
    assert payload["comparison_with_previous"] is not None


def test_aerodynamic_physics_and_regression_training(client):
    phys = compute_aerodynamic_physics(
        test_body_type="Calibration Sphere",
        air_density_kg_m3=1.225,
        air_velocity_m_s=50.0,
        temperature_k=288.15,
        pressure_pa=101325.0,
        reference_area_m2=0.0177,
        characteristic_length_m=0.15,
        angle_of_attack_deg=0.0,
    )
    assert phys["reynolds_number"] > 4e5
    assert phys["flow_regime"] in ("Transitional", "Turbulent")
    assert phys["reference_drag_force_n"] > 0

    analyze = client.post(
        "/api/aero/analyze",
        json={
            "experiment_id": "WT-PYTEST-01",
            "test_body_type": "NACA-0012 Airfoil",
            "air_density_kg_m3": 1.225,
            "air_velocity_m_s": 55.0,
            "temperature_k": 288.15,
            "pressure_pa": 101325.0,
            "reference_area_m2": 0.08,
            "characteristic_length_m": 0.25,
            "angle_of_attack_deg": 4.0,
            "save_observation": False,
        },
    )
    assert analyze.status_code == 200
    body = analyze.json()
    assert len(body["velocity_sweep"]) == 15
    assert body["ml_estimate"]["predicted_cd"] > 0

    opts = client.get("/api/ml/options").json()
    aero_ds = [d for d in opts["datasets"] if d["domain"] == "aerodynamic"][0]
    train = client.post(
        "/api/ml/train",
        json={
            "domain": "aerodynamic",
            "dataset_id": aero_ds["id"],
            "model_family": "PyTorchMLPRegressor",
            "selected_features": opts["aerodynamic"]["features"],
            "target_column": "drag_coefficient",
            "test_split": 0.2,
            "random_seed": 42,
            "epochs": 60,
            "activate_model": False,
        },
    )
    assert train.status_code == 200
    m = train.json()["model"]
    assert m["model_family"] == "PyTorchMLPRegressor"
    assert m["mae"] >= 0.0


def test_performance_analytics_and_pdf_report(client):
    perf = client.get("/api/analytics/performance")
    assert perf.status_code == 200
    assert len(perf.json()["sensor_history"]) >= 1
    assert len(perf.json()["aero_history"]) >= 1

    rep = client.post(
        "/api/reports/generate",
        json={
            "title": "Pytest Verification Report",
            "author": "ADGM Automated QA",
        },
    )
    assert rep.status_code == 200
    dl_url = rep.json()["download_url"]
    pdf_res = client.get(dl_url)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content[:4] == b"%PDF"
