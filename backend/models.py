from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from .database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Dataset(Base):
    """Registered dataset metadata for Sensor Intelligence or Aerodynamic Research."""
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), unique=True, nullable=False, index=True)
    domain = Column(String(32), nullable=False, index=True)  # "sensor" | "aerodynamic"
    source_type = Column(String(32), nullable=False)  # "synthetic" | "experimental" | "mixed"
    description = Column(Text, default="")
    file_path = Column(String(512), nullable=True)
    row_count = Column(Integer, default=0)
    approved_count = Column(Integer, default=0)
    validation_summary = Column(Text, default="{}")  # JSON string
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    sensor_observations = relationship("SensorObservation", back_populates="dataset", cascade="all, delete-orphan")
    aero_observations = relationship("AerodynamicObservation", back_populates="dataset", cascade="all, delete-orphan")
    model_versions = relationship("ModelVersion", back_populates="dataset")


class SensorObservation(Base):
    """Sensor telemetry observation with signal quality features and condition label."""
    __tablename__ = "sensor_observations"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False, index=True)
    timestamp_ms = Column(Float, nullable=False)
    channel_id = Column(String(32), default="CH-01")
    signal_amplitude = Column(Float, nullable=False)
    noise_floor_db = Column(Float, nullable=False)
    snr_db = Column(Float, nullable=False)
    frequency_drift_hz = Column(Float, nullable=False)
    sampling_jitter_ms = Column(Float, nullable=False)
    harmonic_distortion = Column(Float, nullable=False)
    packet_integrity = Column(Float, nullable=False)
    temperature_c = Column(Float, nullable=False)
    # Extracted / derived ML features
    signal_to_noise_ratio_linear = Column(Float, nullable=False)
    stability_index = Column(Float, nullable=False)
    # Classification target: "Normal", "Signal Interference", "Sensor Anomaly"
    condition_label = Column(String(40), nullable=True, index=True)
    predicted_label = Column(String(40), nullable=True)
    prediction_confidence = Column(Float, nullable=True)
    source_origin = Column(String(32), default="synthetic")  # "synthetic" | "manual" | "csv_experimental"
    is_approved_for_training = Column(Boolean, default=True, index=True)
    is_valid = Column(Boolean, default=True)
    validation_notes = Column(String(255), default="OK")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    dataset = relationship("Dataset", back_populates="sensor_observations")


class AerodynamicObservation(Base):
    """Non-weaponized wind-tunnel aerodynamic test observation."""
    __tablename__ = "aerodynamic_observations"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False, index=True)
    experiment_id = Column(String(64), nullable=False, index=True)
    test_body_type = Column(String(64), nullable=False)  # e.g., NACA-0012 Airfoil, Calibration Sphere
    air_density_kg_m3 = Column(Float, nullable=False)
    air_velocity_m_s = Column(Float, nullable=False)
    temperature_k = Column(Float, nullable=False)
    pressure_pa = Column(Float, nullable=False)
    reference_area_m2 = Column(Float, nullable=False)
    characteristic_length_m = Column(Float, nullable=False)
    angle_of_attack_deg = Column(Float, default=0.0)
    # Computed aerodynamic physics features
    reynolds_number = Column(Float, nullable=False)
    mach_number = Column(Float, nullable=False)
    dynamic_pressure_pa = Column(Float, nullable=False)
    flow_regime = Column(String(32), nullable=False)  # Laminar | Transitional | Turbulent
    # Targets / measurements
    drag_coefficient = Column(Float, nullable=False)
    drag_force_n = Column(Float, nullable=False)
    predicted_cd = Column(Float, nullable=True)
    predicted_drag_force_n = Column(Float, nullable=True)
    source_origin = Column(String(32), default="synthetic")  # "synthetic" | "experimental" | "manual"
    is_approved_for_training = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    dataset = relationship("Dataset", back_populates="aero_observations")


class ModelVersion(Base):
    """Trained ML model version artifact and held-out evaluation metrics."""
    __tablename__ = "model_versions"

    id = Column(Integer, primary_key=True, index=True)
    version_tag = Column(String(32), nullable=False, index=True)  # e.g., v1.0.0
    domain = Column(String(32), nullable=False, index=True)  # "sensor" | "aerodynamic"
    model_family = Column(String(64), nullable=False)  # RandomForest, GradientBoosting, PyTorchMLP, Ridge
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)
    dataset_name = Column(String(120), nullable=False)
    target_column = Column(String(64), nullable=False)
    selected_features_json = Column(Text, nullable=False)
    artifact_path = Column(String(512), nullable=False)
    scaler_path = Column(String(512), nullable=True)
    train_size = Column(Integer, nullable=False)
    test_size = Column(Integer, nullable=False)
    total_dataset_size = Column(Integer, nullable=False)
    training_time_ms = Column(Float, nullable=False)
    random_seed = Column(Integer, default=42)
    is_active = Column(Boolean, default=False, index=True)
    # Classification metrics (null for regression)
    accuracy = Column(Float, nullable=True)
    precision_weighted = Column(Float, nullable=True)
    recall_weighted = Column(Float, nullable=True)
    f1_weighted = Column(Float, nullable=True)
    confusion_matrix_json = Column(Text, nullable=True)
    class_labels_json = Column(Text, nullable=True)
    # Regression metrics (null for classification)
    mae = Column(Float, nullable=True)
    rmse = Column(Float, nullable=True)
    r2 = Column(Float, nullable=True)
    # Extended evaluation payload (residuals, feature importance, data distribution)
    evaluation_details_json = Column(Text, default="{}")
    notes = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    dataset = relationship("Dataset", back_populates="model_versions")


class ActivityLog(Base):
    """System event and experiment log for Command Overview and audit trail."""
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(40), nullable=False, index=True)  # DATA | TRAINING | INFERENCE | REPORT | SYSTEM
    severity = Column(String(20), default="INFO")  # INFO | SUCCESS | WARNING | ERROR
    title = Column(String(160), nullable=False)
    details = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utc_now)
