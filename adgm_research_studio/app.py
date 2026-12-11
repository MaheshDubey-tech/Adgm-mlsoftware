import os
import sys
from pathlib import Path

# Ensure studio root, local Python 3.12 deps, and writable runtime home are configured
STUDIO_ROOT = Path(__file__).resolve().parent
PYDEPS_DIR = STUDIO_ROOT / ".pydeps"
RUNTIME_HOME = STUDIO_ROOT / ".runtime_home"
(RUNTIME_HOME / ".streamlit").mkdir(parents=True, exist_ok=True)
(RUNTIME_HOME / ".matplotlib").mkdir(parents=True, exist_ok=True)

os.environ.setdefault("HOME", str(RUNTIME_HOME))
os.environ.setdefault("MPLCONFIGDIR", str(RUNTIME_HOME / ".matplotlib"))
os.environ.setdefault("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")

for _p in (str(STUDIO_ROOT), str(PYDEPS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import streamlit as st

st.set_page_config(
    page_title="ADGM Research Studio",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

from core.config import APP_SUBTITLE, APP_TITLE
from core.styles import apply_scientific_theme
from database.db import init_db

init_db()
apply_scientific_theme()


def _render_active(section_name: str) -> None:
    if section_name == "A. Research Overview":
        from pages.overview import render_overview_page
        render_overview_page()
    elif section_name == "B. Independent ML Benchmark Lab":
        from pages.ml_benchmark import render_ml_benchmark_page
        render_ml_benchmark_page()
    elif section_name == "C. Embedded Performance Lab":
        from pages.embedded_perf import render_embedded_perf_page
        render_embedded_perf_page()
    elif section_name == "D. Engineering Simulation Lab":
        from pages.engineering_sims import render_engineering_sims_page
        render_engineering_sims_page()
    elif section_name == "E. Signal Quality Research":
        from pages.signal_quality import render_signal_quality_page
        render_signal_quality_page()
    elif section_name == "F. Verification & Validation Centre":
        from pages.validation_centre import render_validation_centre_page
        render_validation_centre_page()
    elif section_name == "G. Research Literature Centre":
        from pages.literature_centre import render_literature_centre_page
        render_literature_centre_page()
    elif section_name == "H. Research Reports (PDF / CSV)":
        from pages.reports_page import render_reports_page
        render_reports_page()
    else:
        from pages.architecture_page import render_architecture_page
        render_architecture_page()


SECTIONS = {
    "A. Research Overview": "1. Overview",
    "B. Independent ML Benchmark Lab": "2. ML Benchmark",
    "C. Embedded Performance Lab": "3. Compute Profiler",
    "D. Engineering Simulation Lab": "4. Simulations",
    "E. Signal Quality Research": "5. Signal Quality",
    "F. Verification & Validation Centre": "6. V&V Centre",
    "G. Research Literature Centre": "7. Literature",
    "H. Research Reports (PDF / CSV)": "8. Reports",
    "Conceptual System Visualization": "9. Architecture",
}

section_names = list(SECTIONS.keys())
if "active_section" not in st.session_state or st.session_state.active_section not in SECTIONS:
    st.session_state.active_section = section_names[0]

with st.sidebar:
    st.markdown(f"### {APP_TITLE}")
    st.caption(APP_SUBTITLE)
    st.markdown("---")
    st.markdown("**Research Pathway**")
    for sec_name in section_names:
        is_active = st.session_state.active_section == sec_name
        if st.button(
            sec_name,
            key=f"nav_{sec_name}",
            type="primary" if is_active else "secondary",
            width="stretch",
        ):
            st.session_state.active_section = sec_name
            st.rerun()

# Top Portal Header & Interactive Research Pathway Bar
st.markdown(
    f"""
    <div class="clay-header">
        <div style="font-size:0.70rem;font-family:'SF Mono',Menlo,monospace;color:#57524A;font-weight:600;letter-spacing:0.12em;text-transform:uppercase;">
            Computational Engineering &amp; Validation Workspace
        </div>
        <div style="font-family:'Charter','Georgia',serif;font-size:1.85rem;font-weight:700;color:#111111;margin-top:3px;">{APP_TITLE}</div>
        <div style="font-size:0.90rem;color:#4A463F;margin-top:3px;">{APP_SUBTITLE}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Visual Research Pathway Breadcrumb Strip
pathway_chips = []
for idx, sec_name in enumerate(section_names):
    short_lbl = SECTIONS[sec_name]
    cls = "pathway-step pathway-step-active" if st.session_state.active_section == sec_name else "pathway-step"
    pathway_chips.append(f'<span class="{cls}">{short_lbl}</span>')
st.markdown(
    f'<div class="pathway-strip">{"<span style=\'color:#8A8275;font-size:0.8rem;\'>→</span>".join(pathway_chips)}</div>',
    unsafe_allow_html=True,
)

# Render Active Research Module
_render_active(st.session_state.active_section)
