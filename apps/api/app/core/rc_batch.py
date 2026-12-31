"""Vector RK45 integration of independent RC states on one sampling grid."""
import numpy as np
from scipy.integrate import solve_ivp
from .contracts import Charge


def integrate_batch(d: Charge, taus: list[float]) -> list[tuple[float, float, list[float]]]:
    tau = np.asarray(taus, dtype=float)
    if not 1 <= len(taus) <= 160 or not np.all(np.isfinite(tau) & (tau > 0)):
        raise ValueError("Invalid RC time constants")
    end = d.duration_ms / 1000
    plot = np.linspace(0, end, 121)
    at = d.at_ms / 1000
    # Keep an off-grid decision sample out of the uniformly spaced CSV.
    grid = np.unique(np.append(plot, at))
    column = np.searchsorted(grid, at)
    samples = np.searchsorted(grid, plot)

    def integrate(refined: bool) -> np.ndarray:
        result = solve_ivp(
            lambda t, v: (d.Vs - v) / tau, (0, end), np.full(len(tau), d.V0),
            method="RK45", t_eval=grid, max_step=tau.min() / (200 if refined else 100),
            rtol=1e-9 if refined else 1e-8, atol=1e-11 if refined else 1e-10,
        )
        if (not result.success or result.y.shape != (len(tau), len(grid))
                or not np.array_equal(result.t, grid) or not np.isfinite(result.y).all()):
            raise ArithmeticError("Incomplete batch integration")
        return result.y

    baseline, refined = integrate(False), integrate(True)
    return [(float(row[column]), float(fine[column]), row[samples].tolist())
            for row, fine in zip(baseline, refined, strict=True)]
