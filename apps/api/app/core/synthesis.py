"""Grounded quantities. The server derives every terminal from a named topology."""
import re
from typing import Literal
from pydantic import Field
from .contracts import Strict, Positive
from .assembly import Assembly, Component, Connection, Band


class Requirements(Strict):
    topology: Literal["chain","loaded","divider","disconnect","value","add","connect"]
    catalogue: Literal["resistor","load"] = "resistor"
    volts: float | None = Field(default=None,gt=0,le=1000)
    kohm: list[Positive] = Field(default_factory=list,max_length=12)
    reference: str | None = Field(default=None,pattern=r"^R(L|[1-9][0-9]?)$")
    objective: Literal["maximise nominal margin"] | None = None
    choices: list[Positive] = Field(default_factory=list,max_length=16)
    band: list[float] = Field(default_factory=list,max_length=2)
    terminals: list[str] = Field(default_factory=list,max_length=2)
    nets: list[str] = Field(default_factory=list,max_length=2)
    assumptions: Literal["ideal DC, nominal values"] = "ideal DC, nominal values"


OHMS = r"(?<![\w.+-])(\d+(?:\.\d+)?)\s*(k?)\s*(?:ω|ohms?)\b"


def parse(text: str) -> Requirements | None:
    s = text.casefold().strip().rstrip(".")
    if re.search(r"\b(?:converter|solar|boost|buck|not|never|except|ignore|instead|or)\b",s):
        return None
    add=re.fullmatch(r"add (resistor|load) (r(?:l|[1-9][0-9]?)) "+OHMS+r" from ([a-z][a-z0-9_]{0,15}) to ([a-z][a-z0-9_]{0,15})",s)
    if add:
        return Requirements(topology="add",reference=add[2].upper(),catalogue=add[1],
            kohm=[float(add[3])/(1 if add[4] else 1000)],nets=[add[5].upper(),add[6].upper()])
    pin=re.fullmatch(r"connect ([a-z][a-z0-9_]{0,15}\.[012+-]) to ([a-z][a-z0-9_]{0,15})",s)
    if pin:
        return Requirements(topology="connect",terminals=[pin[1].upper()],nets=[pin[2].upper()])
    search=re.fullmatch(r"choose r1 from ([0-9., ]+) k(?:ω|ohms?) for ([0-9.]+)\s*[-–]\s*([0-9.]+) v",s)
    if search:
        low,high=float(search[2]),float(search[3])
        if low>=high:
            raise ValueError("Reverse voltage range")
        return Requirements(topology="value",reference="R1",objective="maximise nominal margin",
                            choices=[float(x) for x in search[1].split(",")],band=[low,high])
    if re.fullmatch(r"(disconnect|remove) (the )?(load|rl)",s):
        return Requirements(topology="disconnect",catalogue="load",reference="RL")
    values = [float(n)/(1 if k else 1000) for n,k in re.findall(OHMS,s)]
    edit = re.fullmatch(r"(?:set|change) (r\d+|rl|load) to "+OHMS,s)
    if edit:
        ref = "RL" if edit[1] in ("load","rl") else edit[1].upper()
        return Requirements(topology="value",reference=ref,kohm=values,
                            catalogue="load" if ref=="RL" else "resistor")
    volts = re.findall(r"(?<![\w.+-])(\d+(?:\.\d+)?)\s*v(?:olts?)?\b",s)
    if len(volts)!=1 or len(re.findall(r"\d+(?:\.\d+)?",s))!=len(values)+1:
        return None
    chain = bool(re.search(r"\b(chain|series)\b",s))
    loaded = bool(re.search(r"\b(load|loaded)\b",s))
    if chain and not loaded and 2<=len(values)<=12:
        topology="chain"
    elif ("divider" in s or ("upper" in s and "lower" in s)) and len(values)==2+loaded:
        topology="loaded" if loaded else "divider"
        # Positional inputs must follow source, upper, lower, load.
        roles = re.findall(r"\b(upper|lower|load)\b",s)
        if roles and roles not in (["upper","lower"],["upper","lower","load"],["upper","lower","load","lower"],["load"]):
            return None
    else:
        return None
    return Requirements(topology=topology,volts=float(volts[0]),kohm=values)


