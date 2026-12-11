from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy.orm import Session

from ..database import REPORTS_DIR
from ..models import AerodynamicObservation, Dataset, ModelVersion, SensorObservation


NAVY = colors.HexColor("#0B162C")
DARK_SLATE = colors.HexColor("#13223D")
CYAN_ACCENT = colors.HexColor("#0284C7")
BORDER_GRAY = colors.HexColor("#CBD5E1")
LIGHT_BG = colors.HexColor("#F1F5F9")
EMERALD = colors.HexColor("#059669")
AMBER = colors.HexColor("#D97706")


def _build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="ADGMTitle",
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=24,
            textColor=NAVY,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ADGMSubtitle",
            fontName="Helvetica",
            fontSize=11,
            leading=15,
            textColor=CYAN_ACCENT,
            spaceAfter=14,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeader",
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            textColor=NAVY,
            spaceBefore=14,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodyTextADGM",
            fontName="Helvetica",
            fontSize=9.5,
            leading=14,
            textColor=colors.HexColor("#1E293B"),
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="CalloutBox",
            fontName="Helvetica-Oblique",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#0F172A"),
            backColor=LIGHT_BG,
            borderPadding=8,
            spaceBefore=6,
            spaceAfter=10,
        )
    )
    return styles


def _styled_table(data: List[List[Any]], col_widths=None) -> Table:
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 1), (-1, -1), 8.5),
                ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#1E293B")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return tbl


