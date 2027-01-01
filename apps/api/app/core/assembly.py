"""Editable v1 assembly with opt-in linear network and board extensions."""
from graphlib import TopologicalSorter
from typing import Annotated, Literal
from pydantic import Field, model_validator
from .contracts import Strict, Charge, Divider, Enclosure, PRESETS, Positive, Fraction

Ref = Annotated[str, Field(pattern=r"^[A-Z][A-Z0-9_]{0,15}$")]
PARTS = {
    "source": ("V", ["+", "-"]), "ground": ("reference", ["0"]),
    "resistor": ("kΩ", ["1", "2"]), "capacitor": ("µF", ["1", "2"]),
    "load": ("kΩ", ["1","2"]), "connector": ("port", ["1","2"])
}
CATALOGUE = {kind: dict(id=kind, unit=unit, terminals=pins, source="Synthetic ideal parts v1",
                        dimensions=None, review="development only") for kind,(unit,pins) in PARTS.items()}
for kind, row in CATALOGUE.items():
    row.update(version="ideal.2", rating=None, footprint=None,
               roles={"source":["positive","negative"],"ground":["reference"],
                      "connector":["contact A","contact B"]}.get(kind,["in","out"]),
               polarity=kind=="source", tolerance="[0,1)" if kind in ("resistor","load","capacitor") else "fixed",
               range=[-1000,1000] if kind=="source" else [0,0] if kind in ("ground","connector") else [.01,10000],
               models=["linear.v1"] if kind!="connector" else ["open port"])
SCOPE = "Centred horizontally, fixed orientation, bottom on the cavity floor. Synthetic envelope only. No connector, mounting, cable, heat or physical validation."


class Component(Strict):
    ref: Ref
    kind: Literal["source","ground","resistor","capacitor","load","connector"]
    values: list[float] = Field(min_length=1,max_length=32)
    tolerance: Fraction
    rotation: Literal[0,90,180,270] = 0
    x: float = Field(ge=35,le=765)
    y: float = Field(ge=35,le=445)

    @model_validator(mode="after")
    def physical_values(self):
        if len(set(self.values))!=len(self.values):
            raise ValueError("Duplicate choices")
        if self.kind!="resistor" and len(self.values)!=1:
            raise ValueError("Only resistance can have choices")
        if self.kind in ("ground","connector") and self.values!=[0]:
            raise ValueError("Ground must be zero")
        if self.kind in ("source","ground","connector") and (self.tolerance or abs(self.values[0])>1000):
            raise ValueError("Only fixed ideal sources are supported")
        if self.kind in ("resistor","capacitor","load") and not all(.01<=v<=10000 for v in self.values):
            raise ValueError("Use 0.01 to 10000 in catalogue units")
        return self


class Connection(Strict):
    pin: str = Field(pattern=r"^[A-Z][A-Z0-9_]{0,15}\.[012+\-]$")
    net: Ref


class Board(Strict):
    length: Positive
    width: Positive
    height: Positive
    clearance: Positive


class Target(Strict):
    lower_V: float
    upper_V: float
    at_ms: Positive
    duration_ms: Positive
    initial_V: float = Field(ge=-1000,le=1000)

    @model_validator(mode="after")
    def ordered(self):
        if self.lower_V>=self.upper_V or self.at_ms>self.duration_ms:
            raise ValueError("Order voltage bounds and measure within duration")
        return self


from .layout import Layout


class Thermal(Strict):
    ambient_C: float | None = Field(default=None,ge=-273.15,le=1000)
    resistance_K_W: Positive | None = None
    limit_C: float | None = Field(default=None,ge=-273.15,le=10000)


class Band(Strict):
    low: float
    high: float

    @model_validator(mode="after")
    def ordered(self):
        if self.low>=self.high:
            raise ValueError("Order the DC requirement bounds")
        return self


class Assembly(Strict):
    dc_band: Band | None = None
    thermal: Thermal | None = None
    layout: Layout | None = None
    schema_version: Literal["1.0"] = "1.0"
    enclosure: Enclosure | None = None
    board: Board | None = None
    parts: list[Component] = Field(default_factory=list,max_length=32)
    pins: list[Connection] = Field(default_factory=list,max_length=64)
    linear: bool = False
    duration_ms: Positive | None = None
    target: Target | None = None

    @model_validator(mode="after")
    def references(self):
        if self.layout and len({p.ref for p in self.layout.places})!=len(self.layout.places):
            raise ValueError("Duplicate placement")
        valid = {p.ref+"."+terminal for p in self.parts for terminal in PARTS[p.kind][1]}
        if len(self.parts)!=len({p.ref for p in self.parts}):
            raise ValueError("Duplicate component reference")
        if len(self.pins)!=len({p.pin for p in self.pins}):
            raise ValueError("Each pin belongs to one net")
        if any(p.pin not in valid for p in self.pins) or self.board and not self.enclosure:
            raise ValueError("Dangling pin or board without enclosure")
        return self


