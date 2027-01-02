import sys
from pathlib import Path
import pytest
from pydantic import ValidationError

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"apps/api"))
from app.core.engineer import schema, compile_plan
from app.core.assembly import template, Assembly
from app.core.pcb import derive
from app.core.linear import compile_network,solve
from app.core.inference import feedback

LOADED="Build a loaded divider with 5 V, upper 2200 ohms, lower 3.3 kohm and load 4700 ohms"
GRAPH=("Build a 5 V source feeding R1 1 kΩ and R2 2 kΩ in series to OUT, with R3 3 kΩ and R4 6 kΩ "
       "both from OUT to ground. Use a centred 70 × 40 × 8 mm board, 2 mm clearance, open shell "
       "80 × 50 × 30 mm with 2 mm walls and floor")
PAIR="Set board width to 37 mm, then change enclosure length to 92 mm"


def proposal(steps,kind="design"):
    return schema.validate_python(dict(version="engineer.1",kind=kind,rationale="Synthetic",
        operations=[dict(id=str(i),**s) for i,s in enumerate(steps)]))


def graph():
    steps=[]
    for ref,kind,value,pins,nets in [
        ("V1","source",5,"+-",["VIN","G"]),("GND","ground",0,"0",["G"]),
        ("R1","resistor",1,"12",["VIN","MID"]),("R2","resistor",2,"12",["MID","OUT"]),
        ("R3","resistor",3,"12",["OUT","G"]),("R4","resistor",6,"12",["OUT","G"])]:
        steps.append(dict(action="add",kind=kind,ref=ref,value=value))
        steps.extend(dict(action="wire",pin=ref+"."+p,net=n) for p,n in zip(pins,nets))
    steps.extend([dict(action="board",dimensions=dict(length=70,width=40,height=8,clearance=2)),
                 dict(action="shell",length=80,width=50,height=30,wall=2,floor=2)])
    return steps


def test_graph():
    a=compile_plan(proposal(graph()),GRAPH,Assembly())
    assert solve(compile_network(a))["nodes_V"]["OUT"]==pytest.approx(2)
    assert a.board.width==40 and len(a.layout.places)==6
    a.layout.places[2].locked=True
    with pytest.raises(ValueError,match="Locked"):
        compile_plan(proposal([dict(action="value",ref="R1",value=3)],"edit"),"Change R1 to 3 kohm",a)


@pytest.mark.parametrize("n",[37,41,53])
def test_paired(n):
    a=template()
    steps=[dict(action="set",field="board.width",mm=n),dict(action="set",field="enclosure.length",mm=92)]
    text=PAIR.replace("37",str(n))
    b=compile_plan(proposal(steps,"edit"),text,a)
    assert (b.board.width,b.enclosure.length,b.parts)==(n,92,a.parts)
    for bad in [steps[:1],[steps[0]|dict(mm=92),steps[1]|dict(mm=n)],[steps[0]|dict(after=["1"]),steps[1]|dict(after=["0"])]]:
        with pytest.raises(ValueError):
            compile_plan(proposal(bad,"edit"),text,a)
    step=dict(action="resize",field="board.length",mm=74)
    assert compile_plan(proposal([step],"edit"),"Adjust PCB length to 7.4 cm",a).board.length==74
    with pytest.raises(ValueError):
        compile_plan(proposal([step],"edit"),"Do not set board length to 74 mm",a)


def test_loaded():
    steps=[dict(action="loaded",volts=5,kohm=[2.2,3.3,4.7])]
    a=compile_plan(proposal(steps),LOADED,Assembly())
    r=1/(1/3.3+1/4.7)
    assert solve(compile_network(a))["nodes_V"]["OUT"]==pytest.approx(5*r/(2.2+r))
    with pytest.raises(ValueError):
        compile_plan(proposal(steps),"Build a loaded divider with 5 V and an upper 1 kohm",Assembly())
    for bad in [None,"2",2,[True,3,4]]:
        with pytest.raises(ValidationError) as exc:
            proposal([steps[0]|dict(kohm=bad)])
        assert "kohm" in feedback(exc.value)



def test_clarification_and_carry_forward():
    text="Build a loaded divider with 5 V and an upper 1 kohm"
    inquiry=schema.validate_python(dict(version="engineer.1",kind="clarify",rationale="Input missing",
                                        missing=["Lower resistor?","Load resistance?"]))
    assert compile_plan(inquiry,text,Assembly()) is None
    p=proposal([dict(action="loaded",volts=5,kohm=[1,3.3,4.7])])
    a=compile_plan(p,text+"\nLower 3300 ohms and load 4.7 kΩ",Assembly())
    assert [b.value for b in compile_network(a).branches]==[1,3.3,4.7]
    with pytest.raises(ValueError):
        compile_plan(p,text+"\nLower 4700 ohms and load 3.3 kΩ",Assembly())


def test_repair_only_shape(monkeypatch):
    import asyncio,json
    from app.core import inference
    from app.core.conversation import UserTurn
    from app.core.gateway import GatewayError
    monkeypatch.setenv("RAYNEOPS_AI_BASE_URL","http://127.0.0.1:4100/v1")
    monkeypatch.setenv("RAYNEOPS_AI_API_KEY","synthetic")
    monkeypatch.setenv("ENGINEER_REPAIR","1")
    turn=UserTurn(key="fixture",mode="gateway",text=LOADED)
    class Request:
        async def is_disconnected(self):
            return False
    calls=[]
    valid=proposal([dict(action="loaded",volts=5,kohm=[2.2,3.3,4.7])]).model_dump()
    async def respond(client,messages,trace):
        calls.append(messages[-1]["content"])
        data=json.loads(json.dumps(valid))
        if len(calls)==1:
            data["operations"][0]["kohm"]=None
        return json.dumps(data)
    monkeypatch.setattr(inference,"completion",respond)
    result=asyncio.run(inference.infer(LOADED,Assembly(),turn,Request()))
    assert len(calls)==2 and "kohm expected array" in calls[-1] and result[2]["repair"]
    async def reject(client,messages,trace):
        calls.append("denied")
        raise GatewayError(403,"denied")
    monkeypatch.setattr(inference,"completion",reject)
    with pytest.raises(GatewayError):
        asyncio.run(inference.infer(LOADED,Assembly(),turn,Request()))
    assert len(calls)==3



def test_equivalent_roles_and_exclusions():
    p=proposal([dict(action="loaded",volts=5,kohm=[2.2,3.3,4.7])])
    text="Use 5000 mV with a 2.2 kΩ upper resistor, 3300 ohms lower resistor and a 4.7 kΩ load."
    assert compile_plan(p,text,Assembly()).linear
    a=template()
    with pytest.raises(ValueError):
        compile_plan(proposal([dict(action="set",field="board.length",mm=74)],"edit"),
                     "Change board length to 74 mm and remove R1",a)
