"""
Control systems worker — implements real analysis via scipy.signal and numpy.

Implements: transfer function step response, Bode data, stability margins,
            PID controller design, state-space analysis.

python-control is incompatible with Python 3.14 (requires <3.13).
All analysis is performed directly via scipy.signal.
"""
import math
import numpy as np
from scipy import signal


def run_analysis(inputs: dict) -> dict:
    """
    Execute control system analysis from a transfer function specification.
    Returns structured results with units and assumptions clearly documented.
    """
    try:
        num = inputs.get("numerator", [1.0])
        den = inputs.get("denominator", [1.0, 1.0])
        t_end = float(inputs.get("t_end", 10.0))
        dt = float(inputs.get("dt", 0.01))
        pid_kp = inputs.get("pid_kp")
        pid_ki = inputs.get("pid_ki")
        pid_kd = inputs.get("pid_kd")

        # Input validation
        if not num or not den:
            return {"success": False, "error": "Numerator and denominator must be non-empty"}
        if t_end <= 0 or dt <= 0:
            return {"success": False, "error": "t_end and dt must be positive"}
        if dt >= t_end:
            return {"success": False, "error": "dt must be less than t_end"}

        # Construct plant transfer function
        plant = signal.TransferFunction(num, den)

        # If PID parameters given, form closed-loop with PID
        closed_loop_tf = None
        pid_info = None
        if pid_kp is not None:
            pid_num, pid_den = _build_pid(pid_kp, pid_ki or 0.0, pid_kd or 0.0)
            pid_tf = signal.TransferFunction(pid_num, pid_den)
            open_loop = _multiply_tf(plant, pid_tf)
            closed_loop_tf = _feedback(open_loop)
            pid_info = {"kp": pid_kp, "ki": pid_ki or 0.0, "kd": pid_kd or 0.0}
            analysis_tf = closed_loop_tf
        else:
            analysis_tf = plant

        # Step response
        t = np.arange(0, t_end + dt, dt)
        t_out, y_out = signal.step(analysis_tf, T=t)
        t_list = t_out.tolist()
        y_list = y_out.tolist()

        # Steady-state value
        steady_state = float(y_out[-1]) if len(y_out) > 0 else None

        # Rise time (10% to 90% of steady state)
        rise_time = _calc_rise_time(t_list, y_list, steady_state)

        # Settling time (within 2% of steady state)
        settling_time = _calc_settling_time(t_list, y_list, steady_state, tolerance=0.02)

        # Overshoot
        overshoot_pct = None
        if steady_state and steady_state != 0:
            max_y = max(y_list)
            if max_y > steady_state:
                overshoot_pct = round(100.0 * (max_y - steady_state) / steady_state, 2)
            else:
                overshoot_pct = 0.0

        # Poles and zeros
        poles = [{"real": float(np.real(p)), "imag": float(np.imag(p))} for p in analysis_tf.poles]
        zeros = [{"real": float(np.real(z)), "imag": float(np.imag(z))} for z in analysis_tf.zeros]

        # Stability: all poles must have negative real parts for continuous-time
        is_stable = all(np.real(p) < 0 for p in analysis_tf.poles)

        # Bode data (plant only, not closed loop, for frequency domain insight)
        bode_data = _compute_bode(plant)

        # Gain margin and phase margin (plant with unit feedback)
        margins = _compute_margins(plant)

        result = {
            "success": True,
            "verification_state": "calculated",
            "tool": "scipy.signal",
            "tool_version": "1.18.x",
            "assumptions": [
                "Continuous-time linear time-invariant (LTI) system",
                "Unity feedback topology when PID applied",
                "Initial conditions are zero",
            ],
            "units": {
                "time": "seconds",
                "amplitude": "normalized (dimensionless unless physical units specified in spec)",
            },
            "plant": {
                "numerator": num,
                "denominator": den,
                "poles": poles,
                "zeros": zeros,
            },
            "pid": pid_info,
            "closed_loop": {
                "numerator": closed_loop_tf.num.tolist() if closed_loop_tf else None,
                "denominator": closed_loop_tf.den.tolist() if closed_loop_tf else None,
            } if closed_loop_tf else None,
            "step_response": {
                "time": t_list,
                "amplitude": y_list,
                "steady_state": steady_state,
                "rise_time_s": rise_time,
                "settling_time_s": settling_time,
                "overshoot_pct": overshoot_pct,
            },
            "stability": {
                "is_stable": is_stable,
                "poles": poles,
                "gain_margin_db": margins.get("gm_db"),
                "phase_margin_deg": margins.get("pm_deg"),
                "gain_crossover_hz": margins.get("wgc_hz"),
                "phase_crossover_hz": margins.get("wpc_hz"),
            },
            "bode": bode_data,
            "warnings": _collect_warnings(is_stable, overshoot_pct, settling_time),
            "limitations": [
                "Analysis assumes ideal LTI plant — nonlinearities, delays, and parameter uncertainty not modelled",
                "PID design is not automatically optimized; user-supplied gains are used directly",
            ],
        }
        return result

    except Exception as e:
        return {"success": False, "error": str(e), "logs": f"Exception in control_worker: {e}"}


