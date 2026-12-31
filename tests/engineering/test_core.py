"""Synthetic user only. Use a fresh DB before importing the application."""
import sys,os
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"apps/api"))
from app.core.contracts import PRESETS,validate
from app.core.geometry import mesh

@pytest.mark.parametrize("changes",[{"wall":0},{"floor":30},{"unit":"in"},{"width":float("inf")},{"length":3}])
def test_bad_shell_rejected(changes):
    with pytest.raises(ValueError):
        validate(PRESETS[0].model_dump()|changes)

def test_corrupt_mesh_rejected():
    with pytest.raises(ValueError):
        mesh(bytes(84),PRESETS[0])

def test_invalid_rc_rejected():
    data=PRESETS[1].model_dump()
    for changes in ({"at_ms":700},{"model_id":"oscillator"},{"script":"extra"},{"tolerance_R":-.1}):
        with pytest.raises(ValueError):
            validate(data|changes)
    del data["tolerance_C"]
    with pytest.raises(ValueError):
        validate(data)

def test_charge_discharge_and_constant():
    from app.core.charge import integrate
    for start,end in [(0,5),(5,0),(5,5)]:
        d=PRESETS[1].model_copy(update=dict(V0=start,Vs=end,at_ms=100,duration_ms=3000))
        v,t=integrate(d,.1,False)
        assert t[0]==start and abs(t[-1]-end)<1e-6
        assert all((b-a)*(end-start)>=-1e-10 for a,b in zip(t,t[1:]))
        assert v==pytest.approx(3.16060279414 if start==0 else 5-3.16060279414 if end==0 else 5,abs=1e-6)

def test_missing_cross_compiler_is_unavailable(monkeypatch):
    from app.workers import firmware_worker as fw
    monkeypatch.setattr(fw.shutil,"which",lambda _:None)
    assert fw.compile_firmware(dict(board="stm32f4",language="c"))["verification_state"]=="unavailable"

def test_private_revision_journey(tmp_path):
    import subprocess
    env=os.environ.copy()
    env.update(DATABASE_URL=f"sqlite:///{tmp_path.as_posix()}/test.sqlite",CORE_STORE=str(tmp_path),PYTHONUTF8="1")
    subprocess.run([sys.executable,str(Path(__file__).with_name("journey.py")),str(tmp_path)],
        cwd=Path(__file__).resolve().parents[2]/"apps/api",env=env,check=True,timeout=750)

def test_upgrade_preserves_existing_user(tmp_path):
    import subprocess
    env=os.environ.copy()
    env["DATABASE_URL"]=f"sqlite:///{tmp_path.as_posix()}/upgrade.sqlite"
    code="""
from app.models import User,Base
from app.database import engine,SessionLocal,init_db
Base.metadata.create_all(engine)
with SessionLocal() as db:
    db.add(User(name='Sample',email='sample@example.com',hashed_password='unused'))
    db.commit()
init_db()
from app.core.records import Revision
with SessionLocal() as db:
    assert db.query(User).one().name=='Sample'
    assert db.query(Revision).count()==0
"""
    subprocess.run([sys.executable,"-c",code],cwd=Path(__file__).resolve().parents[2]/"apps/api",env=env,check=True,timeout=180)

def test_stage_cycle_rejected_and_dependants_fail():
    from graphlib import CycleError
    from app.core.workflow import stages
    states={}
    with pytest.raises(CycleError):
        stages({"build":("read",),"read":("build",)}, {}, states)
    with pytest.raises(ZeroDivisionError):
        stages({"read":("build",),"build":()}, {"build":lambda:1/0,"read":lambda:None}, states)
    assert states=={"build":"failed","read":"dependency_failed"}

def test_provider_double_only_accepts_confirmed_constraints():
    import json
    from app.core.proposal import corroborate
    d=PRESETS[1]
    data=d.model_dump()
    spans=dict(Vs="5 V step",V0="initially 0 V",C="10 µF",R="10, 12, 15 or 18 kΩ",
               tolerance_R="1% resistance",tolerance_C="5% capacitance",at_ms="at 150 ms",
               duration_ms="simulate for 600 ms",lower_V="3.00–3.30 V",upper_V="3.00–3.30 V")
    request="; ".join(dict.fromkeys(spans.values()))
    draft=dict(status="draft",design=data,source_id="request",spans=spans)
    assert corroborate(request,d,lambda *_:json.dumps(draft)).status=="draft"
    for bad in ["{",json.dumps(draft)+" code",json.dumps(draft|dict(output=1)),
                json.dumps(draft|dict(source_id="invented")),json.dumps(draft|dict(design=data|dict(lower_V=2)))]:
        assert corroborate(request,d,lambda *_:bad).status=="needs clarification"

def test_corner_predictions_ranking_and_equal_time_constants():
    from app.core.charge import solve,evaluate
    design=PRESETS[1]
    result=solve(design)
    assert result["selected"]==15 and len(result["cases"])==20
    expected=[
        (3.784676,3.884349,3.985352),
        (3.461591,3.567476,3.676397),
        (3.052617,3.160603,3.273366),
        (2.721209,2.827009,2.938602),
    ]
    for i,oracle in enumerate(expected):
        values=[case["V"] for case in result["cases"][5*i:5*i+5]]
        assert (min(values),values[0],max(values))==pytest.approx(oracle,abs=1e-6)
    other=design.model_copy(update=dict(C=5))
    assert evaluate(other,20,0,0,0)["V"]==pytest.approx(result["cases"][0]["V"],abs=1e-6)
    narrow=solve(design.model_copy(update=dict(lower_V=3.15,upper_V=3.17)))
    assert narrow["selected"] is None and narrow["closest"]==15 and narrow["verdict"]=="fail"
    assert narrow["cases"][10]["outcome"]=="pass"
    assert {item["outcome"] for item in narrow["cases"][10:15]}=={"pass","above","below"}

def test_boundary_is_inconclusive():
    from app.core.charge import solve
    result=solve(PRESETS[1].model_copy(update=dict(R=[15],lower_V=3.16060279414)))
    assert result["numerical"]==result["verdict"]=="inconclusive"
