"""
Electronics worker — real analytical calculations using numpy.
No KiCad/ngspice integration yet (planned). Current: verified analytical methods.
"""
import math
import numpy as np
from typing import Any


def analyze_circuit(inputs: dict) -> dict:
    circuit_type = inputs.get("circuit_type", "")
    components = inputs.get("components", [])
    supply_voltage = inputs.get("supply_voltage")
    frequency = inputs.get("frequency")

    handlers = {
        "resistor_network": _resistor_network,
        "voltage_divider": _voltage_divider,
        "rc_filter": _rc_filter,
        "power_budget": _power_budget,
    }

    handler = handlers.get(circuit_type)
    if not handler:
        return {
            "success": False,
            "error": f"Unknown circuit type '{circuit_type}'. Supported: {list(handlers.keys())}",
        }

    try:
        result = handler(components, supply_voltage, frequency)
        result["tool"] = "numpy"
        result["tool_version"] = np.__version__
        result["circuit_type"] = circuit_type
        result["verification_state"] = "calculated"
        result["limitations"] = [
            "Analytical calculations only — no SPICE simulation",
            "KiCad/ngspice integration planned for full circuit simulation",
            "Component tolerances not modelled",
        ]
        return result
    except Exception as e:
        return {"success": False, "error": str(e)}


def _resistor_network(components: list, supply_voltage, frequency) -> dict:
    """Series and parallel resistor network analysis."""
    resistors = [c for c in components if c.get("type", "").lower() == "resistor"]
    if not resistors:
        return {"success": False, "error": "No resistors specified"}

    topology = components[0].get("topology", "series") if components else "series"
    values = []
    for r in resistors:
        v = float(r.get("value", 0))
        unit = r.get("unit", "Ω").upper()
        if unit in ("KΩ", "KOHM", "K"):
            v *= 1e3
        elif unit in ("MΩ", "MOHM", "M"):
            v *= 1e6
        values.append(v)

    if topology == "series":
        r_eq = sum(values)
        method = "Sum of resistances"
    else:
        r_eq = 1.0 / sum(1.0 / r for r in values if r > 0)
        method = "Parallel: 1/R_eq = sum(1/Ri)"

    checks = []
    if all(r > 0 for r in values):
        checks.append({"check": "All resistances positive", "passed": True})
    else:
        checks.append({"check": "All resistances positive", "passed": False, "issue": "Zero or negative resistance"})

    result: dict[str, Any] = {
        "success": True,
        "topology": topology,
        "components": [{"value_ohm": v, "label": r.get("label", f"R{i+1}")} for i, (r, v) in enumerate(zip(resistors, values))],
        "equivalent_resistance_ohm": round(r_eq, 6),
        "method": method,
        "units": {"resistance": "Ω"},
        "validation_checks": checks,
    }

    if supply_voltage is not None:
        v_s = float(supply_voltage)
        i = v_s / r_eq if r_eq > 0 else None
        p = v_s * i if i else None
        result["supply_voltage_v"] = v_s
        result["total_current_a"] = round(i, 6) if i else None
        result["total_power_w"] = round(p, 6) if p else None
        result["assumptions"] = ["Ideal resistors (no tolerance, no temperature coefficient)"]

    return result


def divider_values(supply_v: float, top_ohm: float, bottom_ohm: float) -> tuple[float, float]:
    """Return unrounded lower voltage (V) and series current (A)."""
    total = top_ohm + bottom_ohm
    return supply_v * (bottom_ohm / total), supply_v / total


def _voltage_divider(components: list, supply_voltage, frequency) -> dict:
    """Voltage divider: Vout = Vin * R2 / (R1 + R2)"""
    resistors = [c for c in components if c.get("type", "").lower() == "resistor"]
    if len(resistors) < 2:
        return {"success": False, "error": "Voltage divider requires exactly 2 resistors (R1, R2)"}

    r1_val = float(resistors[0].get("value", 0)) * _unit_multiplier(resistors[0].get("unit", "Ω"))
    r2_val = float(resistors[1].get("value", 0)) * _unit_multiplier(resistors[1].get("unit", "Ω"))

    if r1_val <= 0 or r2_val <= 0:
        return {"success": False, "error": "Resistor values must be positive"}

    r_total = r1_val + r2_val
    ratio = r2_val / r_total

    result: dict[str, Any] = {
        "success": True,
        "r1_ohm": r1_val,
        "r2_ohm": r2_val,
        "voltage_ratio": round(ratio, 6),
        "formula": "Vout = Vin × R2 / (R1 + R2)",
        "units": {"resistance": "Ω", "voltage": "V"},
    }

    if supply_voltage is not None:
        v_in = float(supply_voltage)
        v_out, i_div = divider_values(v_in, r1_val, r2_val)
        result["v_in_v"] = v_in
        result["v_out_v"] = round(v_out, 4)
        result["divider_current_ma"] = round(i_div * 1000, 4)
        result["power_dissipated_mw"] = round((v_in ** 2 / r_total) * 1000, 4)

    return result


