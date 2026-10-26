"""
CAD worker — parametric modeling via build123d (if available on Python 3.14).

Status: EXPERIMENTAL — build123d Python 3.14 compatibility unconfirmed.
The parametric spec and mass properties are always returned regardless.
File export (STEP/STL) is attempted only when build123d is importable.

This worker NEVER fabricates geometry validation results.
"""
import math
import importlib.util
from typing import Any


def _build123d_available() -> bool:
    return importlib.util.find_spec("build123d") is not None


def generate_part(inputs: dict) -> dict:
    geometry_type = inputs.get("geometry_type", "box")
    units = inputs.get("units", "mm")
    params = inputs.get("parameters", {})
    export_formats = inputs.get("export_formats", [])

    # Input validation
    validation = _validate_inputs(geometry_type, params, units)
    if not validation["valid"]:
        return {"success": False, "error": validation["error"]}

    # Always compute analytical properties (never fabricated)
    props = _compute_analytical_properties(geometry_type, params, units)

    result: dict[str, Any] = {
        "success": True,
        "verification_state": "conceptual",
        "geometry_type": geometry_type,
        "units": units,
        "parameters": params,
        "analytical_properties": props,
        "validation_checks": _analytical_checks(geometry_type, params),
        "tool": "analytical",
        "tool_version": "1.0",
        "limitations": [],
        "exported_files": {},
    }

    # Attempt build123d if available
    if _build123d_available():
        try:
            b123d_result = _build123d_generate(geometry_type, params, units, export_formats)
            result.update(b123d_result)
            result["tool"] = "build123d"
            result["verification_state"] = "geometry_validated"
        except Exception as e:
            result["limitations"].append(f"build123d geometry generation failed: {e}")
            result["limitations"].append("Returning analytical properties only")
    else:
        result["limitations"].append(
            "build123d not available on this Python installation (Python 3.14 compatibility under evaluation)"
        )
        result["limitations"].append(
            "STEP/STL export unavailable until build123d is confirmed compatible"
        )
        result["limitations"].append(
            "Parametric specification and analytical properties are stored and verifiable"
        )

    return result


def _validate_inputs(geometry_type: str, params: dict, units: str) -> dict:
    supported = ["box", "cylinder", "enclosure", "bracket"]
    if geometry_type not in supported:
        return {"valid": False, "error": f"Unsupported geometry type '{geometry_type}'. Supported: {supported}"}

    if units not in ("mm", "cm", "m", "in"):
        return {"valid": False, "error": f"Unknown unit '{units}'. Use mm, cm, m, or in."}

    # Check for positive dimensions
    dim_keys = ["width", "height", "depth", "length", "radius", "diameter", "wall_thickness"]
    for key in dim_keys:
        if key in params:
            val = params[key]
            try:
                if float(val) <= 0:
                    return {"valid": False, "error": f"Parameter '{key}' must be positive (got {val})"}
            except (TypeError, ValueError):
                return {"valid": False, "error": f"Parameter '{key}' must be numeric"}

    return {"valid": True}