def generate_research_pdf(
    db: Session,
    title: str = "ADGM Research & Engineering Evaluation Report",
    author: str = "ADGM Research Team",
    include_sensor_model_id: Optional[int] = None,
    include_aero_model_id: Optional[int] = None,
    notes: str = "",
) -> Dict[str, Any]:
    """Generate a comprehensive PDF research report using real database metrics."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"ADGM_Research_Report_{ts}.pdf"
    output_path = REPORTS_DIR / filename

    datasets = db.query(Dataset).order_by(Dataset.id.asc()).all()
    sensor_models = (
        db.query(ModelVersion)
        .filter(ModelVersion.domain == "sensor")
        .order_by(ModelVersion.id.desc())
        .all()
    )
    aero_models = (
        db.query(ModelVersion)
        .filter(ModelVersion.domain == "aerodynamic")
        .order_by(ModelVersion.id.desc())
        .all()
    )

    selected_sensor_model = (
        db.query(ModelVersion).filter(ModelVersion.id == include_sensor_model_id).first()
        if include_sensor_model_id
        else next((m for m in sensor_models if m.is_active), sensor_models[0] if sensor_models else None)
    )
    selected_aero_model = (
        db.query(ModelVersion).filter(ModelVersion.id == include_aero_model_id).first()
        if include_aero_model_id
        else next((m for m in aero_models if m.is_active), aero_models[0] if aero_models else None)
    )

    # Separate synthetic vs measured/experimental/manual observation counts
    sensor_synth_cnt = db.query(SensorObservation).filter(SensorObservation.source_origin == "synthetic").count()
    sensor_exp_cnt = db.query(SensorObservation).filter(SensorObservation.source_origin != "synthetic").count()
    aero_synth_cnt = db.query(AerodynamicObservation).filter(AerodynamicObservation.source_origin == "synthetic").count()
    aero_exp_cnt = db.query(AerodynamicObservation).filter(AerodynamicObservation.source_origin != "synthetic").count()

    # Flow regime distribution
    aero_rows = db.query(AerodynamicObservation).all()
    regime_counts: Dict[str, int] = {}
    body_stats: Dict[str, List[float]] = {}
    for r in aero_rows:
        regime_counts[r.flow_regime] = regime_counts.get(r.flow_regime, 0) + 1
        body_stats.setdefault(r.test_body_type, []).append(r.drag_coefficient)

    styles = _build_styles()
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=title,
        author=author,
    )

    story: List[Any] = []
    generated_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Header Banner
    story.append(Paragraph("ADGM INTELLIGENCE", styles["ADGMSubtitle"]))
    story.append(Paragraph(title, styles["ADGMTitle"]))
    story.append(
        Paragraph(
            f"Prepared by: <b>{author}</b> &nbsp;|&nbsp; Generated: <b>{generated_str}</b> &nbsp;|&nbsp; Platform: <b>ADGM ML &amp; Aerospace Analytics v1.0</b>",
            styles["BodyTextADGM"],
        )
    )
    story.append(
        Paragraph(
            "Research Compliance Notice: This platform is an independent aerospace sensing and subsonic wind-tunnel "
            "research demonstrator. It strictly excludes weapon targeting, projectile interception, firing solutions, "
            "airburst timing, and detonation optimization.",
            styles["CalloutBox"],
        )
    )

    # 1. Project Overview
    story.append(Paragraph("1. Project Overview", styles["SectionHeader"]))
    story.append(
        Paragraph(
            "ADGM (Advanced Machine Learning &amp; Aerospace Analytics Platform) integrates a Python-based machine learning "
            "and computational physics engine with a real-time research dashboard. The platform demonstrates end-to-end "
            "engineering workflows: reproducible synthetic telemetry generation, CSV experimental data ingestion, automated "
            "validation and feature extraction, multi-family model training (Scikit-learn &amp; PyTorch), versioned model "
            "registry management, and non-weaponized wind-tunnel aerodynamic drag analysis.",
            styles["BodyTextADGM"],
        )
    )
    if notes.strip():
        story.append(Paragraph(f"<b>Author Research Notes:</b> {notes.strip()}", styles["BodyTextADGM"]))

    # 2. Software Architecture
    story.append(Paragraph("2. Software Architecture", styles["SectionHeader"]))
    story.append(
        Paragraph(
            "The system implements a modular four-tier local architecture capable of completely offline execution: "
            "(1) React + TypeScript + Recharts interactive dashboard; (2) FastAPI + Pydantic REST validation layer; "
            "(3) ML &amp; Physics Engine built with NumPy, Pandas, Scikit-learn, PyTorch, and Joblib covering Sensor "
            "Intelligence, Aerodynamic Research Analytics, and Held-Out Model Evaluation; and (4) Persistent SQLite "
            "database (SQLAlchemy ORM) paired with local versioned model artifact storage.",
            styles["BodyTextADGM"],
        )
    )

    # 3. Dataset Description (Synthetic vs Measured Experimental)
    story.append(Paragraph("3. Dataset Description &amp; Provenance", styles["SectionHeader"]))
    story.append(
        Paragraph(
            f"Data provenance is strictly tracked at the observation level to distinguish reproducible synthetic "
            f"benchmark records from measured experimental or manually entered test observations. Currently stored: "
            f"<b>{sensor_synth_cnt} synthetic</b> vs. <b>{sensor_exp_cnt} measured/manual</b> sensor observations, and "
            f"<b>{aero_synth_cnt} synthetic</b> vs. <b>{aero_exp_cnt} measured/experimental</b> aerodynamic records.",
            styles["BodyTextADGM"],
        )
    )

    ds_table_data = [["Dataset Name", "Domain", "Provenance", "Total Rows", "Approved Rows"]]
    for d in datasets:
        ds_table_data.append([d.name, d.domain.title(), d.source_type.title(), str(d.row_count), str(d.approved_count)])
    story.append(_styled_table(ds_table_data, col_widths=[2.2 * inch, 1.0 * inch, 1.1 * inch, 1.0 * inch, 1.1 * inch]))
    story.append(Spacer(1, 8))

    # 4. ML Methodology
    story.append(Paragraph("4. Machine Learning Methodology", styles["SectionHeader"]))
    story.append(
        Paragraph(
            "<b>Sensor Intelligence (Multi-Class Classification):</b> Classifies telemetry frames into <i>Normal</i>, "
            "<i>Signal Interference</i>, or <i>Sensor Anomaly</i> using standardized physical and engineered features "
            "(linear SNR and composite Stability Index). Models include Random Forest, Gradient Boosting, Regularized "
            "Logistic Regression, and a PyTorch Multi-Layer Perceptron (MLP) trained with Cross-Entropy loss.<br/>"
            "<b>Aerodynamic Research (Regression):</b> Estimates drag coefficient (C_d) and drag force (F_D) across "
            "non-weaponized wind-tunnel test bodies using Reynolds number (via Sutherland's dynamic viscosity law), "
            "Mach number, dynamic pressure, angle of attack, and geometry descriptors.",
            styles["BodyTextADGM"],
        )
    )

    # 5. Experimental Setup
    story.append(Paragraph("5. Experimental Setup &amp; Validation Protocol", styles["SectionHeader"]))
    story.append(
        Paragraph(
            "All reported performance metrics are computed strictly on held-out test splits (stratified for sensor "
            "classification; random seeded split for aerodynamic regression) using StandardScaler fitted exclusively on "
            "training partitions to prevent data leakage. Controlled model improvement allows approved new observations "
            "to be incorporated into subsequent versioned training runs (v1.0.x) for direct delta comparison.",
            styles["BodyTextADGM"],
        )
    )

    # 6. Training Results & 7. Model Evaluation
    story.append(Paragraph("6. Training Results &amp; Model Evaluation", styles["SectionHeader"]))
    if selected_sensor_model:
        story.append(
            Paragraph(
                f"<b>Sensor Intelligence Active/Selected Model:</b> {selected_sensor_model.model_family} "
                f"({selected_sensor_model.version_tag}) trained on <i>{selected_sensor_model.dataset_name}</i> "
                f"[Train: {selected_sensor_model.train_size}, Test: {selected_sensor_model.test_size}, "
                f"Time: {selected_sensor_model.training_time_ms:.1f} ms].",
                styles["BodyTextADGM"],
            )
        )
        s_tbl = [
            ["Accuracy", "Precision (W)", "Recall (W)", "F1 Score (W)", "Dataset Size"],
            [
                f"{(selected_sensor_model.accuracy or 0)*100:.2f}%",
                f"{(selected_sensor_model.precision_weighted or 0)*100:.2f}%",
                f"{(selected_sensor_model.recall_weighted or 0)*100:.2f}%",
                f"{(selected_sensor_model.f1_weighted or 0)*100:.2f}%",
                str(selected_sensor_model.total_dataset_size),
            ],
        ]
        story.append(_styled_table(s_tbl, col_widths=[1.3 * inch] * 5))
        story.append(Spacer(1, 8))

        if selected_sensor_model.confusion_matrix_json and selected_sensor_model.class_labels_json:
            cm = json.loads(selected_sensor_model.confusion_matrix_json)
            labels = json.loads(selected_sensor_model.class_labels_json)
            cm_tbl = [["True \\ Pred"] + labels]
            for lbl, row_vals in zip(labels, cm):
                cm_tbl.append([lbl] + [str(v) for v in row_vals])
            story.append(Paragraph("<b>Held-Out Confusion Matrix:</b>", styles["BodyTextADGM"]))
            story.append(_styled_table(cm_tbl, col_widths=[1.6 * inch] + [1.6 * inch] * len(labels)))
            story.append(Spacer(1, 10))

    if selected_aero_model:
        story.append(
            Paragraph(
                f"<b>Aerodynamic Regression Active/Selected Model:</b> {selected_aero_model.model_family} "
                f"({selected_aero_model.version_tag}) targeting <i>{selected_aero_model.target_column}</i> on "
                f"<i>{selected_aero_model.dataset_name}</i> [Train: {selected_aero_model.train_size}, "
                f"Test: {selected_aero_model.test_size}, Time: {selected_aero_model.training_time_ms:.1f} ms].",
                styles["BodyTextADGM"],
            )
        )
        a_tbl = [
            ["MAE", "RMSE", "R² Score", "Train / Test Split", "Total Records"],
            [
                f"{selected_aero_model.mae:.5f}" if selected_aero_model.mae is not None else "N/A",
                f"{selected_aero_model.rmse:.5f}" if selected_aero_model.rmse is not None else "N/A",
                f"{selected_aero_model.r2:.4f}" if selected_aero_model.r2 is not None else "N/A",
                f"{selected_aero_model.train_size} / {selected_aero_model.test_size}",
                str(selected_aero_model.total_dataset_size),
            ],
        ]
        story.append(_styled_table(a_tbl, col_widths=[1.3 * inch] * 5))
        story.append(Spacer(1, 10))

    # Version History Summary
    all_models = sensor_models + aero_models
    if all_models:
        story.append(Paragraph("<b>Model Version Comparison Log:</b>", styles["BodyTextADGM"]))
        hist_tbl = [["Domain", "Version", "Family", "N (Train/Test)", "Primary Metric", "Time (ms)"]]
        for m in all_models[:10]:
            metric_txt = (
                f"Acc {m.accuracy*100:.2f}% / F1 {m.f1_weighted:.3f}"
                if m.domain == "sensor" and m.accuracy is not None
                else f"R² {m.r2:.4f} / MAE {m.mae:.4f}"
            )
            hist_tbl.append([
                m.domain.title(),
                m.version_tag + (" *" if m.is_active else ""),
                m.model_family,
                f"{m.total_dataset_size} ({m.train_size}/{m.test_size})",
                metric_txt,
                f"{m.training_time_ms:.1f}",
            ])
        story.append(_styled_table(hist_tbl, col_widths=[0.9 * inch, 0.8 * inch, 1.5 * inch, 1.15 * inch, 1.45 * inch, 0.7 * inch]))

    story.append(PageBreak())

    # 8. Aerodynamic Analytics
    story.append(Paragraph("7. Aerodynamic Research Analytics", styles["SectionHeader"]))
    story.append(
        Paragraph(
            "Wind-tunnel calibration studies evaluate non-weaponized aerospace bodies (airfoil sections, calibration "
            "spheres, pitot-static probes, cylindrical probes, and lifting-body test articles) across laminar, "
            "transitional, and turbulent Reynolds regimes.",
            styles["BodyTextADGM"],
        )
    )
    if body_stats:
        aero_summary_tbl = [["Test Body Geometry", "Observations", "Mean C_d", "Min C_d", "Max C_d"]]
        for body, cds in sorted(body_stats.items()):
            aero_summary_tbl.append([
                body,
                str(len(cds)),
                f"{sum(cds)/len(cds):.4f}",
                f"{min(cds):.4f}",
                f"{max(cds):.4f}",
            ])
        story.append(_styled_table(aero_summary_tbl, col_widths=[2.1 * inch, 1.0 * inch, 1.1 * inch, 1.1 * inch, 1.1 * inch]))
        story.append(Spacer(1, 8))

    if regime_counts:
        regime_str = ", ".join(f"{k}: {v}" for k, v in sorted(regime_counts.items()))
        story.append(Paragraph(f"<b>Flow Regime Distribution:</b> {regime_str}.", styles["BodyTextADGM"]))

    # 9. Limitations
    story.append(Paragraph("8. Limitations", styles["SectionHeader"]))
    story.append(
        Paragraph(
            "1. Baseline datasets rely on seeded synthetic physical models with simulated Gaussian instrumentation noise; "
            "real wind-tunnel campaigns introduce wall-interference, blockage, and humidity effects not captured in "
            "synthetic generation.<br/>"
            "2. Sensor anomaly classification operates on frame-level feature vectors rather than long-horizon raw RF "
            "time-series waveforms.<br/>"
            "3. Subsonic compressibility corrections are bounded below transonic shock regimes (M &lt; 0.78).",
            styles["BodyTextADGM"],
        )
    )

    # 10. Future Research
    story.append(Paragraph("9. Future Research Directions", styles["SectionHeader"]))
    story.append(
        Paragraph(
            "1. Integration of real-time hardware-in-the-loop (HIL) wind-tunnel pressure scanner streams via serial/UDP.<br/>"
            "2. Temporal sequence modeling (1D-CNN / LSTM) in PyTorch for multi-frame sensor drift forecasting.<br/>"
            "3. Physics-Informed Neural Networks (PINNs) enforcing boundary-layer conservation constraints during sparse "
            "experimental calibration campaigns.<br/>"
            "4. Automated out-of-distribution (OOD) uncertainty quantification using ensemble variance.",
            styles["BodyTextADGM"],
        )
    )

    doc.build(story)
    return {
        "filename": filename,
        "file_path": str(output_path),
        "generated_at": generated_str,
        "synthetic_sensor_count": sensor_synth_cnt,
        "experimental_sensor_count": sensor_exp_cnt,
        "synthetic_aero_count": aero_synth_cnt,
        "experimental_aero_count": aero_exp_cnt,
    }
