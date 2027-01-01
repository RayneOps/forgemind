"""Validate archive membership and checksums, then replay only known solver versions."""
import csv
import io
import json
import math
import sys
import zipfile
from pathlib import Path
from .package import digest
from .contracts import Charge, Development, validate
from .charge import SCALAR, SETTINGS, solve


def close(actual: float, expected: float, tolerance: float = 1e-6) -> None:
    if not math.isclose(actual, expected, rel_tol=0, abs_tol=tolerance):
        raise ValueError("Sample changed")


def replay_charge(z: zipfile.ZipFile, design: Charge, manifest: dict) -> dict:
    if "solver_version" not in manifest and "settings_version" not in manifest:
        version = SCALAR
    elif manifest.get("settings_version") == SETTINGS and "solver_version" in manifest:
        version = manifest["solver_version"]
    else:
        raise ValueError("Unknown settings version")
    result = solve(design, version)
    checks = json.loads(z.read("checks.json"))
    for i, (case, saved) in enumerate(zip(result["cases"], checks, strict=True), 1):
        if set(saved) != set(case)-{"trace"}:
            raise ValueError("Case schema changed")
        for field, value in saved.items():
            if field in {"V","refined_V","reference_V","error_V","margin_V","current_A"}:
                close(case[field], value, 1e-6/case["R_ohm"] if field=="current_A" else 1e-6)
            elif case[field] != value:
                raise ValueError("Case identity or outcome changed")
        reader = csv.reader(io.StringIO(z.read(f"traces/{i}.csv").decode()))
        if next(reader) != ["ms", "V"]:
            raise ValueError("Trace units changed")
        for j, ((t, v), expected) in enumerate(zip(reader, case["trace"], strict=True)):
            close(float(t), j*design.duration_ms/120, 1e-10)
            close(float(v), expected)
    return result


def replay_development(z: zipfile.ZipFile, design: Development, manifest: dict) -> dict:
    from .development import simulate
    if manifest.get("solver_version")!=design.model_id or manifest.get("settings_version")!="development.v1":
        raise ValueError("Unknown development solver")
    result = simulate(design)
    for name, key in (("checks","verification"),("metrics","metrics")):
        saved = json.loads(z.read(name+".json"))
        if saved.keys()!=result[key].keys():
            raise ValueError("Measurement set changed")
        for field, value in result[key].items():
            if isinstance(value,str):
                if saved[field]!=value:
                    raise ValueError("Unit changed")
            else:
                close(saved[field], value)
    series = result["series"]
    if series:
        reader = csv.reader(io.StringIO(z.read("trace.csv").decode()))
        if next(reader) != ["time_s",series["unit"]]:
            raise ValueError("Trace labels changed")
        for (t,v), time_s, value in zip(reader,series["time_s"],series["values"],strict=True):
            close(float(t), time_s)
            close(float(v), value)
    return result


def replay(path: str | Path) -> dict:
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        if len(names)!=len(z.infolist()) or sum(i.file_size for i in z.infolist())>16_000_000:
            raise ValueError("Duplicate entry or archive too large")
        manifest = json.loads(z.read("manifest.json"))
        if names-{"manifest.json"} != set(manifest["hashes"]):
            raise ValueError("Unexpected or missing payload")
        for name, checksum in manifest["hashes"].items():
            if digest(z.read(name)) != checksum:
                raise ValueError("Corrupt payload")
        design = validate(json.loads(z.read("design.json"))["design"])
        if isinstance(design, Charge):
            result = replay_charge(z, design, manifest)
        elif design.model_id=="linear.v1":
            from .linear import solve
            result=solve(design)
            saved=json.loads(z.read("linear.json"))
            for name in ("metrics","nodes_V","current_A","power_W"):
                for key,value in result[name].items():
                    close(saved[name][key],value)
            for prior,row in zip(saved["trace_ms_V"],result["trace_ms_V"],strict=True):
                for x,y in zip(prior,row,strict=True):
                    close(x,y)
        elif isinstance(design, Development):
            result = replay_development(z, design, manifest)
        else:
            raise ValueError("Unsupported replay model")
        for key in ("selected","verdict","numerical","closest"):
            if result.get(key) != manifest.get(key):
                raise ValueError("Decision changed")
        print(result["verdict"], result.get("selected"), len(result.get("cases", [])))
        return result


if __name__=="__main__":
    replay(sys.argv[1])
