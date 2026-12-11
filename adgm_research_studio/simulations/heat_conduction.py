from typing import Any, Dict
import numpy as np
from scipy.linalg import solve_banded


THERMAL_MATERIALS: Dict[str, Dict[str, float]] = {
    "Copper (k=401 W/mK, α=1.11e-4 m²/s)": {"alpha_mm2_s": 111.0, "k_w_mk": 401.0},
    "Aluminum 6061 (k=167 W/mK, α=6.89e-5 m²/s)": {"alpha_mm2_s": 68.9, "k_w_mk": 167.0},
    "Carbon Steel (k=54 W/mK, α=1.47e-5 m²/s)": {"alpha_mm2_s": 14.7, "k_w_mk": 54.0},
    "Titanium Alloy (k=21.9 W/mK, α=9.3e-6 m²/s)": {"alpha_mm2_s": 9.3, "k_w_mk": 21.9},
}


def analytical_heat_1d(
    x: np.ndarray,
    t: float,
    length_m: float,
    alpha_m2_s: float,
    t_init_c: float,
    t_left_c: float,
    t_right_c: float,
    n_terms: int = 60,
) -> np.ndarray:
    """
    Analytical Fourier sine series solution for 1D transient heat conduction with
    constant Dirichlet boundary conditions T(0,t)=T_L, T(L,t)=T_R and uniform T(x,0)=T_0.
    """
    T_ss = t_left_c + (t_right_c - t_left_c) * (x / length_m)
    if t <= 0:
        out = np.full_like(x, t_init_c, dtype=float)
        out[0] = t_left_c
        out[-1] = t_right_c
        return out

    transient = np.zeros_like(x, dtype=float)
    for n in range(1, n_terms + 1):
        # Fourier coefficient b_n = (2/L) * int_0^L (T_0 - T_ss(x)) * sin(n*pi*x/L) dx
        # Analytical integral:
        # b_n = (2/(n*pi)) * [ (T_0 - T_L) - (T_0 - T_R)*(-1)^n ]
        sign_n = -1.0 if (n % 2 == 1) else 1.0
        b_n = (2.0 / (n * np.pi)) * ((t_init_c - t_left_c) - (t_init_c - t_right_c) * sign_n)
        lam = (n * np.pi / length_m)
        transient += b_n * np.sin(lam * x) * np.exp(-alpha_m2_s * (lam ** 2) * t)

    return T_ss + transient


def simulate_heat_conduction_1d(
    length_m: float = 0.5,
    alpha_mm2_s: float = 68.9,
    t_init_c: float = 25.0,
    t_left_c: float = 150.0,
    t_right_c: float = 40.0,
    total_time_s: float = 120.0,
    nx: int = 51,
    nt: int = 120,
    scheme: str = "Crank-Nicolson (Implicit)",
) -> Dict[str, Any]:
    """
    Solve 1D transient heat conduction PDE: dT/dt = alpha * d²T/dx²
    and compare numerical temperature distribution against analytical Fourier series.
    """
    if length_m <= 0 or alpha_mm2_s <= 0 or total_time_s <= 0:
        raise ValueError("Length, diffusivity, and duration must be strictly positive.")
    if nx < 11 or nt < 10:
        raise ValueError("Use at least nx >= 11 and nt >= 10.")

    alpha = alpha_mm2_s * 1e-6  # m^2/s
    x = np.linspace(0.0, length_m, nx)
    dx = x[1] - x[0]
    t_grid = np.linspace(0.0, total_time_s, nt + 1)
    dt = t_grid[1] - t_grid[0]

    fo = float(alpha * dt / (dx ** 2))
    is_explicit = scheme.startswith("Explicit")
    stability_ok = bool((not is_explicit) or (fo <= 0.5))

    T_num = np.zeros((nt + 1, nx), dtype=float)
    T_num[0, :] = t_init_c
    T_num[0, 0] = t_left_c
    T_num[0, -1] = t_right_c

    if is_explicit:
        for k in range(nt):
            T_prev = T_num[k]
            T_next = T_prev.copy()
            T_next[1:-1] = T_prev[1:-1] + fo * (T_prev[2:] - 2.0 * T_prev[1:-1] + T_prev[:-2])
            T_next[0] = t_left_c
            T_next[-1] = t_right_c
            # Clamp extreme blowup cleanly if user intentionally pushes Fo > 0.5 to inspect instability
            T_num[k + 1] = np.clip(T_next, -1e6, 1e6)
    else:
        # Crank-Nicolson implicit tridiagonal system for interior nodes 1..nx-2
        m = nx - 2
        r = fo / 2.0
        ab = np.zeros((3, m), dtype=float)
        ab[0, 1:] = -r
        ab[1, :] = 1.0 + 2.0 * r
        ab[2, :-1] = -r

        for k in range(nt):
            T_prev = T_num[k]
            rhs = (
                r * T_prev[:-2]
                + (1.0 - 2.0 * r) * T_prev[1:-1]
                + r * T_prev[2:]
            )
            rhs[0] += r * t_left_c
            rhs[-1] += r * t_right_c
            T_int = solve_banded((1, 1), ab, rhs)
            T_num[k + 1, 0] = t_left_c
            T_num[k + 1, 1:-1] = T_int
            T_num[k + 1, -1] = t_right_c

    T_final_analytical = analytical_heat_1d(
        x=x,
        t=total_time_s,
        length_m=length_m,
        alpha_m2_s=alpha,
        t_init_c=t_init_c,
        t_left_c=t_left_c,
        t_right_c=t_right_c,
    )
    T_final_num = T_num[-1]
    abs_err = np.abs(T_final_num - T_final_analytical)
    max_abs_err = float(np.max(abs_err))
    rmse = float(np.sqrt(np.mean(abs_err ** 2)))

    mid_idx = nx // 2
    q1_idx = nx // 4
    q3_idx = (3 * nx) // 4

    mid_analytical_t = np.array(
        [
            analytical_heat_1d(
                np.array([x[mid_idx]]),
                float(t_val),
                length_m,
                alpha,
                t_init_c,
                t_left_c,
                t_right_c,
            )[0]
            for t_val in t_grid
        ]
    )

    return {
        "x_m": x,
        "t_grid_s": t_grid,
        "T_history_c": T_num,
        "T_final_numerical_c": T_final_num,
        "T_final_analytical_c": T_final_analytical,
        "abs_error_final_c": abs_err,
        "mid_idx": mid_idx,
        "q1_idx": q1_idx,
        "q3_idx": q3_idx,
        "mid_analytical_t_c": mid_analytical_t,
        "fourier_number": round(float(fo), 4),
        "stability_ok": stability_ok,
        "stability_note": (
            f"Unconditionally stable Crank-Nicolson scheme (Fo = {fo:.4f})."
            if not is_explicit
            else (
                f"Explicit FTCS stable (Fo = {fo:.4f} ≤ 0.50)."
                if stability_ok
                else f"UNSTABLE Explicit FTCS (Fo = {fo:.4f} > 0.50)! Increase nt or switch to Crank-Nicolson."
            )
        ),
        "max_abs_error_c": round(max_abs_err, 5),
        "rmse_c": round(rmse, 5),
        "final_midpoint_temp_c": round(float(T_final_num[mid_idx]), 3),
        "equations": [
            "1D Heat PDE: ∂T/∂t = α · ∂²T/∂x²,   where α = k / (ρ · c_p)",
            "Fourier Stability Number: Fo = α · Δt / Δx²  (FTCS requires Fo ≤ 0.5)",
            "Dirichlet Boundary Conditions: T(0, t) = T_L,  T(L, t) = T_R",
        ],
    }
