import streamlit as st
from .config import EVIDENCE_COLORS


def apply_scientific_theme() -> None:
    """
    Apply restrained 3-color editorial research styling:
      1. Ivory   (#FAF8F4) — primary reading canvas
      2. White   (#FFFFFF) — elevated cards, charts, inputs
      3. Beige   (#EFECE4 / #DDD6C7 borders) — sidebar & structured surfaces
      Typography: Crisp black (#111111) with Georgia/Charter headings and SF Pro/Helvetica body.
    """
    st.markdown(
        """
        <style>
        /* Typography foundation */
        html, body, [class*="css"] {
            font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", Arial, sans-serif;
            color: #111111;
        }

        /* Primary Ivory Canvas */
        .stApp {
            background-color: #FAF8F4;
            color: #111111;
        }

        /* Warm Beige Sidebar */
        [data-testid="stSidebar"] {
            background-color: #EFECE4;
            border-right: 1px solid #DCD5C7;
        }

        [data-testid="stSidebar"] * {
            color: #111111;
        }

        /* Authoritative Serif Headings */
        h1, h2, h3 {
            font-family: "Charter", "Georgia", "Times New Roman", serif !important;
            color: #111111 !important;
            font-weight: 700 !important;
            letter-spacing: -0.01em;
        }

        h4 {
            font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", sans-serif !important;
            color: #111111 !important;
            font-weight: 600 !important;
        }

        p, span, label, div {
            color: #111111;
        }

        /* Editorial White Header */
        .clay-header {
            background-color: #FFFFFF;
            border: 1px solid #DDD6C7;
            border-radius: 10px;
            padding: 20px 24px;
            margin-bottom: 12px;
            box-shadow: 0 1px 3px rgba(17, 17, 17, 0.04);
        }

        /* Research Pathway Strip */
        .pathway-strip {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 6px;
            margin-bottom: 18px;
            padding: 10px 14px;
            background-color: #EFECE4;
            border: 1px solid #DDD6C7;
            border-radius: 8px;
        }

        .pathway-step {
            font-size: 0.75rem;
            font-weight: 500;
            padding: 4px 10px;
            border-radius: 6px;
            color: #3D3932;
            background-color: #FFFFFF;
            border: 1px solid #DDD6C7;
        }

        .pathway-step-active {
            color: #FFFFFF !important;
            background-color: #111111;
            border-color: #111111;
            font-weight: 600;
        }

        /* Clean White Metric & Content Cards */
        .lab-card {
            background-color: #FFFFFF;
            border: 1px solid #DDD6C7;
            border-radius: 10px;
            padding: 15px 17px;
            margin-bottom: 10px;
            box-shadow: 0 1px 2px rgba(17, 17, 17, 0.03);
        }

        .lab-metric-label {
            font-size: 0.70rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #57524A;
            font-weight: 600;
        }

        .lab-metric-value {
            font-size: 1.42rem;
            font-weight: 700;
            color: #111111;
            font-family: "SF Mono", Menlo, Monaco, Consolas, monospace;
            margin-top: 4px;
        }

        .lab-metric-sub {
            font-size: 0.76rem;
            color: #4A463F;
            margin-top: 3px;
        }

        .evidence-badge {
            display: inline-block;
            padding: 2px 9px;
            border-radius: 4px;
            font-size: 0.72rem;
            font-weight: 600;
            background-color: #EFECE4;
            color: #111111;
            border: 1px solid #C9C0B0;
        }

        /* Streamlit Native Metrics */
        [data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #DDD6C7;
            padding: 13px 15px;
            border-radius: 10px;
            box-shadow: 0 1px 2px rgba(17, 17, 17, 0.03);
        }

        [data-testid="stMetricLabel"] p {
            color: #57524A !important;
            font-size: 0.75rem !important;
            font-weight: 600 !important;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }

        [data-testid="stMetricValue"] {
            color: #111111 !important;
            font-family: "SF Mono", Menlo, Monaco, Consolas, monospace !important;
            font-size: 1.28rem !important;
        }

        /* Restrained Buttons */
        .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
            border-radius: 7px !important;
            font-weight: 600 !important;
            font-size: 0.84rem !important;
            border: 1px solid #CFC7B8 !important;
            box-shadow: none !important;
            transition: background-color 0.15s ease, border-color 0.15s ease !important;
        }

        .stButton > button[kind="secondary"] {
            background-color: #FFFFFF !important;
            color: #111111 !important;
        }

        .stButton > button[kind="secondary"]:hover {
            background-color: #FAF8F4 !important;
            border-color: #111111 !important;
        }

        .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
            background-color: #111111 !important;
            color: #FFFFFF !important;
            border-color: #111111 !important;
        }

        .stButton > button[kind="primary"] *, .stFormSubmitButton > button[kind="primary"] * {
            color: #FFFFFF !important;
        }

        /* Clean Expander & Form Surfaces */
        [data-testid="stExpander"], [data-testid="stForm"] {
            background-color: #FFFFFF !important;
            border-radius: 10px !important;
            border: 1px solid #DDD6C7 !important;
        }

        /* Editorial Tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            border-bottom: 1px solid #DDD6C7;
            padding-bottom: 6px;
        }
        .stTabs [data-baseweb="tab"] {
            background-color: #EFECE4;
            color: #111111;
            border-radius: 6px;
            padding: 6px 14px;
            border: 1px solid #DDD6C7;
            font-weight: 500;
        }
        .stTabs [aria-selected="true"] {
            background-color: #111111 !important;
            border-color: #111111 !important;
            color: #FFFFFF !important;
        }
        .stTabs [aria-selected="true"] * {
            color: #FFFFFF !important;
        }

        /* Alert / Info boxes in Beige & White */
        [data-testid="stAlert"] {
            background-color: #EFECE4 !important;
            color: #111111 !important;
            border: 1px solid #D4CCBC !important;
            border-radius: 8px !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(label: str, value: str, subtext: str = "", accent: str = "#111111") -> str:
    return (
        f'<div class="lab-card" style="border-top: 2px solid #111111;">'
        f'<div class="lab-metric-label">{label}</div>'
        f'<div class="lab-metric-value">{value}</div>'
        f'<div class="lab-metric-sub">{subtext}</div>'
        f"</div>"
    )


def evidence_badge_html(level: str) -> str:
    return f'<span class="evidence-badge">{level}</span>'
