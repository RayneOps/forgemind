"""Engineer v1. Only validated data crosses into the existing assembly compiler."""
from graphlib import TopologicalSorter
from typing import Annotated, Literal
from pydantic import Field, TypeAdapter
from .contracts import Strict, Positive
from .assembly import Assembly, Ref, Board, Component, Connection, inspect
from .layout import Pin
from .pcb import derive, inspect_board
from .synthesis import construct, Requirements
from .linear import compile_network
from .intent import authorize, check_result

Name = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,24}$")]
Note = Annotated[str, Field(min_length=1,max_length=240)]


class Step(Strict):
    id: Name
    after: list[Name] = Field(default_factory=list,max_length=24)


class Divider(Step):
    action: Literal["loaded","divider"]
    volts: float
    kohm: list[Positive] = Field(min_length=2,max_length=3)


class Add(Step):
    action: Literal["add"]
    ref: Ref
    kind: Literal["source","ground","load","resistor","capacitor","connector"]
    value: float


class Value(Step):
    action: Literal["value"]
    ref: Ref
    value: float


class Wire(Step):
    action: Literal["wire"]
    pin: Pin
    net: Ref


class Disconnect(Step):
    action: Literal["disconnect"]
    pin: Pin


class Remove(Step):
    action: Literal["remove"]
    ref: Ref


class Size(Step):
    action: Literal["size","set","change","resize"]
    field: Literal["board.length","board.width","board.height","board.clearance",
                   "enclosure.length","enclosure.width","enclosure.height","enclosure.wall","enclosure.floor"]
    mm: Positive


class MakeBoard(Step):
    action: Literal["board"]
    dimensions: Board


class Shell(Step):
    action: Literal["shell"]
    length: Positive
    width: Positive
    height: Positive
    wall: Positive
    floor: Positive


class Place(Step):
    action: Literal["place"]
    ref: Ref
    x: Positive
    y: Positive


class Route(Step):
    action: Literal["route"]


class Check(Step):
    action: Literal["check"]
    name: Literal["dc","fit","enclosure","routing"]


Action = Annotated[Divider|Add|Value|Wire|Disconnect|Remove|Size|MakeBoard|Shell|Place|Route|Check,
                   Field(discriminator="action")]


class Proposal(Strict):
    version: Literal["engineer.1"]
    rationale: Note
    assumptions: list[Note] = Field(default_factory=list,max_length=8)


class Inquiry(Proposal):
    kind: Literal["brief","clarify"]
    missing: list[Note] = Field(min_length=1,max_length=6)


class Evidence(Proposal):
    kind: Literal["question"]


class Mutation(Proposal):
    kind: Literal["design","edit"]
    operations: list[Action] = Field(min_length=1,max_length=96)


schema = TypeAdapter(Annotated[Inquiry|Evidence|Mutation,Field(discriminator="kind")])


def ordered(plan: Mutation):
    steps={s.id:s for s in plan.operations}
    if len(steps)!=len(plan.operations) or any(set(s.after)-steps.keys() for s in steps.values()):
        raise ValueError("Use unique step IDs and existing dependencies.")
    graph=TopologicalSorter({k:s.after for k,s in steps.items()})
    try:
        order=list(graph.static_order())
    except ValueError:
        raise ValueError("Circular operation dependencies.") from None
    # Stable order for unrelated actions. Keep a disconnect before a following wire.
    pending=set(order)
    result=[]
    while pending:
        key=next(k for k,s in steps.items() if k in pending and not pending.intersection(s.after))
        result.append(steps[key])
        pending.remove(key)
    return result


def compile_plan(plan: Proposal, prompt: str, base: Assembly) -> Assembly | None:
    authorize(plan,prompt,base)
    if not isinstance(plan,Mutation):
        return None
    data=base.model_dump()
    parts={p["ref"]:p for p in data["parts"]}
    pins={p["pin"]:p["net"] for p in data["pins"]}
    locks={p.ref for p in base.layout.places if p.locked} if base.layout else set()
    steps=ordered(plan)
    if not any(not isinstance(s,Check) for s in steps):
        raise ValueError("Ask an evidence question or run checks on the saved revision.")
    positions=[]
    for s in steps:
        ref=getattr(s,"ref",getattr(s,"pin","").split(".")[0])
        if ref in locks:
            raise ValueError("Locked part. Keep it fixed or unlock it in Board before proposing this edit.")
        if isinstance(s,Divider):
            if parts or len(s.kohm)!=(3 if s.action=="loaded" else 2):
                raise ValueError("Cannot replace existing parts or change divider roles.")
            circuit=construct(Requirements(topology=s.action,volts=s.volts,kohm=s.kohm),base)
            parts={p.ref:p.model_dump() for p in circuit.parts}
            pins={p.pin:p.net for p in circuit.pins}
            data["linear"]=True
        elif isinstance(s,Add):
            if ref in parts:
                raise ValueError("Duplicate reference.")
            i=len(parts)
            parts[ref]=Component(ref=ref,kind=s.kind,values=[s.value],tolerance=0,
                                 x=75+95*(i%8),y=75+105*(i//8)).model_dump()
            data["linear"]=True
        elif isinstance(s,Size):
            area,key=s.field.split(".")
            if not data[area]:
                raise ValueError("Select an existing dimension.")
            data[area][key]=s.mm
        elif isinstance(s,MakeBoard):
            if data["board"]:
                raise ValueError("Edit existing board dimensions individually.")
            data["board"]=s.dimensions.model_dump()
        elif isinstance(s,Shell):
            if data["enclosure"]:
                raise ValueError("Edit existing shell dimensions individually.")
            data["enclosure"]=dict(model_id="enclosure.v1",geometry="open_top",unit="mm",
                formats=["step","stl"],**s.model_dump(include={"length","width","height","wall","floor"}))
        elif ref and ref not in parts:
            raise ValueError("Unknown component.")
        elif isinstance(s,Value):
            parts[ref]["values"]=[s.value]
        elif isinstance(s,Wire):
            if s.pin in pins:
                raise ValueError("Disconnect the pin before rewiring.")
            pins[s.pin]=s.net
        elif isinstance(s,Disconnect):
            if not pins.pop(s.pin,None):
                raise ValueError("Pin is not connected.")
        elif isinstance(s,Remove):
            del parts[ref]
            pins={k:v for k,v in pins.items() if not k.startswith(ref+".")}
        elif isinstance(s,Place):
            positions.append(s)
    data.update(parts=list(parts.values()),pins=[Connection(pin=k,net=v).model_dump() for k,v in pins.items()])
    a=Assembly.model_validate(data)
    route=any(isinstance(s,Route) for s in steps)
    if positions or route or (a.board and a.parts and not base.board):
        if not a.board or not a.parts:
            raise ValueError("Placement requires a board and parts.")
        a.layout=derive(a)
        for move in positions:
            pos=next((p for p in a.layout.places if p.ref==move.ref),None)
            if not pos or move.x>a.board.length or move.y>a.board.width:
                raise ValueError("Placement outside board.")
            pos.x,pos.y=move.x,move.y
        if route:
            from .layout import Layout
            a.layout=Layout.model_validate(inspect_board(a,True)["layout"])
    if a.layout and a.board:
        a.layout=derive(a)
    if a.linear:
        compile_network(a)
    if inspect(a)["errors"]:
        raise ValueError("Check graph connectivity and supported analysis.")
    check_result(prompt,a,steps)
    return a
