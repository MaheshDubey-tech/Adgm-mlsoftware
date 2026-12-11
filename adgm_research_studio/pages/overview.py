import json
import pandas as pd
import plotly.express as px
import streamlit as st

from core.config import EVIDENCE_DESCRIPTIONS, EVIDENCE_LEVELS, SCOPE_NOTICE
from core.styles import evidence_badge_html, render_metric_card
from database.db import delete_experiment, fetch_all, save_experiment


def render_overview_page() -> None:
    st.subheader("A. Research Overview")
    st.caption(
        "Research pathway command centre tracking module progress, measured benchmarks, "
        "simulated engineering studies, and evidence classification."
    )

    datasets = fetch_all("datasets")
    experiments = fetch_all("experiments")
    ml_runs = fetch_all("ml_benchmarks")
    emb_runs = fetch_all("embedded_benchmarks")
    sim_runs = fetch_all("simulation_runs")
    vv_rows = fetch_all("vv_records")

    completed_count = len(ml_runs) + len(emb_runs) + len(sim_runs)
    pending_count = sum(1 for e in experiments if e["evidence_level"] == "Proposed") + sum(
        1 for v in vv_rows if v["validation_status"] in ("Proposed", "Simulated")
    )
    validated_count = sum(1 for v in vv_rows if v["validation_status"] == "Independently validated")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            render_metric_card(
                "Completed Executions",
                str(completed_count),
                f"{len(ml_runs)} ML • {len(emb_runs)} Perf • {len(sim_runs)} Sims",
                "#4A463F",
            ),
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            render_metric_card(
                "Pending Validation",
                str(pending_count),
                f"{validated_count} Independently validated",
                "#9E9381",
            ),
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            render_metric_card(
                "Registered Datasets",
                str(len(datasets)),
                f"{sum(1 for d in datasets if d['is_synthetic'])} synthetic • {sum(1 for d in datasets if not d['is_synthetic'])} public/CSV",
                "#7C7263",
            ),
            unsafe_allow_html=True,
        )
    with c4:
        latest_acc = f"{ml_runs[0]['accuracy']*100:.2f}%" if ml_runs else "No runs yet"
        latest_sub = f"{ml_runs[0]['model_name']}" if ml_runs else "Run ML Benchmark Lab"
        st.markdown(
            render_metric_card("Latest ML Benchmark", latest_acc, latest_sub, "#111111"),
            unsafe_allow_html=True,
        )

    st.markdown("---")

    col_left, col_right = st.columns([1.15, 1.0])
    with col_left:
        st.markdown("#### Research Modules & Progress")
        modules_df = pd.DataFrame(
            [
                {
                    "Module": "Independent ML Benchmark Lab",
                    "Executions": len(ml_runs),
                    "Primary Evidence": "Measured" if ml_runs else "Proposed",
                    "Status": "Operational" if ml_runs else "Ready to Run",
                },
                {
                    "Module": "Embedded Performance Lab (Host CPU)",
                    "Executions": len(emb_runs),
                    "Primary Evidence": "Measured" if emb_runs else "Proposed",
                    "Status": "Operational" if emb_runs else "Ready to Profile",
                },
                {
                    "Module": "Engineering Simulation Lab",
                    "Executions": len(sim_runs),
                    "Primary Evidence": "Simulated" if sim_runs else "Proposed",
                    "Status": "Operational" if sim_runs else "Ready to Simulate",
                },
                {
                    "Module": "Verification & Validation Centre",
                    "Executions": len(vv_rows),
                    "Primary Evidence": "Independently validated" if validated_count else "Simulated",
                    "Status": f"{validated_count} Validated",
                },
            ]
        )
        st.dataframe(modules_df, width="stretch", hide_index=True)

        st.markdown("#### Latest Experiment Results")
        if ml_runs or sim_runs:
            latest_rows = []
            for r in ml_runs[:4]:
                latest_rows.append(
                    {
                        "Code": r["experiment_code"],
                        "Module": "ML Benchmark",
                        "Summary": f"{r['model_name']} on {r['dataset_name']} — Acc {r['accuracy']*100:.2f}%, F1 {r['f1_w']*100:.2f}%",
                        "Evidence": r["evidence_level"],
                        "Timestamp": r["created_at"],
                    }
                )
            for s in sim_runs[:4]:
                latest_rows.append(
                    {
                        "Code": s["experiment_code"],
                        "Module": s["study_name"],
                        "Summary": f"Max Abs Error = {s['max_abs_error']:.5g}, RMSE = {s['rmse']:.5g}",
                        "Evidence": s["evidence_level"],
                        "Timestamp": s["created_at"],
                    }
                )
            st.dataframe(pd.DataFrame(latest_rows), width="stretch", hide_index=True)
        else:
            st.info("No executed ML or simulation runs recorded yet. Use the sidebar modules to run real experiments.")

    with col_right:
        st.markdown("#### Evidence Classification Standard")
        for lvl in EVIDENCE_LEVELS:
            st.markdown(
                f"{evidence_badge_html(lvl)} &nbsp; <span style='font-size:0.84rem;color:#111111;'>{EVIDENCE_DESCRIPTIONS[lvl]}</span>",
                unsafe_allow_html=True,
            )
        st.caption("Governance Rule: A 'Proposed' result is never automatically promoted to 'Independently validated'.")

        # Breakdown chart across stored evidence records
        counts_map = {lvl: 0 for lvl in EVIDENCE_LEVELS}
        for e in experiments:
            counts_map[e["evidence_level"]] = counts_map.get(e["evidence_level"], 0) + 1
        for r in ml_runs:
            counts_map[r["evidence_level"]] = counts_map.get(r["evidence_level"], 0) + 1
        for r in emb_runs:
            counts_map[r["evidence_level"]] = counts_map.get(r["evidence_level"], 0) + 1
        for s in sim_runs:
            counts_map[s["evidence_level"]] = counts_map.get(s["evidence_level"], 0) + 1
        for v in vv_rows:
            counts_map[v["validation_status"]] = counts_map.get(v["validation_status"], 0) + 1

        chart_df = pd.DataFrame({"Evidence Level": list(counts_map.keys()), "Records": list(counts_map.values())})
        fig = px.bar(
            chart_df,
            x="Evidence Level",
            y="Records",
            color="Evidence Level",
            color_discrete_map={
                "Proposed": "#C7BFB0",
                "Simulated": "#8E8577",
                "Measured": "#4A463F",
                "Independently validated": "#111111",
            },
            title="Stored Records by Evidence Classification",
        )
        fig.update_layout(
            template="plotly_white",
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FAF8F4",
            font=dict(color="#111111"),
            height=260,
            showlegend=False,
            margin=dict(l=20, r=20, t=40, b=20),
        )
        st.plotly_chart(fig, width="stretch")

    st.markdown("---")
    st.markdown("#### Experiment Registry (Create / Save / Delete / Export)")
    with st.expander("+ Add New Experiment Objective or Research Note", expanded=True):
        with st.form("new_experiment_form"):
            ec1, ec2, ec3 = st.columns(3)
            exp_code = ec1.text_input("Experiment Code", value=f"ADGM-EXP-{len(experiments)+1:03d}")
            exp_mod = ec2.selectbox("Module", ["Independent ML Benchmark", "Embedded Feasibility", "Engineering Simulation", "Signal Quality", "V&V"])
            exp_lvl = ec3.selectbox("Initial Evidence Level", ["Proposed", "Simulated", "Measured"])
            exp_title = st.text_input("Research Title", value="Controlled computational study")
            exp_notes = st.text_area("Parameters / Notes", value="Defined parameter envelope and reference criteria.")
            if st.form_submit_button("Save Experiment to SQLite"):
                save_experiment(exp_code, exp_mod, exp_title, exp_lvl, {"defined_by": "researcher"}, {"status": exp_lvl}, exp_notes)
                st.success(f"Saved {exp_code} as {exp_lvl}.")
                st.rerun()

    if experiments:
        exp_df = pd.DataFrame(experiments)[["id", "experiment_code", "module", "title", "evidence_level", "notes", "created_at"]]
        st.dataframe(exp_df, width="stretch", hide_index=True)
        del_id = st.selectbox("Delete experiment record by ID (optional)", [0] + [e["id"] for e in experiments])
        if del_id and st.button("Delete Selected Experiment"):
            delete_experiment(int(del_id))
            st.warning(f"Deleted experiment ID {del_id}.")
            st.rerun()
