import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.config import EVIDENCE_LEVELS
from database.db import delete_vv_record, fetch_all, upsert_vv_record
from validation.engine import cantilever_sensitivity_and_uncertainty, heat_sensitivity_analysis


def render_validation_centre_page() -> None:
    st.subheader("F. Verification and Validation (V&V) Centre")
    st.caption(
        "Evidence-based engineering V&V registry with analytical vs. numerical comparisons, "
        "sensitivity sweeps, Monte Carlo uncertainty quantification, and external reference comparisons."
    )

    tab_reg, tab_sens, tab_ref = st.tabs(
        ["V&V Experiment Registry & Error Distribution", "Sensitivity & Uncertainty Analysis", "Independent Reference Comparison"]
    )

    # ---------------- TAB 1: V&V REGISTRY ----------------
    with tab_reg:
        with st.expander("Log or Update Verification & Validation Record", expanded=False):
            with st.form("vv_form"):
                v1, v2, v3 = st.columns(3)
                exp_id = v1.text_input("Experiment ID", value="VV-STUDY-001")
                status = v2.selectbox(
                    "Validation Status (Manual Evidence Selection)",
                    EVIDENCE_LEVELS,
                    index=1,
                    help="Proposed results cannot be auto-promoted; select Independently validated only when compared against external reference data.",
                )
                ref_src = v3.text_input("Dataset or Reference Source", value="Euler-Bernoulli Closed-Form Theory")

                obj = st.text_input("Research Objective", value="Verify numerical solver accuracy across nominal load cases")
                model_eq = st.text_input("Mathematical Model", value="EI * d²y/dx² = M(x)")
                inp = st.text_input("Input Parameters", value="L=1.2m, E=68.9GPa, P=250N")

                r1, r2, r3, r4 = st.columns(4)
                exp_val = r1.text_input("Expected Result", value="15.320 mm")
                act_val = r2.text_input("Actual Result", value="15.318 mm")
                abs_err = r3.number_input("Absolute Error", value=0.002, format="%.6f")
                rel_err = r4.number_input("Relative Error (%)", value=0.013, format="%.5f")

                unc = st.text_input("Uncertainty Estimate", value="±0.05 mm (discretization + 2% load tolerance)")
                lim = st.text_area("Limitations", value="Linear-elastic small-deflection regime only.")

                if st.form_submit_button("Save V&V Record"):
                    upsert_vv_record(
                        {
                            "experiment_id": exp_id,
                            "research_objective": obj,
                            "mathematical_model": model_eq,
                            "input_parameters": inp,
                            "reference_source": ref_src,
                            "expected_result": exp_val,
                            "actual_result": act_val,
                            "absolute_error": abs_err,
                            "relative_error_pct": rel_err,
                            "uncertainty": unc,
                            "validation_status": status,
                            "limitations": lim,
                        }
                    )
                    st.success(f"Saved V&V record {exp_id} [{status}].")
                    st.rerun()

        vv_rows = fetch_all("vv_records")
        if vv_rows:
            vv_df = pd.DataFrame(vv_rows)[
                [
                    "experiment_id",
                    "research_objective",
                    "mathematical_model",
                    "reference_source",
                    "expected_result",
                    "actual_result",
                    "absolute_error",
                    "relative_error_pct",
                    "uncertainty",
                    "validation_status",
                    "limitations",
                ]
            ]
            st.dataframe(vv_df, width="stretch", hide_index=True)

            err_df = vv_df.dropna(subset=["relative_error_pct"])
            if not err_df.empty:
                fig_err = px.bar(
                    err_df,
                    x="experiment_id",
                    y="relative_error_pct",
                    color="validation_status",
                    title="Relative Error Distribution Across Logged V&V Records (%)",
                )
                fig_err.update_layout(template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FAF8F4", height=300)
                st.plotly_chart(fig_err, width="stretch")

            del_code = st.selectbox("Remove V&V record by Experiment ID (optional)", [""] + [r["experiment_id"] for r in vv_rows])
            if del_code and st.button("Delete V&V Record"):
                delete_vv_record(del_code)
                st.warning(f"Deleted {del_code}.")
                st.rerun()
        else:
            st.info("No V&V records yet. Save a simulation run from Engineering Simulation Lab or add one above.")

    # ---------------- TAB 2: SENSITIVITY & UNCERTAINTY ----------------
    with tab_sens:
        st.markdown("#### Cantilever Beam Sensitivity Sweep & Monte Carlo Uncertainty Quantification")
        s1, s2, s3, s4, s5 = st.columns(5)
        L = s1.number_input("Nominal L (m)", 0.2, 5.0, 1.2, 0.1)
        E_gpa = s2.number_input("Nominal E (GPa)", 10.0, 300.0, 68.9, 1.0)
        P_n = s3.number_input("Nominal Tip Load P (N)", 10.0, 5000.0, 250.0, 10.0)
        e_unc = s4.slider("Modulus Uncertainty (%)", 0.5, 10.0, 3.0, 0.5)
        p_unc = s5.slider("Load Uncertainty (%)", 0.5, 10.0, 2.5, 0.5)

        uq = cantilever_sensitivity_and_uncertainty(
            length_m=L,
            youngs_modulus_gpa=E_gpa,
            width_m=0.05,
            height_m=0.03,
            tip_load_n=P_n,
            modulus_uncertainty_pct=e_unc,
            load_uncertainty_pct=p_unc,
        )

        u1, u2, u3 = st.columns(3)
        u1.metric("Monte Carlo Mean Tip Deflection", f"{uq['mc_mean_mm']:.3f} mm")
        u2.metric("Uncertainty Std Dev (1σ)", f"±{uq['mc_std_mm']:.3f} mm")
        u3.metric("95% Confidence Interval", f"[{uq['mc_ci95_low_mm']:.2f}, {uq['mc_ci95_high_mm']:.2f}] mm")

        g1, g2 = st.columns(2)
        with g1:
            fig_sw = go.Figure()
            fig_sw.add_trace(go.Scatter(x=uq["lengths_m"], y=uq["sweep_analytical_mm"], name="Analytical", line=dict(color="#111111", width=3)))
            fig_sw.add_trace(go.Scatter(x=uq["lengths_m"], y=uq["sweep_numerical_mm"], name="Finite-Difference", mode="lines+markers", line=dict(color="#7C7263", dash="dash")))
            fig_sw.update_layout(
                title="Sensitivity Sweep: Tip Deflection vs Beam Length L",
                xaxis_title="Beam Length L (m)",
                yaxis_title="Tip Deflection (mm)",
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FAF8F4",
                height=320,
            )
            st.plotly_chart(fig_sw, width="stretch")
        with g2:
            fig_mc = px.histogram(
                x=uq["mc_samples_mm"],
                nbins=28,
                title="Monte Carlo Uncertainty Distribution (Tip Deflection mm)",
                labels={"x": "Tip Deflection (mm)"},
            )
            fig_mc.update_layout(template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FAF8F4", height=320)
            st.plotly_chart(fig_mc, width="stretch")

        st.markdown("#### 1D Heat Conduction Thermal Diffusivity Sensitivity")
        h_sens = heat_sensitivity_analysis(0.4, 68.9, 25.0, 160.0, 35.0, 120.0)
        fig_hs = px.line(
            x=h_sens["alphas_mm2_s"],
            y=h_sens["midpoint_temps_c"],
            markers=True,
            title="Midpoint Temperature at t=120s vs Thermal Diffusivity α (mm²/s)",
            labels={"x": "Thermal Diffusivity α (mm²/s)", "y": "Midpoint Temperature (°C)"},
        )
        fig_hs.update_layout(template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FAF8F4", height=280)
        st.plotly_chart(fig_hs, width="stretch")

    # ---------------- TAB 3: INDEPENDENT REFERENCE COMPARISON ----------------
    with tab_ref:
        st.markdown("#### Compare Computational Outputs Against Independent Reference Data")
        st.caption(
            "Enter or paste independent benchmark measurements (e.g., laboratory dial-gauge beam deflection readings) "
            "to compute genuine error metrics before manually promoting status to 'Independently validated'."
        )
        sample_ref = pd.DataFrame(
            {
                "x_position_m": [0.3, 0.6, 0.9, 1.2],
                "model_predicted_mm": [1.45, 5.18, 10.65, 17.42],
                "independent_reference_mm": [1.42, 5.10, 10.52, 17.25],
            }
        )
        edited = st.data_editor(sample_ref, num_rows="dynamic", width="stretch")
        if not edited.empty and {"model_predicted_mm", "independent_reference_mm"}.issubset(edited.columns):
            diff = (edited["model_predicted_mm"] - edited["independent_reference_mm"]).abs()
            rmse_ref = float((diff ** 2).mean() ** 0.5)
            max_err_ref = float(diff.max())
            rc1, rc2 = st.columns(2)
            rc1.metric("Reference Comparison Max Error", f"{max_err_ref:.4f} mm")
            rc2.metric("Reference Comparison RMSE", f"{rmse_ref:.4f} mm")

            fig_cmp = go.Figure()
            fig_cmp.add_trace(go.Scatter(x=edited["x_position_m"], y=edited["independent_reference_mm"], mode="markers+lines", name="Independent Reference", line=dict(color="#111111")))
            fig_cmp.add_trace(go.Scatter(x=edited["x_position_m"], y=edited["model_predicted_mm"], mode="markers+lines", name="Computational Model", line=dict(color="#7C7263", dash="dash")))
            fig_cmp.update_layout(
                title="Computational Model vs Independent Reference Readings",
                xaxis_title="Position (m)",
                yaxis_title="Deflection (mm)",
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FAF8F4",
                height=300,
            )
            st.plotly_chart(fig_cmp, width="stretch")