def construct(req: Requirements, base: Assembly) -> Assembly:
    data=base.model_dump()
    if req.topology in ("connect","add"):
        if base.target or set(req.nets)-{c.net for c in base.pins}:
            raise ValueError("Use existing DC net names. Change RC selection in Inspector.")
        if req.topology=="connect":
            data["pins"]=[c for c in data["pins"] if c["pin"]!=req.terminals[0]]
            data["pins"].append(dict(pin=req.terminals[0],net=req.nets[0]))
        else:
            if (req.catalogue=="load")!=(req.reference=="RL"):
                raise ValueError("Use RL for a load and R plus a number for resistors.")
            data["parts"].append(dict(ref=req.reference,kind=req.catalogue,values=req.kohm,
                                     tolerance=0,x=200+130*(len(base.parts)%4),y=400))
            data["pins"].extend(dict(pin=req.reference+"."+str(i+1),net=net) for i,net in enumerate(req.nets))
        data["linear"]=True
        return Assembly.model_validate(data)
    if req.reference:
        part=next((p for p in data["parts"] if p["ref"]==req.reference and p["kind"]==req.catalogue),None)
        if not part:
            raise ValueError("Name an existing resistor or load.")
        if req.topology=="disconnect":
            data["parts"].remove(part)
            data["pins"]=[c for c in data["pins"] if not c["pin"].startswith("RL.")]
        else:
            part["values"]=req.kohm
        return Assembly.model_validate(data)
    parts,pins=[],[]
    def add(ref,kind,value,x,y,nets):
        from .assembly import PARTS
        parts.append(Component(ref=ref,kind=kind,values=[value],tolerance=0,x=x,y=y))
        for terminal,net in zip(PARTS[kind][1],nets,strict=True):
            pins.append(Connection(pin=ref+"."+terminal,net=net))
    add("V1","source",req.volts,90,220,["VIN","RETURN"])
    add("GND","ground",0,110,390,["RETURN"])
    count=len(req.kohm)-int(req.topology=="loaded")
    nodes=["VIN"]+[f"N{i}" for i in range(1,count-1)]+["OUT","RETURN"]
    for i,value in enumerate(req.kohm[:count]):
        add(f"R{i+1}","resistor",value,230+150*(i%4),85+125*(i//4),nodes[i:i+2])
    if req.topology=="loaded":
        add("RL","load",req.kohm[-1],590,250,["OUT","RETURN"])
    data.update(parts=parts,pins=pins,target=None,linear=True)
    return Assembly.model_validate(data)


def select_upper(req: Requirements, base: Assembly) -> tuple[Assembly,str]:
    """Only nominal resistive three-node dividers. Reject other topologies explicitly."""
    from .linear import compile_network
    d=compile_network(base)
    refs={b.ref:b for b in d.branches}
    if set(refs) not in ({"R1","R2"},{"R1","R2","RL"}) or any(
        b.kind=="capacitor" or b.tolerance or {b.a,b.b}!={"OUT",d.high if b.ref=="R1" else d.ground}
        for b in d.branches):
        raise ValueError("Use a nominal divider with R1 above OUT and R2 below.")
    bottom=1/sum(1/b.value for b in d.branches if b.ref!="R1")
    lo,hi=req.band
    scores=[]
    for r in req.choices:
        out=d.volts*bottom/(bottom+r)
        scores.append((min(out-lo,hi-out),r,out))
    scores.sort(key=lambda x:(-x[0],x[1]))
    lines=[f"{r:g} kΩ → {out:.6g} V ({'feasible' if margin>=0 else 'outside'}, margin {margin:.5g} V)" for margin,r,out in scores]
    ranking="Maximise nominal margin against "+str(lo)+"–"+str(hi)+" V. "+" · ".join(lines)
    if scores[0][0]<0:
        raise ValueError("No feasible choice. "+ranking)
    a=construct(req.model_copy(update={"kohm":[scores[0][1]]}),base)
    a.dc_band=Band(low=lo,high=hi)
    return a,ranking
