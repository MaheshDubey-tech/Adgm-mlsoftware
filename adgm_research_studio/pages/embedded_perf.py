import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

from database.db import fetch_all, save_embedded_benchmark
from ml_benchmarks.profiler import get_host_hardware_info, profile_model_latency


def render_embedded_perf_page() -> None:
    st.subheader("C. Embedded Performance Lab (Local Host Proxy Profiler)")
    st.warning(
        "Hardware Attribution Notice: Measurements executed here run on your local host computer CPU "
        "(macOS Python runtime). They represent host proxy measurements only — NEVER claim STM32H7 or "
        "microcontroller performance without executing directly on target embedded hardware."
    )

    hw = get_host_hardware_info()
    with st.expander("Host Hardware Specifications (Measured via psutil & platform)", expanded=True):
        hc1, hc2, hc3, hc4 = st.columns(4)
        hc1.metric("Host Architecture", hw["machine"])
        hc2.metric("CPU Cores (Phys/Log)", f"{hw['physical_cores']} / {hw['logical_cores']}")
        hc3.metric("Total RAM", f"{hw['total_ram_gb']} GB")
        hc4.metric("Python Runtime", hw["python_version"])
        st.caption(f"Environment Classification: `{hw['environment_label']}` | OS: `{hw['os']}`")

    ml_models = fetch_all("ml_benchmarks")
    valid_models = [m for m in ml_models if Path(m["model_file_path"]).exists()]

    if not valid_models:
        st.info("No saved ML models found yet. Go to **Independent ML Benchmark Lab** and train at least one model first.")
        return

    model_options = {
        f"{m['experiment_code']} — {m['model_name']} ({m['dataset_name']})": m
        for m in valid_models
    }
    selected_label = st.selectbox("Select Saved Benign ML Model Artifact", list(model_options.keys()))
    chosen = model_options[selected_label]

    cc1, cc2, cc3 = st.columns([1.2, 1, 1])
    iterations = cc1.slider("Benchmark Iterations", min_value=50, max_value=1500, value=300, step=50)

    if "perf_stop_flag" not in st.session_state:
        st.session_state.perf_stop_flag = False

    start_btn = cc2.button("Start Benchmark", type="primary", width="stretch")
    stop_btn = cc3.button("Stop / Reset Flag", width="stretch")

    if stop_btn:
        st.session_state.perf_stop_flag = True
        st.warning("Stop signal recorded for active benchmark loop.")

    if start_btn:
        st.session_state.perf_stop_flag = False
        prog = st.progress(0, text="Warming up model & profiling CPU inference latency...")

        def _on_prog(done: int, total: int) -> None:
            prog.progress(done / max(1, total), text=f"Executing iteration {done}/{total}...")

        result = profile_model_latency(
            model_file_path=chosen["model_file_path"],
            iterations=iterations,
            stop_requested=lambda: st.session_state.perf_stop_flag,
            progress_callback=_on_prog,
        )
        prog.empty()

        save_embedded_benchmark(
            {
                "model_name": chosen["model_name"],
                "dataset_name": chosen["dataset_name"],
                "execution_environment": result["execution_environment"],
                "iterations": result["iterations_completed"],
                "mean_latency_ms": result["mean_latency_ms"],
                "median_latency_ms": result["median_latency_ms"],
                "p95_latency_ms": result["p95_latency_ms"],
                "throughput_sps": result["throughput_sps"],
                "cv_percent": result["cv_percent"],
                "process_memory_mb": result["process_memory_mb"],
                "model_size_kb": result["model_size_kb"],
                "hardware_info": result["hardware_info"],
                "evidence_level": "Measured",
            }
        )

        st.success(f"Completed {result['iterations_completed']} iterations on Host CPU [Evidence: Measured].")

        k1, k2, k3, k4, k5, k6 = st.columns(6)
        k1.metric("Median Latency", f"{result['median_latency_ms']:.3f} ms")
        k2.metric("P95 Latency", f"{result['p95_latency_ms']:.3f} ms")
        k3.metric("Throughput", f"{result['throughput_sps']:.0f} /s")
        k4.metric("Consistency (CV)", f"{result['cv_percent']:.1f}%")
        k5.metric("Process RSS Mem", f"{result['process_memory_mb']:.1f} MB")
        k6.metric("Artifact Size", f"{result['model_size_kb']:.1f} KB")

        lat_df = pd.DataFrame(
            {"Iteration": range(1, len(result["latencies_ms"]) + 1), "Latency (ms)": result["latencies_ms"]}
        )
        lc1, lc2 = st.columns(2)
        with lc1:
            fig_trace = px.line(lat_df, x="Iteration", y="Latency (ms)", title="Per-Iteration Host CPU Latency Trace")
            fig_trace.update_layout(template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FAF8F4", height=300)
            st.plotly_chart(fig_trace, width="stretch")
        with lc2:
            fig_hist = px.histogram(lat_df, x="Latency (ms)", nbins=25, title="Latency Distribution")
            fig_hist.update_layout(template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FAF8F4", height=300)
            st.plotly_chart(fig_hist, width="stretch")

    st.markdown("---")
    st.markdown("#### Benchmark History & Model Comparison")
    hist = fetch_all("embedded_benchmarks")
    if hist:
        hdf = pd.DataFrame(hist)[
            [
                "id",
                "model_name",
                "dataset_name",
                "execution_environment",
                "iterations",
                "median_latency_ms",
                "p95_latency_ms",
                "throughput_sps",
                "cv_percent",
                "process_memory_mb",
                "model_size_kb",
                "evidence_level",
                "created_at",
            ]
        ]
        st.dataframe(hdf, width="stretch", hide_index=True)

        col_chart, col_exp = st.columns([1.8, 0.8])
        with col_chart:
            fig_cmp = px.bar(
                hdf.head(10),
                x="model_name",
                y=["median_latency_ms", "p95_latency_ms"],
                barmode="group",
                title="Host CPU Latency Comparison (Median vs P95 ms)",
            )
            fig_cmp.update_layout(template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FAF8F4", height=290)
            st.plotly_chart(fig_cmp, width="stretch")
        with col_exp:
            csv_bytes = hdf.to_csv(index=False).encode("utf-8")
            st.download_button(
                "Export Benchmark History (CSV)",
                data=csv_bytes,
                file_name="adgm_host_cpu_latency_benchmarks.csv",
                mime="text/csv",
                width="stretch",
            )
    else:
        st.info("Run a benchmark above to record local host CPU latency metrics.")
