import pandas as pd
import streamlit as st

from database.db import add_literature_ref, delete_literature_ref, fetch_all


def render_literature_centre_page() -> None:
    st.subheader("G. Research Literature Centre")
    st.caption(
        "Manage verified academic literature, engineering methods, limitations, and ADGM research gaps. "
        "Only verified references entered or pre-seeded foundational standards are displayed; no metrics are fabricated."
    )

    with st.expander("+ Add Verified Paper or Technical Reference", expanded=True):
        with st.form("lit_form"):
            l1, l2 = st.columns([2, 1])
            title = l1.text_input("Paper Title", placeholder="Exact paper title...")
            year = l2.number_input("Publication Year", min_value=1900, max_value=2030, value=2023)

            l3, l4, l5 = st.columns(3)
            authors = l3.text_input("Authors", placeholder="Author A, Author B")
            venue = l4.text_input("Journal or Conference", placeholder="IEEE / JMLR / ASME...")
            doi = l5.text_input("DOI or URL", placeholder="https://doi.org/...")

            methodology = st.text_area("Research Methodology", placeholder="Core mathematical or ML methodology...")
            findings = st.text_area("Published Findings (Exact reported scope only)", placeholder="Documented findings...")
            limitations = st.text_area("Published Limitations", placeholder="Key assumptions, gaps, or constraints...")
            relevance = st.text_area("Relevance to ADGM Research", placeholder="How this informs ADGM modeling or validation...")

            if st.form_submit_button("Save Literature Reference"):
                if not title.strip() or not authors.strip():
                    st.error("Paper title and authors are required.")
                else:
                    add_literature_ref(
                        {
                            "title": title.strip(),
                            "authors": authors.strip(),
                            "pub_year": int(year),
                            "venue": venue.strip() or "Unspecified",
                            "doi_or_url": doi.strip() or "N/A",
                            "methodology": methodology.strip() or "N/A",
                            "findings": findings.strip() or "N/A",
                            "limitations": limitations.strip() or "N/A",
                            "relevance": relevance.strip() or "N/A",
                        }
                    )
                    st.success("Added literature reference to SQLite.")
                    st.rerun()

    refs = fetch_all("literature_refs", order_by="pub_year DESC, id DESC")
    if not refs:
        st.info("No literature entries recorded.")
        return

    st.markdown("#### Literature Comparison Matrix")
    ldf = pd.DataFrame(refs)[
        ["id", "pub_year", "title", "authors", "venue", "doi_or_url", "methodology", "findings", "limitations", "relevance"]
    ]
    st.dataframe(ldf, width="stretch", hide_index=True)

    st.markdown("#### Research-Gap Synthesis")
    gap_rows = [
        {
            "ID": r["id"],
            "Reference": f"{r['authors']} ({r['pub_year']})",
            "Identified Limitation / Gap": r["limitations"],
            "ADGM Studio Validation Link": r["relevance"],
        }
        for r in refs
    ]
    st.dataframe(pd.DataFrame(gap_rows), width="stretch", hide_index=True)

    del_id = st.selectbox("Delete reference by ID (optional)", [0] + [r["id"] for r in refs])
    if del_id and st.button("Remove Reference"):
        delete_literature_ref(int(del_id))
        st.warning(f"Deleted reference ID {del_id}.")
        st.rerun()