def _rc_filter(components: list, supply_voltage, frequency) -> dict:
    """RC low-pass filter: f_c = 1 / (2π·R·C)"""
    resistors = [c for c in components if c.get("type", "").lower() == "resistor"]
    capacitors = [c for c in components if c.get("type", "").lower() in ("capacitor", "cap")]

    if not resistors:
        return {"success": False, "error": "RC filter requires at least one resistor"}
    if not capacitors:
        return {"success": False, "error": "RC filter requires at least one capacitor"}

    r = float(resistors[0].get("value", 0)) * _unit_multiplier(resistors[0].get("unit", "Ω"))
    c_raw = float(capacitors[0].get("value", 0))
    c_unit = capacitors[0].get("unit", "F").upper()
    if c_unit in ("UF", "µF", "MICROFARAD"):
        c = c_raw * 1e-6
    elif c_unit in ("NF", "NANOFARAD"):
        c = c_raw * 1e-9
    elif c_unit in ("PF", "PICOFARAD"):
        c = c_raw * 1e-12
    else:
        c = c_raw

    if r <= 0 or c <= 0:
        return {"success": False, "error": "Resistor and capacitor values must be positive"}

    f_c = 1.0 / (2.0 * math.pi * r * c)
    tau = r * c

    result: dict[str, Any] = {
        "success": True,
        "filter_type": "low_pass",
        "r_ohm": r,
        "c_f": c,
        "cutoff_frequency_hz": round(f_c, 4),
        "time_constant_s": round(tau, 8),
        "formula": "f_c = 1 / (2π·R·C)",
        "units": {"R": "Ω", "C": "F", "f_c": "Hz", "τ": "s"},
        "assumptions": ["First-order RC filter", "Ideal components", "No loading effect"],
    }

    if frequency is not None:
        f = float(frequency)
        # Attenuation at given frequency
        h_mag = 1.0 / math.sqrt(1.0 + (f / f_c) ** 2)
        attenuation_db = 20 * math.log10(h_mag)
        phase_deg = -math.degrees(math.atan(f / f_c))
        result["at_frequency_hz"] = f
        result["gain_at_frequency"] = round(h_mag, 6)
        result["attenuation_db"] = round(attenuation_db, 3)
        result["phase_deg"] = round(phase_deg, 3)

    return result


def _power_budget(components: list, supply_voltage, frequency) -> dict:
    """Power budget: sum component power draws, check against supply."""
    if supply_voltage is None:
        return {"success": False, "error": "supply_voltage required for power budget"}

    v_supply = float(supply_voltage)
    total_power_mw = 0.0
    items = []

    for comp in components:
        label = comp.get("label", comp.get("type", "component"))
        current_ma = comp.get("current_ma", 0)
        voltage_v = comp.get("voltage_v", v_supply)
        power_mw = float(current_ma) * float(voltage_v)
        total_power_mw += power_mw
        items.append({
            "label": label,
            "current_ma": float(current_ma),
            "voltage_v": float(voltage_v),
            "power_mw": round(power_mw, 3),
        })

    supply_capacity_ma = next(
        (float(c.get("capacity_ma", 0)) for c in components if c.get("type") == "supply"), None
    )

    result: dict[str, Any] = {
        "success": True,
        "supply_voltage_v": v_supply,
        "items": items,
        "total_power_mw": round(total_power_mw, 3),
        "total_current_ma": round(total_power_mw / v_supply, 3) if v_supply > 0 else None,
        "units": {"power": "mW", "current": "mA", "voltage": "V"},
    }

    if supply_capacity_ma is not None:
        total_current_ma = total_power_mw / v_supply if v_supply > 0 else 0
        headroom_pct = 100 * (1 - total_current_ma / supply_capacity_ma) if supply_capacity_ma > 0 else None
        result["supply_capacity_ma"] = supply_capacity_ma
        result["headroom_pct"] = round(headroom_pct, 1) if headroom_pct is not None else None
        result["power_budget_ok"] = total_current_ma <= supply_capacity_ma

    return result


def _unit_multiplier(unit: str) -> float:
    u = unit.upper().strip()
    if u in ("KΩ", "KOHM", "K"):
        return 1e3
    if u in ("MΩ", "MOHM", "M"):
        return 1e6
    return 1.0
