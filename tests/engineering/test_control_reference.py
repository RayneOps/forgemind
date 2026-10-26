"""
Engineering reference tests — control systems.
All expected values are independently established (analytical or well-known results).
These are NOT LLM-generated expected values.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../apps/api"))

import math
import pytest
from app.workers.control_worker import run_analysis


# Reference: First-order system G(s) = 1/(s+1)
# Analytically: tau=1s, steady-state gain=1, step settling (~5tau=5s for 2% band)
def test_first_order_step_response():
    result = run_analysis({"numerator": [1], "denominator": [1, 1], "t_end": 10.0})
    assert result["success"] is True
    assert result["stability"]["is_stable"] is True
    ss = result["step_response"]["steady_state"]
    assert abs(ss - 1.0) < 0.01, f"Expected steady state ~1.0, got {ss}"
    settling = result["step_response"]["settling_time_s"]
    assert settling is not None
    assert 3.0 < settling < 5.5, f"Expected settling ~3.9s for 2%, got {settling}"
    overshoot = result["step_response"]["overshoot_pct"]
    assert overshoot == 0.0 or overshoot < 1.0, f"First-order should not overshoot, got {overshoot}"


# Reference: Second-order system G(s) = 1/(s^2 + 2s + 1) = 1/(s+1)^2
# Analytically: critically damped, no overshoot, settling ~6-7s
def test_critically_damped_second_order():
    result = run_analysis({"numerator": [1], "denominator": [1, 2, 1], "t_end": 15.0})
    assert result["success"] is True
    assert result["stability"]["is_stable"] is True
    ss = result["step_response"]["steady_state"]
    assert abs(ss - 1.0) < 0.02
    overshoot = result["step_response"]["overshoot_pct"]
    assert overshoot is None or overshoot < 2.0, f"Critically damped should not overshoot, got {overshoot}"


# Reference: Unstable system G(s) = 1/(s-1) — pole at +1 (RHP)
def test_unstable_system_detection():
    result = run_analysis({"numerator": [1], "denominator": [1, -1], "t_end": 5.0})
    assert result["success"] is True
    assert result["stability"]["is_stable"] is False
    assert any("UNSTABLE" in w for w in result.get("warnings", []))


# Reference: PID closed-loop with known second-order plant
# Plant: G(s) = 1/(s^2 + 2*0.7*1*s + 1^2) = 1/(s^2+1.4s+1), damping=0.7, wn=1
# With kp=10: closed-loop behavior changes — verify system runs and produces output
def test_pid_closed_loop():
    result = run_analysis({
        "numerator": [1], "denominator": [1, 1.4, 1],
        "pid_kp": 10.0, "pid_ki": 0.0, "pid_kd": 2.0,
        "t_end": 15.0,
    })
    assert result["success"] is True
    assert result["pid"] is not None
    assert result["closed_loop"] is not None
    sr = result["step_response"]
    assert sr["steady_state"] is not None
    assert len(sr["time"]) > 100  # sufficient resolution


# Reference: Bode data — first-order system G(s)=1/(s+1)
# At omega=1 rad/s: gain should be -3dB, phase -45 degrees
def test_bode_first_order():
    result = run_analysis({"numerator": [1], "denominator": [1, 1], "t_end": 5.0})
    bode = result.get("bode")
    assert bode is not None
    freqs = bode["frequencies_rad_s"]
    mags = bode["magnitude_db"]
    phases = bode["phase_deg"]
    # Find index nearest to omega=1 rad/s
    idx = min(range(len(freqs)), key=lambda i: abs(freqs[i] - 1.0))
    assert abs(mags[idx] - (-3.0)) < 1.0, f"Expected -3dB at omega=1, got {mags[idx]:.2f}dB"
    assert abs(phases[idx] - (-45.0)) < 3.0, f"Expected -45° at omega=1, got {phases[idx]:.2f}°"


# Reference: Verification state
def test_verification_state():
    result = run_analysis({"numerator": [1], "denominator": [1, 1]})
    assert result["verification_state"] == "calculated"
    assert result["tool"] == "scipy.signal"


# Reference: Input validation
def test_invalid_inputs():
    r = run_analysis({"numerator": [], "denominator": [1, 1]})
    assert r["success"] is False
    r2 = run_analysis({"numerator": [1], "denominator": [1], "t_end": -1})
    assert r2["success"] is False


if __name__ == "__main__":
    print("Running control system reference tests...")
    tests = [
        test_first_order_step_response,
        test_critically_damped_second_order,
        test_unstable_system_detection,
        test_pid_closed_loop,
        test_bode_first_order,
        test_verification_state,
        test_invalid_inputs,
    ]
    passed = failed = 0
    for t in tests:
        try:
            t()
            print(f"  ✓ {t.__name__}")
            passed += 1
        except Exception as e:
            print(f"  ✗ {t.__name__}: {e}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed")