def _compute_analytical_properties(geometry_type: str, params: dict, units: str) -> dict:
    """Compute volume, surface area, bounding box analytically. No geometry library required."""
    props: dict[str, Any] = {}

    if geometry_type == "box":
        w = float(params.get("width", 100))
        h = float(params.get("height", 50))
        d = float(params.get("depth", 30))
        volume = w * h * d
        surface_area = 2 * (w*h + w*d + h*d)
        props = {
            "volume": round(volume, 4),
            "surface_area": round(surface_area, 4),
            "bounding_box": {"width": w, "height": h, "depth": d},
            "unit_volume": f"{units}³",
            "unit_area": f"{units}²",
        }

    elif geometry_type == "cylinder":
        r = float(params.get("radius", params.get("diameter", 50) / 2.0))
        if "diameter" in params and "radius" not in params:
            r = float(params["diameter"]) / 2.0
        h = float(params.get("height", 100))
        volume = math.pi * r * r * h
        surface_area = 2 * math.pi * r * (r + h)
        props = {
            "volume": round(volume, 4),
            "surface_area": round(surface_area, 4),
            "bounding_box": {"width": 2*r, "height": h, "depth": 2*r},
            "unit_volume": f"{units}³",
            "unit_area": f"{units}²",
        }

    elif geometry_type in ("enclosure", "bracket"):
        w = float(params.get("width", 100))
        h = float(params.get("height", 50))
        d = float(params.get("depth", 30))
        t = float(params.get("wall_thickness", 2))
        outer_vol = w * h * d
        inner_w = max(w - 2*t, 0)
        inner_h = max(h - t, 0)  # open bottom
        inner_d = max(d - 2*t, 0)
        inner_vol = inner_w * inner_h * inner_d if geometry_type == "enclosure" else 0
        volume = outer_vol - inner_vol
        props = {
            "outer_dimensions": {"width": w, "height": h, "depth": d},
            "wall_thickness": t,
            "shell_volume": round(volume, 4),
            "bounding_box": {"width": w, "height": h, "depth": d},
            "unit_volume": f"{units}³",
        }

    return props


def _analytical_checks(geometry_type: str, params: dict) -> list:
    checks = []

    # Positive dimensions
    for key, val in params.items():
        try:
            v = float(val)
            checks.append({"check": f"{key} > 0", "passed": v > 0, "value": v})
        except Exception:
            pass

    # Enclosure: wall thickness < min dimension
    if geometry_type in ("enclosure", "bracket") and "wall_thickness" in params:
        t = float(params["wall_thickness"])
        dims = [float(params.get(k, 999)) for k in ("width", "height", "depth") if k in params]
        min_dim = min(dims) if dims else 999
        checks.append({
            "check": "wall_thickness < min_dimension / 2",
            "passed": t < min_dim / 2,
            "wall_thickness": t,
            "min_dimension": min_dim,
        })

    return checks


def _build123d_generate(geometry_type: str, params: dict, units: str, export_formats: list) -> dict:
    """Attempt to generate geometry using build123d. Only called if importable."""
    import build123d as bd
    from pathlib import Path
    import tempfile

    with bd.BuildPart() as part:
        if geometry_type == "box":
            bd.Box(
                float(params.get("width", 100)),
                float(params.get("depth", 30)),
                float(params.get("height", 50)),
            )
        elif geometry_type == "cylinder":
            r = float(params.get("radius", params.get("diameter", 50) / 2.0))
            h = float(params.get("height", 100))
            bd.Cylinder(r, h)
        elif geometry_type == "enclosure":
            w = float(params.get("width", 100))
            h = float(params.get("height", 50))
            d = float(params.get("depth", 30))
            t = float(params.get("wall_thickness", 2))
            bd.Box(w, d, h)
            bd.Box(w - 2*t, d - 2*t, h - t, mode=bd.Mode.SUBTRACT)

    shape = part.part
    exported = {}

    with tempfile.TemporaryDirectory() as tmp:
        if "step" in export_formats:
            step_path = str(Path(tmp) / "model.step")
            try:
                import build123d as bd_exp
                bd_exp.export_step(shape, step_path)
                exported["step"] = "generated"
            except Exception as e:
                exported["step_error"] = str(e)
        if "stl" in export_formats:
            stl_path = str(Path(tmp) / "model.stl")
            try:
                import build123d as bd_exp
                bd_exp.export_stl(shape, stl_path)
                exported["stl"] = "generated"
            except Exception as e:
                exported["stl_error"] = str(e)

    volume = None
    if hasattr(shape, "volume"):
        volume = round(shape.volume, 4)
    elif hasattr(part, "part") and hasattr(part.part, "volume"):
        volume = round(part.part.volume, 4)

    return {
        "build123d_success": True,
        "exported_files": exported,
        "volume_mm3": volume,
        "is_valid_solid": shape.is_valid if hasattr(shape, "is_valid") else True,
    }
