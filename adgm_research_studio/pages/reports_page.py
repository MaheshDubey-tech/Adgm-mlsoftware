from pathlib import Path
import pandas as pd
import streamlit as st

from database.db import fetch_all
from reports.pdf_generator import export_studio_csv_bundle, generate_studio_pdf_report


def render_reports_page() -> None:
    st.subheader("H. Research Reports & Reproducible Exports")
    st.caption(
        "Generate competition-ready PDF and CSV reports from stored SQLite records, explicitly distinguishing "
        "Measured executions, Simulated studies, Proposed objectives, and Published references."
    )

    with st.form("report_gen_form"):
        c1, c2 = st.columns(2)
        title = c1.text_input("Report Title", value="ADGM Research Studio — Engineering & ML Validation Report")
        author = c2.text_input("Author / Research Team", value="ADGM Engineering Research Group")
        conclusions = st.text_area(
            "Custom Conclusions (Optional)",
            value="",
            placeholder="Add concise research conclusions grounded strictly in recorded executions...",
        )
        b1, b2 = st.columns(2)
        gen_pdf = b1.form_submit_button("Generate PDF Research Report", type="primary", width="stretch")
        gen_csv = b2.form_submit_button("Export Unified CSV Dataset Bundle", width="stretch")

    if gen_pdf:
        with st.spinner("Rendering Matplotlib figures & compiling ReportLab PDF..."):
            res = generate_studio_pdf_report(title=title, author=author, conclusions=conclusions)
        st.success(f"Generated PDF: {res['filename']} ({res['generated_at']})")
        pdf_bytes = Path(res["file_path"]).read_bytes()
        st.download_button(
            "Download Generated PDF Report",
            data=pdf_bytes,
            file_name=res["filename"],
            mime="application/pdf",
            width="stretch",
        )

    if gen_csv:
        res_csv = export_studio_csv_bundle()
        st.success(f"Exported CSV bundle: {res_csv['filename']} ({res_csv['row_count']} rows)")
        csv_bytes = Path(res_csv["file_path"]).read_bytes()
        st.download_button(
            "Download Unified CSV Export",
            data=csv_bytes,
            file_name=res_csv["filename"],
            mime="text/csv",
            width="stretch",
        )

    st.markdown("---")
    st.markdown("#### Export & Report History")
    hist = fetch_all("report_history")
    if hist:
        hdf = pd.DataFrame(hist)
        st.dataframe(hdf, width="stretch", hide_index=True)
        latest = hist[0]
        p = Path(latest["file_path"])
        if p.exists():
            st.download_button(
                f"Download Latest ({p.name})",
                data=p.read_bytes(),
                file_name=p.name,
                mime="application/pdf" if latest["format"] == "PDF" else "text/csv",
            )
    else:
        st.info("No reports exported yet.")
