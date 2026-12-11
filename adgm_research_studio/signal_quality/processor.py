from typing import Any, Dict
import numpy as np
from scipy.signal import butter, filtfilt, savgol_filter


WAVEFORM_TYPES = [
    "Multi-Tone Sinusoid",
    "Linear Frequency Chirp",
    "Damped Structural Oscillation",
    "Harmonic Composite Wave",
]

FILTER_TYPES = [
    "Butterworth Low-Pass",
    "Savitzky-Golay Polynomial",
    "Moving Average",
]


def _compute_snr_db(clean: np.ndarray, test: np.ndarray) -> float:
    signal_power = float(np.mean(clean ** 2))
    noise_power = float(np.mean((test - clean) ** 2))
    if noise_power <= 1e-15:
        return 100.0
    return float(10.0 * np.log10(max(1e-15, signal_power) / noise_power))


def run_signal_quality_experiment(
    waveform_type: str = "Multi-Tone Sinusoid",
    sample_rate_hz: float = 1000.0,
    duration_s: float = 1.0,
    base_freq_hz: float = 12.0,
    target_snr_db: float = 12.0,
    filter_type: str = "Butterworth Low-Pass",
    cutoff_hz: float = 45.0,
    window_len: int = 15,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Generate benign synthetic time-series signal, inject Gaussian noise at target SNR,
    apply digital reconstruction filter, and compute spectral & quality metrics.
    """
    rng = np.random.default_rng(seed)
    n_samples = max(64, int(round(sample_rate_hz * duration_s)))
    t = np.linspace(0.0, duration_s, n_samples, endpoint=False)

    if waveform_type == "Multi-Tone Sinusoid":
        clean = np.sin(2.0 * np.pi * base_freq_hz * t) + 0.45 * np.sin(2.0 * np.pi * (2.3 * base_freq_hz) * t)
    elif waveform_type == "Linear Frequency Chirp":
        f1 = base_freq_hz * 2.5
        phase = 2.0 * np.pi * (base_freq_hz * t + 0.5 * ((f1 - base_freq_hz) / max(1e-6, duration_s)) * (t ** 2))
        clean = np.sin(phase)
    elif waveform_type == "Damped Structural Oscillation":
        clean = np.exp(-2.8 * t) * np.sin(2.0 * np.pi * base_freq_hz * t)
    else:
        clean = (
            np.sin(2.0 * np.pi * base_freq_hz * t)
            + (1.0 / 3.0) * np.sin(2.0 * np.pi * 3.0 * base_freq_hz * t)
            + (1.0 / 5.0) * np.sin(2.0 * np.pi * 5.0 * base_freq_hz * t)
        )

    # Calibrated Gaussian white noise to achieve target_snr_db
    sig_power = float(np.mean(clean ** 2))
    noise_std = np.sqrt(sig_power / (10.0 ** (target_snr_db / 10.0)))
    noise = rng.normal(0.0, noise_std, size=n_samples)
    noisy = clean + noise

    # Apply chosen filter
    nyquist = 0.5 * sample_rate_hz
    if filter_type == "Butterworth Low-Pass":
        norm_cut = float(np.clip(cutoff_hz / nyquist, 0.01, 0.95))
        b, a = butter(N=4, Wn=norm_cut, btype="low", analog=False)
        reconstructed = filtfilt(b, a, noisy)
    elif filter_type == "Savitzky-Golay Polynomial":
        win = int(window_len)
        if win % 2 == 0:
            win += 1
        win = max(5, min(win, n_samples - 2 if n_samples % 2 == 1 else n_samples - 3))
        reconstructed = savgol_filter(noisy, window_length=win, polyorder=3)
    else:
        win = max(3, int(window_len))
        kernel = np.ones(win) / float(win)
        reconstructed = np.convolve(noisy, kernel, mode="same")

    # Frequency spectra (one-sided FFT in dB)
    freqs = np.fft.rfftfreq(n_samples, d=1.0 / sample_rate_hz)
    fft_clean = 20.0 * np.log10(np.abs(np.fft.rfft(clean)) / n_samples + 1e-9)
    fft_noisy = 20.0 * np.log10(np.abs(np.fft.rfft(noisy)) / n_samples + 1e-9)
    fft_filt = 20.0 * np.log10(np.abs(np.fft.rfft(reconstructed)) / n_samples + 1e-9)

    snr_in = _compute_snr_db(clean, noisy)
    snr_out = _compute_snr_db(clean, reconstructed)
    snr_gain = snr_out - snr_in
    rmse_noisy = float(np.sqrt(np.mean((noisy - clean) ** 2)))
    rmse_reconstructed = float(np.sqrt(np.mean((reconstructed - clean) ** 2)))
    corr_noisy = float(np.corrcoef(clean, noisy)[0, 1])
    corr_reconstructed = float(np.corrcoef(clean, reconstructed)[0, 1])

    return {
        "t_s": t,
        "clean": clean,
        "noisy": noisy,
        "reconstructed": reconstructed,
        "freqs_hz": freqs,
        "fft_clean_db": fft_clean,
        "fft_noisy_db": fft_noisy,
        "fft_filtered_db": fft_filt,
        "metrics": {
            "snr_input_db": round(snr_in, 3),
            "snr_output_db": round(snr_out, 3),
            "snr_improvement_db": round(snr_gain, 3),
            "rmse_noisy": round(rmse_noisy, 5),
            "rmse_reconstructed": round(rmse_reconstructed, 5),
            "correlation_noisy": round(corr_noisy, 4),
            "correlation_reconstructed": round(corr_reconstructed, 4),
        },
    }
