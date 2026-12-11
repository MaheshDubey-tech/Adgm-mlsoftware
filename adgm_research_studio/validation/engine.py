from typing import Any, Dict
import numpy as np

from simulations.cantilever_beam import simulate_cantilever_beam
from simulations.heat_conduction import simulate_heat_conduction_1d


def cantilever_sensitivity_and_uncertainty(
    length_m: float,
    youngs_modulus_gpa: float,
    width_m: float,
    height_m: float,
    tip_load_n: float,
    modulus_uncertainty_pct: float = 3.0,
    load_uncertainty_pct: float = 2.0,
    n_mc: int = 250,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Run sensitivity sweep over beam length and Monte Carlo uncertainty propagation
    for cantilever tip deflection validation.
    """
    rng = np.random.default_rng(seed)

    # 1. One-at-a-time sensitivity sweep over beam length (0.7x to 1.3x)
    lengths = np.linspace(length_m * 0.7, length_m * 1.3, 15)
    sweep_analytical = []
    sweep_numerical = []
    sweep_err = []
    for L in lengths:
        res = simulate_cantilever_beam(
            length_m=float(L),
            youngs_modulus_gpa=youngs_modulus_gpa,
            width_m=width_m,
            height_m=height_m,
            tip_load_n=tip_load_n,
            num_nodes=61,
        )
        sweep_analytical.append(res["tip_deflection_analytical_mm"])
        sweep_numerical.append(res["tip_deflection_numerical_mm"])
        sweep_err.append(res["max_abs_error_mm"])

    # 2. Monte Carlo uncertainty quantification on E and P
    e_samples = rng.normal(youngs_modulus_gpa, youngs_modulus_gpa * (modulus_uncertainty_pct / 100.0), size=n_mc)
    p_samples = rng.normal(tip_load_n, tip_load_n * (load_uncertainty_pct / 100.0), size=n_mc)
    I = (width_m * (height_m ** 3)) / 12.0

    mc_deflections_mm = []
    for e_val, p_val in zip(e_samples, p_samples):
        e_pa = max(1e6, float(e_val) * 1e9)
        y_tip = (float(p_val) * (length_m ** 3)) / (3.0 * e_pa * I)
        mc_deflections_mm.append(y_tip * 1000.0)

    mc_arr = np.array(mc_deflections_mm, dtype=float)
    return {
        "lengths_m": lengths,
        "sweep_analytical_mm": sweep_analytical,
        "sweep_numerical_mm": sweep_numerical,
        "sweep_max_err_mm": sweep_err,
        "mc_samples_mm": mc_arr,
        "mc_mean_mm": round(float(np.mean(mc_arr)), 4),
        "mc_std_mm": round(float(np.std(mc_arr)), 4),
        "mc_ci95_low_mm": round(float(np.percentile(mc_arr, 2.5)), 4),
        "mc_ci95_high_mm": round(float(np.percentile(mc_arr, 97.5)), 4),
    }


def heat_sensitivity_analysis(
    length_m: float,
    alpha_mm2_s: float,
    t_init_c: float,
    t_left_c: float,
    t_right_c: float,
    total_time_s: float,
) -> Dict[str, Any]:
    """Sweep thermal diffusivity from 0.6x to 1.4x and evaluate midpoint temperature & error."""
    alphas = np.linspace(alpha_mm2_s * 0.6, alpha_mm2_s * 1.4, 11)
    mid_temps = []
    rmses = []
    for a in alphas:
        res = simulate_heat_conduction_1d(
            length_m=length_m,
            alpha_mm2_s=float(a),
            t_init_c=t_init_c,
            t_left_c=t_left_c,
            t_right_c=t_right_c,
            total_time_s=total_time_s,
            nx=41,
            nt=80,
            scheme="Crank-Nicolson (Implicit)",
        )
        mid_temps.append(res["final_midpoint_temp_c"])
        rmses.append(res["rmse_c"])
    return {
        "alphas_mm2_s": alphas,
        "midpoint_temps_c": mid_temps,
        "rmse_c": rmses,
    }
