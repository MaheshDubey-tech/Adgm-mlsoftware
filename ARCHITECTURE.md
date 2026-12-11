# ADGM INTELLIGENCE — Software Architecture

## 1. Architectural Overview

ADGM INTELLIGENCE follows a four-tier local-first architecture designed for deterministic, offline-capable execution on macOS:

```
┌────────────────────────────────────────────────────────────────────────┐
│ React + TypeScript + Tailwind CSS + Recharts Dashboard (Port 5173)    │
│  • Command Overview  • Sensor Analytics  • Aerodynamic Research Lab   │
│  • ML Lab            • Performance Analytics  • Research Report PDF   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ HTTP/JSON & Multipart CSV
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ FastAPI + Pydantic REST API Layer (Port 8000)                          │
│  /api/overview  /api/sensors/*  /api/aero/*  /api/ml/*  /api/reports/* │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Python ML & Aerodynamic Physics Engine                                 │
│  ├── Data Generator & Validator (NumPy, Pandas)                        │
│  ├── Sensor Intelligence (Scikit-learn RF/GB/LR + PyTorch MLP)         │
│  ├── Aerodynamic Research (Sutherland μ(T), Re, Mach, RF/GB/Ridge/PT)  │
│  ├── Held-Out Evaluator (Stratified/Seeded Split, CM, MAE/RMSE/R²)     │
│  └── ReportLab PDF Compiler (10-Section Competition Research Report)   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Persistence Layer                                                      │
│  ├── SQLite + SQLAlchemy ORM (data/adgm_platform.db)                   │
│  ├── Versioned Model Artifacts (data/models/*.joblib, *.pt)            │
│  ├── Versioned Datasets & CSVs (data/datasets/*.csv)                   │
│  └── Generated PDF Reports (data/reports/*.pdf)                        │
└────────────────────────────────────────────────────────────────────────┘
```

## 2. Research & Safety Boundary

ADGM is strictly scoped as an independent aerospace sensing and subsonic wind-tunnel analytics demonstrator:
- **Included**: Signal-quality diagnostics, interference/anomaly classification, non-weaponized wind-tunnel calibration bodies (`NACA-0012 Airfoil`, `Calibration Sphere`, `Pitot-Static Probe`, `Blunt Cylinder Probe`, `Research Lifting Body`), Reynolds number & Sutherland viscosity calculations, drag coefficient estimation, and controlled model versioning.
- **Excluded**: No weapon targeting, projectile interception, firing solutions, airburst timing, or detonation calculations.

## 3. Data Provenance & Controlled Model Improvement

1. Every observation in `sensor_observations` and `aerodynamic_observations` tracks `source_origin` (`synthetic`, `manual`, `csv_experimental`, `experimental`) and `is_approved_for_training`.
2. New observations can be inspected, validated, and approved into the training pool before triggering a new training run.
3. Each training run fits `StandardScaler` exclusively on the training partition, evaluates strictly on the held-out test split, records real metrics in `model_versions`, and computes version-over-version deltas (`accuracy_delta`, `f1_delta`, `mae_delta`, `rmse_delta`, `r2_delta`).
