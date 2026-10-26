"""
Engineering reference tests — electronics calculations.
All expected values are analytically derivable; no AI-generated expectations.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../apps/api"))

import math
from app.workers.electronics_worker import analyze_circuit


def test_voltage_divider():
    # Vout = 5V * 10kΩ / (10kΩ + 10kΩ) = 2.5V
    result = analyze_circuit({
        "circuit_type": "voltage_divider",
        "supply_voltage": 5.0,
        "components": [
            {"type": "resistor", "value": 10, "unit": "kΩ", "label": "R1"},
            {"type": "resistor", "value": 10, "unit": "kΩ", "label": "R2"},
        ],
    })
    assert result["success"] is True
    assert abs(result["v_out_v"] - 2.5) < 0.001
    assert abs(result["voltage_ratio"] - 0.5) < 0.0001


def test_voltage_divider_asymmetric():
    # R1=3k, R2=1k, Vin=12V => Vout=12*1/4=3V
    result = analyze_circuit({
        "circuit_type": "voltage_divider",
        "supply_voltage": 12.0,
        "components": [
            {"type": "resistor", "value": 3, "unit": "kΩ", "label": "R1"},
            {"type": "resistor", "value": 1, "unit": "kΩ", "label": "R2"},
        ],
    })
    assert result["success"] is True
    assert abs(result["v_out_v"] - 3.0) < 0.001


def test_series_resistor_network():
    # 100Ω + 200Ω + 300Ω = 600Ω
    result = analyze_circuit({
        "circuit_type": "resistor_network",
        "components": [
            {"type": "resistor", "value": 100, "unit": "Ω", "topology": "series", "label": "R1"},
            {"type": "resistor", "value": 200, "unit": "Ω", "label": "R2"},
            {"type": "resistor", "value": 300, "unit": "Ω", "label": "R3"},
        ],
    })
    assert result["success"] is True
    assert abs(result["equivalent_resistance_ohm"] - 600.0) < 0.001


def test_rc_filter_cutoff():
    # R=10kΩ, C=1µF => f_c = 1/(2π*10000*1e-6) ≈ 15.915 Hz
    expected_fc = 1.0 / (2 * math.pi * 10000 * 1e-6)
    result = analyze_circuit({
        "circuit_type": "rc_filter",
        "components": [
            {"type": "resistor", "value": 10, "unit": "kΩ", "label": "R1"},
            {"type": "capacitor", "value": 1, "unit": "uF", "label": "C1"},
        ],
    })
    assert result["success"] is True
    assert abs(result["cutoff_frequency_hz"] - expected_fc) < 0.01
    assert abs(result["time_constant_s"] - 0.01) < 0.0001


def test_rc_filter_attenuation_at_cutoff():
    # At f=f_c: attenuation = -3dB (within 0.5dB)
    result = analyze_circuit({
        "circuit_type": "rc_filter",
        "frequency": 15.915,
        "components": [
            {"type": "resistor", "value": 10, "unit": "kΩ"},
            {"type": "capacitor", "value": 1, "unit": "uF"},
        ],
    })
    assert result["success"] is True
    assert abs(result["attenuation_db"] - (-3.0)) < 0.5


def test_power_budget():
    result = analyze_circuit({
        "circuit_type": "power_budget",
        "supply_voltage": 5.0,
        "components": [
            {"type": "led", "label": "Status LED", "current_ma": 20, "voltage_v": 3.3},
            {"type": "mcu", "label": "STM32", "current_ma": 50, "voltage_v": 3.3},
            {"type": "sensor", "label": "IMU", "current_ma": 5, "voltage_v": 3.3},
        ],
    })
    assert result["success"] is True
    # Total: (20+50+5)*3.3 = 247.5 mW
    assert abs(result["total_power_mw"] - 247.5) < 1.0


def test_invalid_circuit_type():
    result = analyze_circuit({
        "circuit_type": "flux_capacitor",
        "components": [],
    })
    assert result["success"] is False


if __name__ == "__main__":
    print("Running electronics reference tests...")
    tests = [
        test_voltage_divider, test_voltage_divider_asymmetric,
        test_series_resistor_network, test_rc_filter_cutoff,
        test_rc_filter_attenuation_at_cutoff, test_power_budget, test_invalid_circuit_type,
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
