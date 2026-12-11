from datetime import datetime, timezone
import io
import json
from pathlib import Path
from typing import Any, Dict, List

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError:
    plt = None
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from core.config import REPORTS_DIR
from database.db import fetch_all, log_report


NAVY = colors.HexColor("#0A101D")
TEAL = colors.HexColor("#0F766E")
LIGHT_BG = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#CBD5E1")


def _table(rows: List[List[Any]], widths=None) -> Table:
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 1), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return t


def _build_ml_chart_image(ml_rows: List[Dict[str, Any]]) -> io.BytesIO:
    fig, ax = plt.subplots(figsize=(6.4, 2.5), dpi=150)
    labels = [f"{r['model_name'][:14]}\n({r['dataset_name'][:12]})" for r in ml_rows[:6]]
    accs = [r["accuracy"] * 100.0 for r in ml_rows[:6]]
    f1s = [r["f1_w"] * 100.0 for r in ml_rows[:6]]
    x = range(len(labels))
    ax.bar([i - 0.18 for i in x], accs, width=0.35, label="Accuracy (%)", color="#0284C7")
    ax.bar([i + 0.18 for i in x], f1s, width=0.35, label="Weighted F1 (%)", color="#0D9488")
    ax.set_ylim(0, 105)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=7)
    ax.set_ylabel("Score (%)", fontsize=8)
    ax.set_title("Independent ML Benchmark Results (Held-Out Test Splits)", fontsize=9, fontweight="bold")
    ax.legend(fontsize=7)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return buf


