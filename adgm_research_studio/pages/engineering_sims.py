import time
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from database.db import save_simulation_run, upsert_vv_record
from simulations.cantilever_beam import MATERIALS_E_GPA, simulate_cantilever_beam
from simulations.heat_conduction import THERMAL_MATERIALS, simulate_heat_conduction_1d


def render_engineering_sims_page() -> None:
    st.subheader("D. Engineering Simulation Lab")
    st.caption(
        "Reproducible non-weaponized physics and numerical analysis studies comparing finite-difference "
        "solvers against exact analytical engineering solutions."
    )

    tab1, tab2 = st.tabs(["Study 1: Cantilever Beam Deflection", "Study 2: 1D Transient Heat Conduction"])

    # ---------------- STUDY 1: CANTILEVER BEAM ----------------
    with tab1:
        c_in, c_eq = st.columns([1.1, 1.0])
        with c_in:
            mat_name = st.selectbox("Material Preset", list(MATERIALS_E_GPA.keys()))
            b1, b2, b3 = st.columns(3)
            length_m = b1.number_input("Beam Length L (m)", min_value=0.1, max_value=10.0, value=1.2, step=0.1)
            width_m = b2.number_input("Section Width b (m)", min_value=0.005, max_value=1.0, value=0.05, step=0.005, format="%.3f")
            height_m = b3.number_input("Section Height h (m)", min_value=0.005, max_value=1.0, value=0.03, step=0.005, format="%.3f")

            b4, b5, b6 = st.columns(3)
            e_gpa = b4.number_input("Young's Modulus E (GPa)", min_value=1.0, max_value=500.0, value=MATERIALS_E_GPA[mat_name], step=1.0)
            tip_load = b5.number_input("Tip Point Load P (N)", min_value=0.0, max_value=50000.0, value=250.0, step=25.0)
            dist_load = b6.number_input("Uniform Load w (N/m)", min_value=0.0, max_value=10000.0, value=40.0, step=10.0)

            num_nodes = st.slider("Finite-Difference Spatial Nodes (N)", min_value=21, max_value=201, value=61, step=10)

        res1 = simulate_cantilever_beam(
            length_m=length_m,
            youngs_modulus_gpa=e_gpa,
            width_m=width_m,
            height_m=height_m,
            tip_load_n=tip_load,
            distributed_load_n_m=dist_load,
            num_nodes=num_nodes,
        )

        with c_eq:
            st.markdown("**Governing Equations & Units**")
            for eq in res1["equations"]:
                st.code(eq, language="text")
            st.markdown("**Modeling Assumptions**")
            for a in res1["assumptions"]:
                st.markdown(f"- {a}")

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Tip Deflection (Analytical)", f"{res1['tip_deflection_analytical_mm']:.4f} mm")
        m2.metric("Tip Deflection (Numerical)", f"{res1['tip_deflection_numerical_mm']:.4f} mm")
        m3.metric("Max Absolute Error", f"{res1['max_abs_error_mm']:.5f} mm")
        m4.metric("Numerical RMSE", f"{res1['rmse_mm']:.5f} mm")
        m5.metric("Root Bending Stress", f"{res1['max_bending_stress_mpa']:.2f} MPa")

        p1, p2 = st.columns(2)
        with p1:
            fig_def = go.Figure()
            fig_def.add_trace(go.Scatter(x=res1["x_m"], y=-res1["deflection_analytical_mm"], name="Analytical Euler-Bernoulli", line=dict(color="#111111", width=3)))
            fig_def.add_trace(go.Scatter(x=res1["x_m"], y=-res1["deflection_numerical_mm"], name="Finite-Difference Solver", mode="lines+markers", line=dict(color="#7C7263", dash="dash"), marker=dict(size=4)))
            fig_def.update_layout(
                title="Cantilever Deflection Profile (mm)",
                xaxis_title="Position along beam x (m)",
                yaxis_title="Vertical Displacement (mm)",
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FAF8F4",
                height=340,
            )
            st.plotly_chart(fig_def, width="stretch")
        with p2:
            fig_err = go.Figure()
            fig_err.add_trace(go.Scatter(x=res1["x_m"], y=res1["abs_error_mm"], name="|Numerical - Analytical|", fill="tozeroy", line=dict(color="#9E9381")))
            fig_err.update_layout(
                title="Spatial Discretization Error |Δy(x)| (mm)",
                xaxis_title="Position x (m)",
                yaxis_title="Absolute Error (mm)",
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FAF8F4",
                height=340,
            )
            st.plotly_chart(fig_err, width="stretch")

        if st.button("Save Beam Simulation & Log to V&V Centre"):
            code = f"SIM-BEAM-{int(time.time()) % 100000}"
            save_simulation_run(
                {
                    "study_name": "Cantilever Beam Deflection",
                    "experiment_code": code,
                    "parameters": {"L_m": length_m, "E_GPa": e_gpa, "P_N": tip_load, "w_N_m": dist_load, "nodes": num_nodes},
                    "max_abs_error": res1["max_abs_error_mm"],
                    "rmse": res1["rmse_mm"],
                    "summary": {"tip_analytical_mm": res1["tip_deflection_analytical_mm"], "tip_numerical_mm": res1["tip_deflection_numerical_mm"]},
                    "evidence_level": "Simulated",
                }
            )
            upsert_vv_record(
                {
                    "experiment_id": code,
                    "research_objective": "Verify finite-difference cantilever deflection against Euler-Bernoulli theory",
                    "mathematical_model": "EI * y''(x) = M(x)",
                    "input_parameters": f"L={length_m}m, E={e_gpa}GPa, P={tip_load}N, w={dist_load}N/m, N={num_nodes}",
                    "reference_source": "Closed-form Euler-Bernoulli analytical equation",
                    "expected_result": f"{res1['tip_deflection_analytical_mm']:.4f} mm",
                    "actual_result": f"{res1['tip_deflection_numerical_mm']:.4f} mm",
                    "absolute_error": res1["max_abs_error_mm"],
                    "relative_error_pct": res1["rel_tip_error_pct"],
                    "uncertainty": "Discretization O(dx^2)",
                    "validation_status": "Simulated",
                    "limitations": "Assumes small linear-elastic deflections without shear deformation.",
                }
            )
            st.success(f"Logged {code} to Simulation History & Verification/Validation Centre [Evidence: Simulated].")

    # ---------------- STUDY 2: 1D TRANSIENT HEAT CONDUCTION ----------------
    with tab2:
        hc_in, hc_eq = st.columns([1.15, 1.0])
        with hc_in:
            t_mat = st.selectbox("Thermal Material Preset", list(THERMAL_MATERIALS.keys()))
            h1, h2, h3 = st.columns(3)
            rod_len = h1.number_input("Rod Length L (m)", min_value=0.05, max_value=2.0, value=0.4, step=0.05)
            alpha_mm2 = h2.number_input("Thermal Diffusivity α (mm²/s)", min_value=1.0, max_value=300.0, value=THERMAL_MATERIALS[t_mat]["alpha_mm2_s"], step=1.0)
            duration_s = h3.number_input("Simulation Time (s)", min_value=5.0, max_value=1200.0, value=120.0, step=10.0)

            h4, h5, h6 = st.columns(3)
            t_init = h4.number_input("Initial Temp T₀ (°C)", min_value=-50.0, max_value=500.0, value=25.0, step=5.0)
            t_left = h5.number_input("Left BC T(0,t) (°C)", min_value=-50.0, max_value=800.0, value=160.0, step=10.0)
            t_right = h6.number_input("Right BC T(L,t) (°C)", min_value=-50.0, max_value=800.0, value=35.0, step=5.0)

            h7, h8, h9 = st.columns(3)
            nx = h7.slider("Spatial Nodes (nx)", 21, 101, 51, 10)
            nt = h8.slider("Time Steps (nt)", 20, 400, 120, 20)
            scheme = h9.selectbox("Numerical Scheme", ["Crank-Nicolson (Implicit)", "Explicit FTCS"])

        res2 = simulate_heat_conduction_1d(
            length_m=rod_len,
            alpha_mm2_s=alpha_mm2,
            t_init_c=t_init,
            t_left_c=t_left,
            t_right_c=t_right,
            total_time_s=duration_s,
            nx=nx,
            nt=nt,
            scheme=scheme,
        )

        with hc_eq:
            st.markdown("**Governing PDE & Stability Criterion**")
            for eq in res2["equations"]:
                st.code(eq, language="text")
            if res2["stability_ok"]:
                st.success(res2["stability_note"])
            else:
                st.error(res2["stability_note"])

        hm1, hm2, hm3, hm4 = st.columns(4)
        hm1.metric("Fourier Number (Fo)", f"{res2['fourier_number']:.4f}")
        hm2.metric("Final Midpoint Temp", f"{res2['final_midpoint_temp_c']:.2f} °C")
        hm3.metric("Max Abs Error (Final)", f"{res2['max_abs_error_c']:.4f} °C")
        hm4.metric("Final Profile RMSE", f"{res2['rmse_c']:.4f} °C")

        hp1, hp2 = st.columns(2)
        with hp1:
            fig_sp = go.Figure()
            fig_sp.add_trace(go.Scatter(x=res2["x_m"], y=res2["T_final_analytical_c"], name="Analytical Fourier Series", line=dict(color="#111111", width=3)))
            fig_sp.add_trace(go.Scatter(x=res2["x_m"], y=res2["T_final_numerical_c"], name=f"Numerical ({scheme.split()[0]})", mode="lines+markers", line=dict(color="#7C7263", dash="dash"), marker=dict(size=4)))
            fig_sp.update_layout(
                title=f"Final Temperature Profile at t = {duration_s:.0f} s",
                xaxis_title="Position x (m)",
                yaxis_title="Temperature (°C)",
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FAF8F4",
                height=340,
            )
            st.plotly_chart(fig_sp, width="stretch")
        with hp2:
            fig_time = go.Figure()
            fig_time.add_trace(go.Scatter(x=res2["t_grid_s"], y=res2["T_history_c"][:, res2["q1_idx"]], name="x = 0.25L (Num)", line=dict(color="#7C7263")))
            fig_time.add_trace(go.Scatter(x=res2["t_grid_s"], y=res2["T_history_c"][:, res2["mid_idx"]], name="x = 0.50L (Num)", line=dict(color="#4A463F", width=2.5)))
            fig_time.add_trace(go.Scatter(x=res2["t_grid_s"], y=res2["mid_analytical_t_c"], name="x = 0.50L (Analytical)", line=dict(color="#9E9381", dash="dot")))
            fig_time.add_trace(go.Scatter(x=res2["t_grid_s"], y=res2["T_history_c"][:, res2["q3_idx"]], name="x = 0.75L (Num)", line=dict(color="#B8AFA0")))
            fig_time.update_layout(
                title="Temperature vs Time at Probe Locations",
                xaxis_title="Time t (s)",
                yaxis_title="Temperature (°C)",
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FAF8F4",
                height=340,
            )
            st.plotly_chart(fig_time, width="stretch")

        if st.button("Save Heat Conduction Run & Log to V&V Centre"):
            code = f"SIM-HEAT-{int(time.time()) % 100000}"
            save_simulation_run(
                {
                    "study_name": "1D Transient Heat Conduction",
                    "experiment_code": code,
                    "parameters": {"L_m": rod_len, "alpha_mm2_s": alpha_mm2, "t_s": duration_s, "scheme": scheme, "Fo": res2["fourier_number"]},
                    "max_abs_error": res2["max_abs_error_c"],
                    "rmse": res2["rmse_c"],
                    "summary": {"final_midpoint_c": res2["final_midpoint_temp_c"], "stability_ok": res2["stability_ok"]},
                    "evidence_level": "Simulated",
                }
            )
            ref_mid = float(res2["mid_analytical_t_c"][-1])
            rel_err = (abs(res2["final_midpoint_temp_c"] - ref_mid) / max(1e-9, abs(ref_mid))) * 100.0
            upsert_vv_record(
                {
                    "experiment_id": code,
                    "research_objective": "Validate 1D transient thermal diffusion PDE solver against Fourier series",
                    "mathematical_model": "dT/dt = alpha * d²T/dx²",
                    "input_parameters": f"L={rod_len}m, alpha={alpha_mm2}mm²/s, T0={t_init}C, TL={t_left}C, TR={t_right}C, {scheme}",
                    "reference_source": "60-term Fourier sine series analytical solution",
                    "expected_result": f"{ref_mid:.3f} C (midpoint)",
                    "actual_result": f"{res2['final_midpoint_temp_c']:.3f} C (midpoint)",
                    "absolute_error": res2["max_abs_error_c"],
                    "relative_error_pct": round(rel_err, 5),
                    "uncertainty": f"Fo={res2['fourier_number']:.4f}",
                    "validation_status": "Simulated",
                    "limitations": "Assumes 1D insulated lateral surface and constant thermal diffusivity.",
                }
            )
            st.success(f"Logged {code} to Simulation History & Verification/Validation Centre [Evidence: Simulated].")
