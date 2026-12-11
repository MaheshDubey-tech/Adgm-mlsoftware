from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class SensorObservationCreate(BaseModel):
    dataset_id: Optional[int] = None
    timestamp_ms: float = Field(default=1000.0, ge=0.0)
    channel_id: str = Field(default="CH-01", max_length=32)
    signal_amplitude: float = Field(..., ge=-50.0, le=50.0)
    noise_floor_db: float = Field(..., ge=-140.0, le=20.0)
    snr_db: float = Field(..., ge=-30.0, le=90.0)
    frequency_drift_hz: float = Field(..., ge=-500.0, le=500.0)
    sampling_jitter_ms: float = Field(..., ge=0.0, le=200.0)
    harmonic_distortion: float = Field(..., ge=0.0, le=100.0)
    packet_integrity: float = Field(..., ge=0.0, le=1.0)
    temperature_c: float = Field(default=25.0, ge=-60.0, le=150.0)
    condition_label: Optional[str] = None
    source_origin: str = "manual"
    approve_for_training: bool = False


class SensorGenerateRequest(BaseModel):
    dataset_name: Optional[str] = None
    count: int = Field(default=300, ge=30, le=5000)
    seed: int = Field(default=42, ge=0, le=999999)
    interference_ratio: float = Field(default=0.25, ge=0.05, le=0.6)
    anomaly_ratio: float = Field(default=0.20, ge=0.05, le=0.6)
    append_to_dataset_id: Optional[int] = None


class AeroConditionInput(BaseModel):
    experiment_id: str = Field(default="WT-EXP-001", max_length=64)
    test_body_type: str = Field(default="NACA-0012 Airfoil")
    air_density_kg_m3: float = Field(default=1.225, gt=0.05, le=5.0)
    air_velocity_m_s: float = Field(default=45.0, gt=0.1, le=250.0)
    temperature_k: float = Field(default=288.15, gt=150.0, le=600.0)
    pressure_pa: float = Field(default=101325.0, gt=1000.0, le=500000.0)
    reference_area_m2: float = Field(default=0.08, gt=0.0005, le=10.0)
    characteristic_length_m: float = Field(default=0.25, gt=0.01, le=5.0)
    angle_of_attack_deg: float = Field(default=4.0, ge=-20.0, le=25.0)
    measured_cd: Optional[float] = Field(default=None, gt=0.0, le=5.0)
    dataset_id: Optional[int] = None
    save_observation: bool = False
    approve_for_training: bool = False
    model_version_id: Optional[int] = None


class AeroGenerateRequest(BaseModel):
    dataset_name: Optional[str] = None
    count: int = Field(default=320, ge=30, le=5000)
    seed: int = Field(default=42, ge=0, le=999999)
    source_type: str = Field(default="synthetic")
    append_to_dataset_id: Optional[int] = None


class TrainModelRequest(BaseModel):
    domain: str = Field(..., pattern="^(sensor|aerodynamic)$")
    dataset_id: int
    model_family: str
    selected_features: List[str]
    target_column: Optional[str] = None
    test_split: float = Field(default=0.2, ge=0.1, le=0.4)
    random_seed: int = Field(default=42, ge=0, le=999999)
    epochs: int = Field(default=60, ge=10, le=300)
    activate_model: bool = True
    notes: str = ""


class ApproveObservationsRequest(BaseModel):
    domain: str = Field(..., pattern="^(sensor|aerodynamic)$")
    observation_ids: List[int]
    approve: bool = True


class ReportRequest(BaseModel):
    title: str = "ADGM Research & Engineering Evaluation Report"
    author: str = "ADGM Research Team"
    include_sensor_model_id: Optional[int] = None
    include_aero_model_id: Optional[int] = None
    notes: str = ""
