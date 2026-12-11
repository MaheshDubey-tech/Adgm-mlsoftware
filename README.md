# ADGM INTELLIGENCE

**Advanced Machine Learning, Sensor Intelligence & Aerodynamic Research Platform**

ADGM INTELLIGENCE is a local, offline-capable aerospace research platform combining a Python machine learning & physics engine (FastAPI, NumPy, Pandas, Scikit-learn, PyTorch, Joblib, ReportLab, SQLite/SQLAlchemy) with a dark-mode React + TypeScript + Recharts engineering dashboard.

> **Research Compliance Notice:** ADGM is an independent research demonstrator focused on sensor diagnostics and non-weaponized wind-tunnel aerodynamic analysis. It does **not** perform weapon targeting, projectile interception, firing solutions, airburst timing, or detonation calculations.

---

## Key Capabilities

1. **Command Overview**: Real-time summary of active ML models, dataset provenance counts, held-out evaluation metrics, sensor health telemetry, recent experiments, and persisted system activity logs.
2. **Sensor Data Analytics**: Manual telemetry validation & live inference, CSV ingestion with automated missing-value imputation and range-bound flagging, reproducible synthetic telemetry generation, time-series charts, and controlled training-pool approval.
3. **Aerodynamic Research Lab**: Interactive wind-tunnel analyzer for non-weaponized test bodies (`NACA-0012 Airfoil`, `Calibration Sphere`, `Pitot-Static Probe`, `Blunt Cylinder Probe`, `Research Lifting Body`) computing Reynolds number, Mach number, Sutherland dynamic viscosity, dynamic pressure, flow regime, force-vector visualization, velocity sweeps, and experimental-vs-ML error analysis.
4. **Machine Learning Lab**: Select datasets, features, architectures (`RandomForest`, `GradientBoosting`, `LogisticRegression`/`Ridge`, and `PyTorchMLP`), train real models on held-out splits, inspect confusion matrices and feature importances, activate versions, and compare deltas for controlled model improvement.
5. **Performance Analytics**: Historical accuracy/precision/recall/F1 trends, regression MAE/RMSE/R² benchmarks, confusion matrix inspector, and synthetic-vs-experimental data distributions.
6. **Research Report**: One-click ReportLab PDF export containing project overview, architecture, dataset provenance, methodology, evaluation tables, aerodynamic summaries, limitations, and future work.

---

## Project Structure

- `backend/` — FastAPI app, SQLAlchemy models, ML engines (`sensor_engine.py`, `aero_engine.py`, `data_generator.py`, `evaluator.py`, `model_registry.py`), and PDF generator (`report_generator.py`).
- `frontend/` — React + TypeScript + Tailwind CSS + Recharts dashboard.
- `data/` — Local SQLite database (`adgm_platform.db`), sample CSV datasets (`sample_sensor_telemetry.csv`, `sample_wind_tunnel_aero.csv`), saved model artifacts (`.joblib` / `.pt`), and generated PDF reports.
- `tests/` — Pytest API and ML verification suite.

---

## Installation Instructions (macOS)

### Prerequisites
- Python 3.9+
- Node.js 18+ and npm

### 1. Backend Setup
```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run build
cd ..
```

---

## Startup Commands

### Option A: Development Mode (Recommended for Live Demo)
Run the unified launcher:
```bash
chmod +x start.sh
./start.sh
```
Or run in two terminals:
```bash
# Terminal 1 (Backend API on port 8000)
.venv/bin/uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2 (Frontend Dashboard on port 5173)
cd frontend && npm run dev -- --host 127.0.0.1 --port 5173
```
Open: `http://127.0.0.1:5173`

### Option B: Single-Process Offline Mode
If `frontend/dist` is built (`cd frontend && npm run build`), FastAPI serves both the API and the compiled dashboard at `http://127.0.0.1:8000`:
```bash
.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

---

## Running Automated Tests
```bash
.venv/bin/pytest -v
```

---

## Sample Datasets
On initial startup, ADGM seeds reproducible datasets (seed `42`) and writes sample CSVs ready for re-ingestion testing:
- `data/sample_sensor_telemetry.csv`
- `data/sample_wind_tunnel_aero.csv`
