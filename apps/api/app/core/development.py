"""Fixed development experiments. A numerical check is not a design requirement."""
import math
from typing import Callable

from .contracts import Development, Divider, Oscillator, Pendulum


def evidence(design: Development, metrics: dict, measured: float, refined: float,
             expected: float, unit: str, series: dict | None = None) -> dict:
    error = max(abs(measured-expected), abs(refined-expected), abs(measured-refined))
    limit = 1e-8 if isinstance(design, Divider) else 1e-8 + 1e-6*abs(expected)
    if not all(map(math.isfinite, (measured, refined, expected, error))):
        raise ArithmeticError("Invalid observation")
    check = dict(observed=measured, reference=expected, error=error, tolerance=limit, unit=unit)
    if series:
        check["refined"] = refined
    return dict(model_id=design.model_id, solver_version=design.model_id, settings_version="development.v1",
                numerical="passed" if error <= limit else "inconclusive", verdict="not evaluated",
                metrics=metrics, verification=check, series=series)


def divider(d: Divider) -> dict:
    from app.workers.electronics_worker import divider_values
    voltage, current = divider_values(d.supply_V, d.top_kohm*1000, d.bottom_kohm*1000)
    return evidence(d, dict(output_V=voltage, current_mA=current*1000, power_mW=d.supply_V*current*1000),
                    voltage, voltage, current*d.bottom_kohm*1000, "V")


def motion(d: Oscillator | Pendulum, initial: float, end: float, step: float,
           rhs: Callable, expected: float) -> dict:
    import numpy as np
    from scipy.integrate import solve_ivp

    pendulum_case = isinstance(d, Pendulum)
    grid = np.linspace(0, end, 241)

    def integrate(refined: bool):
        result = solve_ivp(rhs, (0, end), [initial, 0], t_eval=grid,
                           events=(lambda t,y: y[0]) if pendulum_case else None,
                           max_step=step/(2 if refined else 1),
                           rtol=1e-9 if refined else 1e-8, atol=1e-11 if refined else 1e-10)
        if not result.success or result.y.shape != (2,len(grid)) or not np.isfinite(result.y).all():
            raise ArithmeticError("Incomplete motion trace")
        if pendulum_case:
            crossings = result.t_events[0]
            if len(crossings) < 2:
                raise ArithmeticError("Missing zero crossings")
            return float(2*(crossings[1]-crossings[0])), np.degrees(result.y[0])
        return float(result.y[0,-1]), result.y[0]

    measured, values = integrate(False)
    refined, _ = integrate(True)
    metrics = dict(period_s=measured) if pendulum_case else dict(final_m=measured)
    return evidence(d, metrics, measured, refined, expected, "s" if pendulum_case else "m",
                    dict(time_s=grid.tolist(), values=values.tolist(), unit="deg" if pendulum_case else "m"))


def oscillator(d: Oscillator) -> dict:
    from scipy.linalg import expm
    import numpy as np
    stiffness = d.spring_N_m/d.mass_kg
    damping = d.damping_Ns_m/d.mass_kg
    matrix = np.array([[0,1],[-stiffness,-damping]])
    reference = float(expm(matrix*d.duration_s)[0,0]*d.displacement_m)
    return motion(d, d.displacement_m, d.duration_s, min(d.duration_s/100, 1/(25*d.rate)),
                  lambda t,y: (y[1], -stiffness*y[0]-damping*y[1]), reference)


def pendulum(d: Pendulum) -> dict:
    from scipy.special import ellipk
    angle = math.radians(d.angle_deg)
    ratio = d.gravity_m_s2/d.length_m
    period = float(4*ellipk(math.sin(angle/2)**2)/math.sqrt(ratio))
    return motion(d, angle, 1.1*period, period/150,
                  lambda t,y: (y[1], -ratio*math.sin(y[0])), period)


def simulate(d: Development) -> dict:
    if isinstance(d, Divider):
        return divider(d)
    if isinstance(d, Oscillator):
        return oscillator(d)
    if isinstance(d, Pendulum):
        return pendulum(d)
    raise ValueError("Unregistered experiment")
