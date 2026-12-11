# ADGM Research Studio

**Computational Research, Machine Learning Benchmarking & Engineering Validation Platform**

ADGM Research Studio is a modular Python 3.12 + Streamlit scientific research software suite built to support engineering verification, independent machine learning benchmarking, host-CPU inference profiling, non-weaponized physics simulations, signal quality analysis, literature synthesis, and PDF/CSV reporting.

> **Research Integrity & Scope Notice:** ADGM Research Studio is strictly non-weaponized. It does **not** implement weapon targeting, projectile trajectory/interception optimization, radar target tracking, autonomous activation, or detonation/damage modeling. Host-computer CPU latency measurements are explicitly distinguished from embedded MCU hardware targets.

---

## Architecture & Directory Layout

```
adgm_research_studio/
├── app.py                     # Streamlit entry point & dark scientific UI
├── run_studio.sh              # One-command macOS launcher (port 8501)
├── requirements.txt           # Python 3.12 dependencies
├── core/
│   ├── config.py              # Paths, evidence levels, scope notice
│   └── styles.py              # Dark navy/charcoal theme & metric cards
├── database/
│   └── db.py                  # SQLite persistence (datasets, experiments, ML, sims, V&V, literature, reports)
├── ml_benchmarks/
│   ├── datasets.py            # Benign UCI public datasets + marked synthetic demo dataset + CSV inspection
│   ├── trainer.py             # Logistic Regression, Random Forest, SVM, PyTorch MLP training & evaluation
│   └── profiler.py            # Local host-CPU latency (median, P95, CV%), throughput, psutil RSS memory, model size
├── simulations/
│   ├── cantilever_beam.py     # Study 1: Euler-Bernoulli analytical vs finite-difference solver
│   └── heat_conduction.py     # Study 2: 1D transient heat PDE (Crank-Nicolson / FTCS) vs Fourier analytical
├── signal_quality/
│   └── processor.py           # Benign waveform generation, Gaussian noise, FFT spectrum, filter reconstruction
├── validation/
│   └── engine.py              # Sensitivity sweeps & Monte Carlo uncertainty propagation
├── reports/
│   └── pdf_generator.py       # ReportLab PDF compiler (with Matplotlib plots) + unified CSV exporter
├── pages/                     # Streamlit modular views (Sections A–H + Conceptual System Visualization)
├── datasets/                  # Local synthetic calibration CSVs
├── assets/models/             # Saved Scikit-learn (.joblib) & PyTorch (.pt) artifacts
└── tests/
    └── test_studio.py         # Pytest verification suite
```

---

## Installation & Setup (Python 3.11+ / 3.12)

Dependencies are installed locally into `adgm_research_studio/.pydeps` using Python 3.12:

```bash
/opt/homebrew/bin/python3.12 -m pip install --target adgm_research_studio/.pydeps -r adgm_research_studio/requirements.txt
```

---

## Running ADGM Research Studio

```bash
chmod +x adgm_research_studio/run_studio.sh
./adgm_research_studio/run_studio.sh
```

Or directly:
```bash
cd adgm_research_studio
PYTHONPATH=".:.pydeps" /opt/homebrew/bin/python3.12 -m streamlit run app.py --global.developmentMode false --server.port 8501
```

Open: `http://localhost:8501` (or `http://127.0.0.1:8501`).

---

## Running Automated Verification Tests

```bash
cd adgm_research_studio
PYTHONPATH=".:.pydeps" /opt/homebrew/bin/python3.12 -m pytest tests/test_studio.py -v
```

---

## Feature Verification Status

| Module | Status | Evidence Basis |
|---|---|---|
| A. Research Overview | **Functional** | SQLite experiment registry & 4-tier evidence classification |
| B. Independent ML Benchmark Lab | **Functional** | Live Sklearn (LogReg, RF, SVM) & PyTorch MLP on UCI/CSV/marked synthetic datasets |
| C. Embedded Performance Lab | **Functional (Host CPU Proxy)** | Real `psutil` memory, `time.perf_counter` median/P95 latency on local CPU (not MCU hardware) |
| D. Engineering Simulation Lab | **Functional** | Cantilever beam & 1D transient heat conduction with analytical comparison & discretization error |
| E. Signal Quality Research | **Functional** | Benign waveform noise injection, Butterworth/Savitzky-Golay/MA filters & FFT spectra |
| F. Verification & Validation Centre | **Functional** | SQLite V&V log, sensitivity sweeps, Monte Carlo UQ & external reference comparison |
| G. Research Literature Centre | **Functional** | CRUD reference manager with verified foundational citations & research-gap table |
| H. Research Reports | **Functional** | ReportLab PDF + Matplotlib charts + unified CSV export |
| Conceptual System Visualization | **Functional** | Interactive Plotly 3D layered architecture & 2D pipeline |
| Bare-Metal STM32H7 Hardware Execution | **Planned (Not Implemented)** | Explicitly excluded from host measurements; requires physical MCU testbench |
