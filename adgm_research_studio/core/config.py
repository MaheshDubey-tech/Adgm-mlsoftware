import os
from pathlib import Path

STUDIO_ROOT = Path(__file__).resolve().parent.parent
_WRITABLE_ROOT = Path("/tmp/adgm_studio_data") if os.environ.get("VERCEL") else STUDIO_ROOT
DB_PATH = _WRITABLE_ROOT / "database" / "adgm_research_studio.db"
DATASETS_DIR = _WRITABLE_ROOT / "datasets"
ASSETS_DIR = _WRITABLE_ROOT / "assets"
REPORTS_DIR = _WRITABLE_ROOT / "reports" / "generated"
MODELS_DIR = _WRITABLE_ROOT / "assets" / "models"

for _d in (DB_PATH.parent, DATASETS_DIR, ASSETS_DIR, REPORTS_DIR, MODELS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

APP_TITLE = "ADGM Research Studio"
APP_SUBTITLE = "Computational Research, Machine Learning Benchmarking & Engineering Validation Platform"

EVIDENCE_LEVELS = [
    "Proposed",
    "Simulated",
    "Measured",
    "Independently validated",
]

EVIDENCE_DESCRIPTIONS = {
    "Proposed": "Theoretical objective or planned experiment (unverified specification).",
    "Simulated": "Generated through a computational or mathematical model.",
    "Measured": "Obtained from an actual local execution, benchmark, or measurement.",
    "Independently validated": "Explicitly compared against independent reference data or analytical/experimental benchmarks.",
}

EVIDENCE_COLORS = {
    "Proposed": "#6B6459",
    "Simulated": "#3F3B34",
    "Measured": "#1F1D1A",
    "Independently validated": "#111111",
}

SCOPE_NOTICE = (
    "Research Integrity & Non-Weaponized Scope: ADGM Research Studio is strictly an independent computational "
    "science, benign ML benchmarking, and engineering validation laboratory. It does NOT implement weapon "
    "targeting, trajectory/interception optimization, radar target tracking, detonation logic, or damage-effect modeling."
)
