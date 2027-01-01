"""Run a fresh API in a child interpreter so the owner's DB cannot be selected."""
import os
from pathlib import Path
import subprocess
import sys

api = Path(__file__).resolve().parents[2]/"apps/api"
sys.path.insert(0,str(api))
from app.core.planning import coordinate, propose, impact
from app.core.assembly import Assembly, template

SENSOR = "Build an open-top sensor enclosure 80 × 50 × 30 mm with 2 mm walls and floor, a centred 70 × 40 × 12 mm board with 2 mm side clearance, and an ideal 5 V RC circuit. Start at 0 V, use 10 µF and choose from 10, 12, 15 or 18 kΩ. Allow ±1% R and ±5% C. Target 3.00–3.30 V at 150 ms and simulate 600 ms."
SOLAR = "I need a step-down transistor so my small solar panel generates more electricity."


def test_builder_quantities_are_bound():
    text = SENSOR.replace("80 ×","90 ×").replace("10 µF","12 µF")
    candidate = propose(coordinate(text,"offline",{}),Assembly()).assembly
    assert candidate.parts[2].values==[12] and candidate.enclosure.length==90
    assert coordinate(SENSOR.replace(" µF",""),"offline",{}).operations[0].action=="clarify"


def test_impact_preserves_physics_on_layout():
    a = template()
    b = a.model_copy(deep=True)
    b.parts[0].x+=30
    assert impact(a,b,{}).affected==[]
    b.parts[2].values=[11]
    assert impact(a,b,{}).affected==["circuit"]


def test_builder_transport_and_history(tmp_path):
    env = os.environ | dict(DATABASE_URL="sqlite:///"+(tmp_path/"chat.sqlite").as_posix(),
        CORE_STORE=str(tmp_path/"private"),PYTHONUTF8="1",RAYNEOPS_AI_API_KEY="",
        RAYNEOPS_AI_CHAT_MODEL="rayneops-gem",RAYNEOPS_AI_BASE_URL="",CORE_SECONDS="30")
    subprocess.run([sys.executable,str(Path(__file__).with_name("builder_journey.py")),str(tmp_path)],
                   cwd=api,check=True,env=env,timeout=480)


def test_clarification_is_role_limited():
    from app.core.planning import continuation
    text = continuation("Set board length","74 mm")
    assert propose(coordinate(text,"offline",{}),template()).assembly.board.length==74
    assert continuation("Set board length","74 V")=="74 V"
    assert continuation("change something","74 mm")=="74 mm"
    assert continuation("Build an open-top enclosure","80 × 50 × 30 mm with 2 mm walls and floor").startswith("Create")
