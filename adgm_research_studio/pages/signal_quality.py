import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from signal_quality.processor import FILTER_TYPES, WAVEFORM_TYPES, run_signal_quality_experiment


def render_signal_quality_page() -> None:
    st.subheader("E. Signal Quality Research Laboratory")
    st.info(
        "General Signal-Processing Scope: Evaluates synthetic waveform reconstruction, Gaussian noise "
        "robustness, and spectral filtering. Does NOT implement radar target detection, tracking, or guidance."
    )

    c1, c2, c3, c4 = st.columns(4)
    waveform = c1.selectbox("Benign Test Waveform", WAVEFORM_TYPES)
    filter_type = c2.selectbox("Reconstruction Filter", FILTER_TYPES)
    target_snr = c3.slider("Injected Noise SNR (dB)", min_value=-5.0, max_value=35.0, value=12.0, step=1.0)
    base_freq = c4.slider("Base Frequency (Hz)", min_value=2.0, max_value=60.0, value=14.0, step=1.0)

    p1, p2, p3 = st.columns(3)
    sample_rate = p1.number_input("Sample Rate (Hz)", min_value=200.0, max_value=5000.0, value=1000.0, step=100.0)
    cutoff_hz = p2.slider("Butterworth Cutoff (Hz)", min_value=5.0, max_value=250.0, value=45.0, step=5.0)
    window_len = p3.slider("Smoothing Window (samples)", min_value=5, max_value=51, value=15, step=2)

    out = run_signal_quality_experiment(
        waveform_type=waveform,
        sample_rate_hz=sample_rate,
        duration_s=1.0,
        base_freq_hz=base_freq,
        target_snr_db=target_snr,
        filter_type=filter_type,
        cutoff_hz=cutoff_hz,
        window_len=window_len,
    )
    m = out["metrics"]

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Input SNR", f"{m['snr_input_db']:.2f} dB")
    k2.metric("Reconstructed SNR", f"{m['snr_output_db']:.2f} dB")
    k3.metric("SNR Gain (ΔSNR)", f"{m['snr_improvement_db']:+.2f} dB")
    k4.metric("Reconstructed RMSE", f"{m['rmse_reconstructed']:.4f}")
    k5.metric("Correlation (r)", f"{m['correlation_reconstructed']:.4f}")

    # Time-domain & Frequency-domain visualizations
    g1, g2 = st.columns(2)
    with g1:
        fig_t = go.Figure()
        fig_t.add_trace(go.Scatter(x=out["t_s"], y=out["noisy"], name="Noisy Signal", line=dict(color="#475569", width=1)))
        fig_t.add_trace(go.Scatter(x=out["t_s"], y=out["clean"], name="Clean Reference", line=dict(color="#111111", width=2)))
        fig_t.add_trace(go.Scatter(x=out["t_s"], y=out["reconstructed"], name="Filtered Reconstruction", line=dict(color="#7C7263", width=2)))
        fig_t.update_layout(
            title="Time-Domain Signal Comparison",
            xaxis_title="Time (s)",
            yaxis_title="Amplitude",
            template="plotly_white",
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FAF8F4",
            height=340,
        )
        st.plotly_chart(fig_t, width="stretch")

    with g2:
        max_f_idx = out["freqs_hz"] <= min(250.0, sample_rate * 0.5)
        fig_f = go.Figure()
        fig_f.add_trace(go.Scatter(x=out["freqs_hz"][max_f_idx], y=out["fft_noisy_db"][max_f_idx], name="Noisy Spectrum", line=dict(color="#64748B", width=1)))
        fig_f.add_trace(go.Scatter(x=out["freqs_hz"][max_f_idx], y=out["fft_clean_db"][max_f_idx], name="Clean Spectrum", line=dict(color="#111111", width=2)))
        fig_f.add_trace(go.Scatter(x=out["freqs_hz"][max_f_idx], y=out["fft_filtered_db"][max_f_idx], name="Filtered Spectrum", line=dict(color="#4A463F", width=2)))
        fig_f.update_layout(
            title="Frequency Spectrum Visualization (FFT dB)",
            xaxis_title="Frequency (Hz)",
            yaxis_title="Magnitude (dB)",
            template="plotly_white",
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FAF8F4",
            height=340,
        )
        st.plotly_chart(fig_f, width="stretch")

    # Multi-filter side-by-side comparison table
    st.markdown("#### Multi-Filter Quantitative Benchmark (Same Noisy Input)")
    comp_rows = []
    for f_name in FILTER_TYPES:
        r = run_signal_quality_experiment(
            waveform_type=waveform,
            sample_rate_hz=sample_rate,
            duration_s=1.0,
            base_freq_hz=base_freq,
            target_snr_db=target_snr,
            filter_type=f_name,
            cutoff_hz=cutoff_hz,
            window_len=window_len,
        )["metrics"]
        comp_rows.append(
            {
                "Filter": f_name,
                "Input SNR (dB)": r["snr_input_db"],
                "Output SNR (dB)": r["snr_output_db"],
                "ΔSNR Gain (dB)": r["snr_improvement_db"],
                "RMSE (Noisy -> Filtered)": f"{r['rmse_noisy']:.4f} -> {r['rmse_reconstructed']:.4f}",
                "Pearson r": r["correlation_reconstructed"],
            }
        )
    st.dataframe(pd.DataFrame(comp_rows), width="stretch", hide_index=True)