def template(kind: str = "sensor") -> Assembly:
    if kind=="blank":
        return Assembly()
    divider = kind=="divider"
    parts = [Component(ref=ref,kind=k,values=values,tolerance=tol,x=x,y=y) for ref,k,values,tol,x,y in [
        ("V1","source",[5],0,150,230),("R1","resistor",[10] if divider else [10,12,15,18],0 if divider else .01,390,110),
        ("R2" if divider else "C1","resistor" if divider else "capacitor",[10],0 if divider else .05,640,230),
        ("GND","ground",[0],0,390,370)]]
    return Assembly(enclosure=PRESETS[0].model_copy(deep=True) if kind=="sensor" else None,
        board=Board(length=70,width=40,height=12,clearance=2) if kind=="sensor" else None,
        target=None if divider else Target(lower_V=3,upper_V=3.3,at_ms=150,duration_ms=600,initial_V=0),
        parts=parts,pins=[Connection(pin=pin,net=net) for pin,net in zip(
            ["V1.+","V1.-","R1.1","R1.2",parts[2].ref+".1",parts[2].ref+".2","GND.0"],
            ["VIN","RETURN","VIN","OUT","OUT","RETURN","RETURN"],strict=True)])


def circuit(a: Assembly) -> Charge | Divider:
    if any(p.kind in ("load","connector") for p in a.parts):
        raise ValueError("Requires linear network model")
    nets = {c.pin:c.net for c in a.pins}
    def net(part: Component, terminal: str) -> str:
        pin=part.ref+"."+terminal
        if pin not in nets:
            raise ValueError("Disconnected pin "+pin)
        return nets[pin]
    def unique(kind: str) -> Component:
        matches=[p for p in a.parts if p.kind==kind]
        if len(matches)!=1:
            raise ValueError("Provide exactly one "+kind)
        return matches[0]
    source=unique("source")
    common=net(unique("ground"),"0")
    high=net(source,"+")
    if common!=net(source,"-"):
        raise ValueError("Missing source return to ground")
    if high==common:
        raise ValueError("Short between supply and return")
    passive=[p for p in a.parts if p.kind in ("resistor","capacitor")]
    if len(passive)!=2:
        raise ValueError("Only a series RC or unloaded divider is supported")
    def ends(p):
        pair={net(p,"1"),net(p,"2")}
        if len(pair)!=2:
            raise ValueError("Short across "+p.ref)
        return pair
    middle=set(nets.values())-{high,common}
    ordered=sorted(passive,key=lambda p:high not in ends(p))
    top,bottom=ordered
    if len(middle)!=1 or ends(top)!=middle|{high} or ends(bottom)!=middle|{common} or top.kind!="resistor":
        raise ValueError("Connect supply through R to the output and output through C or R to return")
    if bottom.kind=="resistor":
        if a.target or any(len(p.values)!=1 or p.tolerance for p in ordered):
            raise ValueError("A divider needs two fixed resistances without RC targets or tolerances")
        return Divider(model_id="divider.v1",supply_V=source.values[0],top_kohm=top.values[0],bottom_kohm=bottom.values[0])
    t=a.target
    if not t:
        raise ValueError("Specify voltage and time requirements")
    return Charge(model_id="rc_charge.v1",Vs=source.values[0],V0=t.initial_V,C=bottom.values[0],
        unit="µF", R=top.values,resistance_unit="kΩ",tolerance_R=top.tolerance,tolerance_C=bottom.tolerance,
        at_ms=t.at_ms,duration_ms=t.duration_ms,lower_V=t.lower_V,upper_V=t.upper_V)


def order(graph: dict[str,list[str]]) -> list[str]:
    if any(parent not in graph for parents in graph.values() for parent in parents):
        raise ValueError("Missing dependency")
    return list(TopologicalSorter(graph).static_order())


def inspect(a: Assembly) -> dict:
    designs, errors, graph = {}, {}, {}
    if a.enclosure:
        designs["enclosure"]=a.enclosure.model_dump()
        graph["enclosure"]=[]
    if a.parts or a.target:
        graph["circuit"]=[]
        try:
            if a.linear:
                from .linear import compile_network
                designs["circuit"]=compile_network(a).model_dump()
            else:
                designs["circuit"]=circuit(a).model_dump()
        except ValueError as exc:
            errors["circuit"]=str(exc).splitlines()[0] if not hasattr(exc,"errors") else exc.errors()[0]["msg"]
    if a.board:
        graph["fit"]=["enclosure"]
    return dict(designs=designs,errors=errors,dependencies=graph,order=order(graph),placement=SCOPE)


def fit(board: Board, cavity: list[float]) -> dict:
    x,y,z=cavity
    observed=[(x-board.length)/2,(y-board.width)/2,z-board.height]
    passed=min(observed[:2])>=board.clearance and observed[2]>=0
    return dict(clearance_mm=observed,required_mm=board.clearance,verdict="pass" if passed else "fail",
                cavity_mm=cavity,placement=SCOPE)