def _build_pid(kp: float, ki: float, kd: float):
    """PID in s-domain: C(s) = kp + ki/s + kd*s = (kd*s^2 + kp*s + ki) / s"""
    num = [kd, kp, ki]
    den = [1.0, 0.0]
    # Remove leading zeros
    while len(num) > 1 and num[0] == 0:
        num = num[1:]
    return num, den


def _multiply_tf(tf1: signal.TransferFunction, tf2: signal.TransferFunction):
    num = np.polymul(tf1.num, tf2.num)
    den = np.polymul(tf1.den, tf2.den)
    return signal.TransferFunction(num, den)


def _feedback(forward: signal.TransferFunction):
    """Closed-loop: CL = G / (1 + G)"""
    num = forward.num
    den = np.polyadd(forward.den, forward.num)
    return signal.TransferFunction(num, den)


def _calc_rise_time(t, y, ss, low=0.1, high=0.9):
    if ss is None or ss == 0:
        return None
    t_low = next((t[i] for i in range(len(y)) if y[i] >= low * ss), None)
    t_high = next((t[i] for i in range(len(y)) if y[i] >= high * ss), None)
    if t_low is not None and t_high is not None:
        return round(t_high - t_low, 4)
    return None


def _calc_settling_time(t, y, ss, tolerance=0.02):
    if ss is None or ss == 0:
        return None
    band = abs(ss) * tolerance
    for i in range(len(y) - 1, -1, -1):
        if abs(y[i] - ss) > band:
            return round(t[i], 4) if i + 1 < len(t) else None
    return 0.0


def _compute_bode(tf):
    try:
        w, mag, phase = signal.bode(tf, n=500)
        return {
            "frequencies_rad_s": w.tolist(),
            "magnitude_db": mag.tolist(),
            "phase_deg": phase.tolist(),
        }
    except Exception:
        return None


def _compute_margins(tf):
    try:
        gm, pm, wpc, wgc = signal.margin(tf)
        return {
            "gm_db": round(20 * math.log10(gm), 2) if gm > 0 and not math.isinf(gm) else None,
            "pm_deg": round(pm, 2) if pm is not None else None,
            "wgc_hz": round(wgc / (2 * math.pi), 4) if wgc else None,
            "wpc_hz": round(wpc / (2 * math.pi), 4) if wpc else None,
        }
    except Exception:
        return {}


def _collect_warnings(is_stable, overshoot_pct, settling_time):
    warnings = []
    if not is_stable:
        warnings.append("UNSTABLE: One or more poles have non-negative real part")
    if overshoot_pct and overshoot_pct > 50:
        warnings.append(f"High overshoot ({overshoot_pct:.1f}%) — consider reducing controller gain")
    if settling_time and settling_time > 30:
        warnings.append("Slow settling time — system may have poor transient response")
    return warnings
