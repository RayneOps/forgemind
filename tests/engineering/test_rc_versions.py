"""Parity and archive tests use the shipped contracts and original fixtures."""
import json
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"apps/api"))
from app.core.charge import solve, SCALAR, BATCH
from app.core.contracts import PRESETS, Charge
from app.core.package import export
from app.core.replay import replay


def design(**changes) -> Charge:
    return Charge.model_validate(PRESETS[1].model_dump() | changes)


@pytest.mark.parametrize("changes", [
    {}, dict(lower_V=3.15,upper_V=3.17), dict(at_ms=151.4),
    dict(lower_V=3.052617), dict(Vs=0,V0=5), dict(V0=5),
    dict(R=[15],tolerance_C=0,tolerance_R=0,at_ms=600),
])
def test_batch_matches_scalar_and_all_analytical_traces(changes):
    d = design(**changes)
    start = time.perf_counter()
    left = solve(d, SCALAR)
    split = time.perf_counter()
    right = solve(d, BATCH)
    print(changes, "scalar", split-start, "batch", time.perf_counter()-split, flush=True)
    for key in ("selected","closest","verdict","numerical"):
        assert left[key] == right[key]
    for a,b in zip(left["cases"],right["cases"],strict=True):
        for key in ("case","corner","outcome","kOhm","R_ohm","C_F","tau_s","reference_V"):
            assert a[key] == b[key]
        for key in ("V","refined_V","current_A","error_V","margin_V","trace"):
            np.testing.assert_allclose(a[key],b[key],atol=1e-6,rtol=0)
        t = np.linspace(0,d.duration_ms/1000,121)
        expected = d.Vs + (d.V0-d.Vs)*np.exp(-t/b["tau_s"])
        np.testing.assert_allclose(b["trace"],expected,atol=1e-6,rtol=0)
        assert abs(b["V"]-b["reference_V"]) <= 1e-6


def test_budget_and_candidate_limits():
    assert design(R=[1],tolerance_R=0,tolerance_C=0,duration_ms=1000)
    for change in (dict(R=[10,10]),dict(R=list(range(1,34))),dict(C=0),
                   dict(R=[1],tolerance_R=0,tolerance_C=0,duration_ms=1000.1)):
        with pytest.raises(ValueError):
            design(**change)


def test_archive_selects_version_independently_of_environment(tmp_path,monkeypatch):
    monkeypatch.setenv("CORE_RC_SOLVER", BATCH)
    for name in ("example","narrow"):
        assert replay(ROOT/"docs/demo"/(name+".zip"))["solver_version"] == SCALAR
    d = design(at_ms=151.4)
    result = solve(d,BATCH)
    path = tmp_path/"batch.zip"
    export(path,{"design":d.model_dump()},result,{})
    monkeypatch.setenv("CORE_RC_SOLVER", SCALAR)
    assert replay(path)["solver_version"] == BATCH
    for key in ("solver_version","settings_version","checksum"):
        bad = tmp_path/(key+".zip")
        with zipfile.ZipFile(path) as source, zipfile.ZipFile(bad,"w") as target:
            for name in source.namelist():
                data = source.read(name)
                if name=="manifest.json" and key!="checksum":
                    data = json.dumps(json.loads(data)|{key:"unknown"})
                if name=="checks.json" and key=="checksum":
                    data = b"[]"
                target.writestr(name,data)
        with pytest.raises(ValueError):
            replay(bad)
