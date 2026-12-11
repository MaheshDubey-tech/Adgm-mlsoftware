from typing import Any, Dict
import numpy as np
from scipy.linalg import solve_banded


MATERIALS_E_GPA: Dict[str, float] = {
    "Aluminum 6061-T6 (68.9 GPa)": 68.9,
    "Structural Steel A36 (200.0 GPa)": 200.0,
    "Titanium Ti-6Al-4V (113.8 GPa)": 113.8,
    "Carbon Fiber Epoxy Quasi-Isotropic (70.0 GPa)": 70.0,
}


def simulate_cantilever_beam(
    length_m: float,
    youngs_modulus_gpa: float,
    width_m: float,
    height_m: float,
    tip_load_n: float,
    distributed_load_n_m: float = 0.0,
    num_nodes: int = 81,
) -> Dict[str, Any]:
    """
    Compare analytical Euler-Bernoulli cantilever beam deflection against a
    2nd-order finite-difference numerical integration of EI * y''(x) = M(x).

    Coordinate convention:
      x = 0 is fixed clamp (y(0) = 0, y'(0) = 0).
      x = L is free tip; downward load P > 0 produces downward deflection delta > 0.
    """
    if length_m <= 0 or youngs_modulus_gpa <= 0 or width_m <= 0 or height_m <= 0:
        raise ValueError("Beam dimensions and modulus must be strictly positive.")
    if num_nodes < 11:
        raise ValueError("Number of spatial nodes must be at least 11.")

    E = youngs_modulus_gpa * 1e9  # Pa
    I = (width_m * (height_m ** 3)) / 12.0  # m^4
    EI = E * I

    x = np.linspace(0.0, length_m, num_nodes)
    dx = x[1] - x[0]

    # Bending moment magnitude M(x) causing downward deflection
    P = tip_load_n
    w = distributed_load_n_m
    M = P * (length_m - x) + 0.5 * w * ((length_m - x) ** 2)

    # Analytical Euler-Bernoulli deflection y(x)
    y_analytical = (P * (x ** 2) * (3.0 * length_m - x)) / (6.0 * EI) + (
        w * (x ** 2) * (x ** 2 + 6.0 * (length_m ** 2) - 4.0 * length_m * x)
    ) / (24.0 * EI)

    # Numerical solution in 2 decoupled steps using finite differences + SciPy banded solver:
    # Step 1: theta'(x) = M(x)/EI with theta(0)=0 -> trapezoidal / Simpson integration or 1st-order FD
    # Step 2: Solve y''(x) = M(x)/EI directly with y(0)=0 and ghost node y(-dx)=y(dx) for y'(0)=0
    # Using second-order central difference (y_{i-1} - 2 y_i + y_{i+1}) / dx^2 = M_i / EI
    #Wait: at fixed left end y(0)=0 and y'(0)=0 is an IVP, whereas y'' = M/EI can also be solved via
    # coupled 2-point BVP where M(L)=0 => y''(L)=0 and y(0)=0, y'(0)=0, OR 4th-order BVP:
    # EI * y''''(x) = w with y(0)=0, y'(0)=0, y''(L)=0, y'''(L) = -P/EI.
    # Let's solve the full 4th-order Euler-Bernoulli ODE via compact 2nd-order central-difference system
    # or coupled (M, y) tridiagonal solves!
    # Actually solving M''(x) = w with M(L)=0, M'(L)=-P (backwards), then y''(x) = M(x)/EI with y(0)=0, y'(0)=0
    # Wait: let's solve a genuine linear system for y'(x) and y(x) using 2nd-order Crank-Nicolson / trapezoidal ODE steps:
    # Better yet: form the coupled 2nd-order finite-difference BVP for y(x) using forward-looking 2nd-order stencil at x=0:
    # Let's solve y''(x) = M(x)/EI as a global linear system A * y = rhs where:
    # Row 0: y_0 = 0
    # Row 1: (-3 y_0 + 4 y_1 - y_2) / (2 dx) = 0  (2nd-order zero-slope BC at x=0!)
    # Rows i = 2..N-1: (y_{i-2} - 2 y_{i-1} + y_i) / dx^2 = M_{i-1} / EI
    # Wait: that's 2nd-order accurate everywhere and uses a banded pentadiagonal matrix!
    N = num_nodes
    rhs = np.zeros(N, dtype=float)
    ab = np.zeros((4, N), dtype=float)  # upper=1, lower=2 -> u+l+1 = 4 rows in solve_banded((2, 1), ab, rhs)
    # Row i has entries at cols i-2, i-1, i, i+1 -> diag index is u=1:
    # ab[u + r - c, c]
    u = 1

    # Row 0: y_0 = 0
    ab[u + 0 - 0, 0] = 1.0
    rhs[0] = 0.0

    # Row 1: (-3 y_0 + 4 y_1 - y_2) = 0  => 2nd-order y'(0) = 0
    ab[u + 1 - 0, 0] = -3.0
    ab[u + 1 - 1, 1] = 4.0
    ab[u + 1 - 2, 2] = -1.0
    rhs[1] = 0.0

    # Rows r = 2..N-1: (y_{r-2} - 2 y_{r-1} + y_r) / dx^2 = M_{r-1} / EI
    # Wait: centered at r-1 uses y_{r-2}, y_{r-1}, y_r!
    inv_dx2 = 1.0 / (dx ** 2)
    for r in range(2, N):
        ab[u + r - (r - 2), r - 2] = 1.0 * inv_dx2
        ab[u + r - (r - 1), r - 1] = -2.0 * inv_dx2
        ab[u + r - r, r] = 1.0 * inv_dx2
        rhs[r] = M[r - 1] / EI

    y_numerical = solve_banded((2, 1), ab, rhs)

    abs_error = np.abs(y_numerical - y_analytical)
    max_abs_error_m = float(np.max(abs_error))
    rmse_m = float(np.sqrt(np.mean(abs_error ** 2)))
    tip_analytical_mm = float(y_analytical[-1] * 1000.0)
    tip_numerical_mm = float(y_numerical[-1] * 1000.0)
    rel_tip_error_pct = (
        abs(tip_numerical_mm - tip_analytical_mm) / max(1e-12, abs(tip_analytical_mm))
    ) * 100.0

    # Maximum bending stress at root x=0: sigma_max = M(0) * (h/2) / I
    max_moment_nm = float(M[0])
    max_bending_stress_mpa = (max_moment_nm * (height_m / 2.0) / I) / 1e6

    return {
        "x_m": x,
        "deflection_analytical_mm": y_analytical * 1000.0,
        "deflection_numerical_mm": y_numerical * 1000.0,
        "abs_error_mm": abs_error * 1000.0,
        "bending_moment_nm": M,
        "second_moment_i_m4": float(I),
        "flexural_rigidity_ei": float(EI),
        "tip_deflection_analytical_mm": round(tip_analytical_mm, 5),
        "tip_deflection_numerical_mm": round(tip_numerical_mm, 5),
        "max_abs_error_mm": round(max_abs_error_m * 1000.0, 6),
        "rmse_mm": round(rmse_m * 1000.0, 6),
        "rel_tip_error_pct": round(rel_tip_error_pct, 5),
        "max_bending_stress_mpa": round(float(max_bending_stress_mpa), 3),
        "equations": [
            "Governing Beam Equation: EI * d²y/dx² = M(x) = P(L - x) + (w/2)(L - x)²",
            "Boundary Conditions (Fixed Root): y(0) = 0,  dy/dx(0) = 0",
            "Analytical Solution: y(x) = [Px²(3L - x)]/(6EI) + [wx²(x² + 6L² - 4Lx)]/(24EI)",
            "Rectangular Moment of Inertia: I = b·h³ / 12",
        ],
        "assumptions": [
            "Linear elastic, isotropic, homogeneous beam material (Hooke's Law).",
            "Euler-Bernoulli hypothesis: plane sections remain plane and perpendicular to neutral axis.",
            "Small deflections (dy/dx << 1); shear deformation neglected.",
        ],
    }