def generate_studio_pdf_report(
    title: str = "ADGM Research Studio — Scientific & Validation Report",
    author: str = "ADGM Research Group",
    conclusions: str = "",
) -> Dict[str, Any]:
    """Compile a comprehensive PDF research report from actual SQLite records."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"ADGM_Studio_Report_{ts}.pdf"
    pdf_path = REPORTS_DIR / filename

    datasets = fetch_all("datasets")
    experiments = fetch_all("experiments")
    ml_rows = fetch_all("ml_benchmarks")
    emb_rows = fetch_all("embedded_benchmarks")
    sim_rows = fetch_all("simulation_runs")
    vv_rows = fetch_all("vv_records")
    lit_rows = fetch_all("literature_refs")

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("StudioH1", fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=NAVY, spaceAfter=4))
    styles.add(ParagraphStyle("StudioSub", fontName="Helvetica", fontSize=10, leading=14, textColor=TEAL, spaceAfter=12))
    styles.add(ParagraphStyle("StudioH2", fontName="Helvetica-Bold", fontSize=12, leading=16, textColor=NAVY, spaceBefore=12, spaceAfter=5))
    styles.add(ParagraphStyle("StudioBody", fontName="Helvetica", fontSize=9, leading=13, textColor=colors.HexColor("#1E293B"), spaceAfter=5))
    styles.add(ParagraphStyle("StudioNote", fontName="Helvetica-Oblique", fontSize=8.5, leading=12, backColor=LIGHT_BG, borderPadding=6, spaceAfter=8))

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title=title,
        author=author,
    )

    story: List[Any] = []
    gen_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    story.append(Paragraph("ADGM RESEARCH STUDIO", styles["StudioSub"]))
    story.append(Paragraph(title, styles["StudioH1"]))
    story.append(Paragraph(f"Author: <b>{author}</b> | Generated: <b>{gen_str}</b>", styles["StudioBody"]))
    story.append(
        Paragraph(
            "Evidence Classification Notice: Every result in this report is explicitly tagged as <b>Proposed</b> "
            "(planned objective), <b>Simulated</b> (computational model), <b>Measured</b> (actual local execution), "
            "or <b>Independently validated</b> (compared against independent analytical/external reference data). "
            "Host-computer CPU benchmarks do not represent bare-metal microcontroller measurements.",
            styles["StudioNote"],
        )
    )

    # 1. Experiment Methodology & Governing Equations
    story.append(Paragraph("1. Experiment Methodology &amp; Governing Equations", styles["StudioH2"]))
    story.append(
        Paragraph(
            "<b>A. Independent ML Benchmarks:</b> Supervised classification evaluated on benign public UCI datasets "
            "or clearly marked synthetic proxy datasets using stratified train/test splits, median imputation, and "
            "standard scaling fitted strictly on training data.<br/>"
            "<b>B. Cantilever Beam Deflection:</b> Euler-Bernoulli governing equation EI·d²y/dx² = M(x) with I = bh³/12, "
            "comparing closed-form analytical deflection against a 2nd-order finite-difference banded solver.<br/>"
            "<b>C. 1D Transient Heat Conduction:</b> Diffusion PDE ∂T/∂t = α·∂²T/∂x² solved via Crank-Nicolson / FTCS "
            "(Fourier number Fo = α·Δt/Δx²) and validated against a 60-term Fourier sine series analytical solution.<br/>"
            "<b>D. Signal Quality Processing:</b> Benign synthetic waveforms perturbed with calibrated Gaussian noise, "
            "evaluated using Butterworth, Savitzky-Golay, and Moving-Average reconstruction with FFT spectral analysis.",
            styles["StudioBody"],
        )
    )

    # 2. Datasets & Input Parameters
    story.append(Paragraph("2. Registered Datasets &amp; Provenance", styles["StudioH2"]))
    if datasets:
        ds_tbl = [["Dataset Name", "Synthetic?", "Rows", "Features", "Provenance"]]
        for d in datasets[:10]:
            ds_tbl.append([
                d["name"][:28],
                "Yes (Synthetic)" if d["is_synthetic"] else "No (Public/CSV)",
                str(d["row_count"]),
                str(d["feature_count"]),
                d["provenance"][:38],
            ])
        story.append(_table(ds_tbl, widths=[1.7 * inch, 1.0 * inch, 0.55 * inch, 0.65 * inch, 3.2 * inch]))
    else:
        story.append(Paragraph("No datasets registered yet.", styles["StudioBody"]))

    # 3. ML Benchmark Results & Graph
    story.append(Paragraph("3. Independent ML Benchmark Results [Evidence: Measured]", styles["StudioH2"]))
    if ml_rows:
        ml_tbl = [["Exp ID", "Model", "Dataset", "Acc.", "F1", "Train (ms)", "Evidence"]]
        for r in ml_rows[:10]:
            ml_tbl.append([
                r["experiment_code"],
                r["model_name"][:22],
                r["dataset_name"][:20],
                f"{r['accuracy']*100:.2f}%",
                f"{r['f1_w']*100:.2f}%",
                f"{r['train_time_ms']:.1f}",
                r["evidence_level"],
            ])
        story.append(_table(ml_tbl, widths=[0.95 * inch, 1.45 * inch, 1.4 * inch, 0.65 * inch, 0.65 * inch, 0.75 * inch, 1.25 * inch]))
        story.append(Spacer(1, 8))
        if plt is not None:
            chart_buf = _build_ml_chart_image(ml_rows)
            story.append(Image(chart_buf, width=6.4 * inch, height=2.4 * inch))
    else:
        story.append(Paragraph("No ML benchmark runs recorded yet.", styles["StudioBody"]))

    # 4. Host-CPU Performance Measurements
    story.append(Paragraph("4. Local Compute Performance Measurements [Evidence: Measured on Host CPU]", styles["StudioH2"]))
    if emb_rows:
        emb_tbl = [["Model", "Environment", "Iters", "Median (ms)", "P95 (ms)", "Throughput", "Mem (MB)", "Size (KB)"]]
        for r in emb_rows[:8]:
            emb_tbl.append([
                r["model_name"][:18],
                "Host CPU",
                str(r["iterations"]),
                f"{r['median_latency_ms']:.3f}",
                f"{r['p95_latency_ms']:.3f}",
                f"{r['throughput_sps']:.1f}/s",
                f"{r['process_memory_mb']:.1f}",
                f"{r['model_size_kb']:.1f}",
            ])
        story.append(_table(emb_tbl, widths=[1.35 * inch, 0.85 * inch, 0.55 * inch, 0.85 * inch, 0.8 * inch, 0.9 * inch, 0.75 * inch, 0.75 * inch]))
    else:
        story.append(Paragraph("No local CPU latency benchmarks recorded yet.", styles["StudioBody"]))

    # 5. Engineering Simulations & Verification/Validation
    story.append(Paragraph("5. Engineering Simulations &amp; Verification / Validation", styles["StudioH2"]))
    if sim_rows:
        sim_tbl = [["Study", "Exp Code", "Max Abs Error", "RMSE", "Evidence"]]
        for s in sim_rows[:10]:
            sim_tbl.append([
                s["study_name"],
                s["experiment_code"],
                f"{s['max_abs_error']:.6g}",
                f"{s['rmse']:.6g}",
                s["evidence_level"],
            ])
        story.append(_table(sim_tbl, widths=[2.2 * inch, 1.4 * inch, 1.2 * inch, 1.0 * inch, 1.3 * inch]))
        story.append(Spacer(1, 6))

    if vv_rows:
        vv_tbl = [["Exp ID", "Objective", "Expected", "Actual", "Abs Error", "Status"]]
        for v in vv_rows[:10]:
            vv_tbl.append([
                v["experiment_id"],
                v["research_objective"][:26],
                v["expected_result"][:18],
                v["actual_result"][:18],
                f"{v['absolute_error']:.5g}" if v["absolute_error"] is not None else "N/A",
                v["validation_status"],
            ])
        story.append(_table(vv_tbl, widths=[1.0 * inch, 1.8 * inch, 1.15 * inch, 1.15 * inch, 0.8 * inch, 1.2 * inch]))
    else:
        story.append(Paragraph("No V&V records logged yet.", styles["StudioBody"]))

    # Proposed Objectives vs Actual Summary
    proposed = [e for e in experiments if e["evidence_level"] == "Proposed"]
    if proposed:
        story.append(Paragraph("6. Planned / Proposed Research Objectives [Evidence: Proposed]", styles["StudioH2"]))
        for p in proposed[:6]:
            story.append(Paragraph(f"• <b>{p['experiment_code']}</b> ({p['module']}): {p['title']} — <i>{p['notes']}</i>", styles["StudioBody"]))

    story.append(PageBreak())

    # 7. Literature References & Limitations & Conclusions
    story.append(Paragraph("7. Literature References [Published Methodology]", styles["StudioH2"]))
    if lit_rows:
        for idx, ref in enumerate(lit_rows[:12], start=1):
            story.append(
                Paragraph(
                    f"[{idx}] {ref['authors']} ({ref['pub_year']}). <i>{ref['title']}</i>. "
                    f"{ref['venue']}. Ref: {ref['doi_or_url']}",
                    styles["StudioBody"],
                )
            )
    else:
        story.append(Paragraph("No literature references logged.", styles["StudioBody"]))

    story.append(Paragraph("8. Technical Limitations", styles["StudioH2"]))
    story.append(
        Paragraph(
            "1. Local latency benchmarks reflect host workstation Python/CPU execution rather than bare-metal MCU hardware.<br/>"
            "2. Independent ML benchmarks use benign public or synthetic tabular datasets and do not represent operational field telemetry.<br/>"
            "3. Beam deflection and 1D heat simulations rely on idealized linear elastic / constant-property assumptions.",
            styles["StudioBody"],
        )
    )

    story.append(Paragraph("9. Conclusions", styles["StudioH2"]))
    default_concl = (
        "ADGM Research Studio provides a reproducible computational testbed separating theoretical proposals, "
        "simulated physics, locally measured ML benchmarks, and independently validated analytical comparisons."
    )
    story.append(Paragraph(conclusions.strip() or default_concl, styles["StudioBody"]))

    doc.build(story)
    log_report(title=title, author=author, fmt="PDF", file_path=str(pdf_path))
    return {"filename": filename, "file_path": str(pdf_path), "generated_at": gen_str}


def export_studio_csv_bundle() -> Dict[str, Any]:
    """Export unified experiment, ML benchmark, simulation, and V&V summary CSV."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"ADGM_Studio_Data_{ts}.csv"
    csv_path = REPORTS_DIR / filename

    rows: List[Dict[str, Any]] = []
    for r in fetch_all("ml_benchmarks"):
        rows.append(
            {
                "category": "ML Benchmark",
                "experiment_id": r["experiment_code"],
                "name": f"{r['model_name']} @ {r['dataset_name']}",
                "evidence_level": r["evidence_level"],
                "primary_metric": f"acc={r['accuracy']:.4f}; f1={r['f1_w']:.4f}",
                "secondary_metric": f"train_ms={r['train_time_ms']:.2f}; infer_ms={r['inference_time_ms']:.3f}",
                "created_at": r["created_at"],
            }
        )
    for r in fetch_all("embedded_benchmarks"):
        rows.append(
            {
                "category": "Host CPU Latency",
                "experiment_id": f"PERF-{r['id']}",
                "name": r["model_name"],
                "evidence_level": r["evidence_level"],
                "primary_metric": f"median_ms={r['median_latency_ms']:.4f}; p95_ms={r['p95_latency_ms']:.4f}",
                "secondary_metric": f"throughput_sps={r['throughput_sps']:.1f}; mem_mb={r['process_memory_mb']:.2f}",
                "created_at": r["created_at"],
            }
        )
    for r in fetch_all("simulation_runs"):
        rows.append(
            {
                "category": "Engineering Simulation",
                "experiment_id": r["experiment_code"],
                "name": r["study_name"],
                "evidence_level": r["evidence_level"],
                "primary_metric": f"max_abs_error={r['max_abs_error']:.6g}",
                "secondary_metric": f"rmse={r['rmse']:.6g}",
                "created_at": r["created_at"],
            }
        )
    for r in fetch_all("vv_records"):
        rows.append(
            {
                "category": "Verification & Validation",
                "experiment_id": r["experiment_id"],
                "name": r["research_objective"],
                "evidence_level": r["validation_status"],
                "primary_metric": f"expected={r['expected_result']}; actual={r['actual_result']}",
                "secondary_metric": f"abs_err={r['absolute_error']}; rel_err_pct={r['relative_error_pct']}",
                "created_at": r["created_at"],
            }
        )
    for r in fetch_all("experiments"):
        rows.append(
            {
                "category": f"Experiment ({r['module']})",
                "experiment_id": r["experiment_code"],
                "name": r["title"],
                "evidence_level": r["evidence_level"],
                "primary_metric": r["results_json"],
                "secondary_metric": r["notes"],
                "created_at": r["created_at"],
            }
        )

    df = pd.DataFrame(rows)
    df.to_csv(csv_path, index=False)
    log_report(title="ADGM Unified CSV Export", author="ADGM Research Studio", fmt="CSV", file_path=str(csv_path))
    return {"filename": filename, "file_path": str(csv_path), "row_count": len(df)}
