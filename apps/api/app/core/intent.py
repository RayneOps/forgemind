"""Independent quantity and scope checks. Ambiguous changes require a fresh request."""
import re
from math import isclose
from .assembly import Assembly

NUMBER=r"(\d+(?:\.\d+)?)"
OHM=NUMBER+r"\s*(k?)(?:ω|ohms?)"
DIM=r"\b(board|pcb|enclosure|shell|case|housing)\s*(?:'s\s*)?(length|width|height|wall|floor|clearance)\b(?:\s+\w+){0,3}?\s*[:=]?\s*"+NUMBER+r"\s*(mm|cm|millimetres?|millimeters?)\b"


def require(ok, message="Proposal does not match requested roles, quantities or scope. Specify each target and unit."):
    if not ok:
        raise ValueError(message)


def facts(text):
    roles={}
    def bind(k,v):
        require(k not in roles or isclose(roles[k],v),"Conflicting quantities. Clarify each value.")
        roles[k]=v
    for v,prefix in re.findall(NUMBER+r"\s*(m?)v(?:olts?)?\b",text):
        bind("volts",float(v)/(1000 if prefix else 1))
    for v,k,name in re.findall(OHM+r"[ \t]+(upper|top|lower|bottom|load|rl|r\d+)\b(?!\s*(?:is|to|=|:|\d))",text):
        bind({"top":"upper","bottom":"lower","rl":"load"}.get(name,name),float(v)/(1 if k else 1000))
    for name,v,k in re.findall(r"\b(upper|top|lower|bottom|load|rl|r\d+)\b(?:\s+(?:resistor|of|is|to|at|resistance))*\s*[:=]?\s*"+OHM,text):
        bind({"top":"upper","bottom":"lower","rl":"load"}.get(name,name),float(v)/(1 if k else 1000))
    for area,field,v,unit in re.findall(DIM,text):
        bind(("board" if area in ("board","pcb") else "enclosure")+"."+field,float(v)*(10 if unit=="cm" else 1))
    return roles


def authorize(plan,prompt:str,base:Assembly):
    text=prompt.lower()
    if plan.kind=="clarify":
        if "loaded" in text:
            known=facts(text)
            for name in ("upper","lower","load"):
                if name not in known:
                    require(name in " ".join(plan.missing).lower(),"Ask for each missing resistance.")
        return
    if re.search(r"\b(solar|converter|inverter|boost|mains|photovoltaic)\b",text):
        require(plan.kind=="brief","Unsupported power conversion. Request a requirements brief.")
        return
    if plan.kind=="question":
        require("?" in text or re.search(r"\b(why|explain|show|what|report)\b",text))
        return
    require(plan.kind!="brief","Clarify the supported circuit or geometry.")
    require(not re.search(r"\b(no|never|without|exclude|except|avoid|not|keep|unchanged|don.t|another project)\b|(?:^|\s)-\d",text),
            "Exclusion or ambiguous constraint. Restate only the desired positive edits.")
    require((plan.kind=="edit")==bool(base.parts or base.enclosure))
    roles=facts(text)
    if re.search(r"\bloaded\b",text):
        require(any(s.action=="loaded" for s in plan.operations),"A loaded divider needs three explicit resistances.")
    sizes={k:v for k,v in roles.items() if "." in k}
    seen={}
    values=set()
    for verb in ("disconnect","remove","place"):
        requested=re.findall(r"\b"+verb+r"\s+([a-z][a-z0-9_]*(?:\.[012+-])?)",text)
        actual=[getattr(s,"ref",getattr(s,"pin","")).lower() for s in plan.operations if s.action==verb]
        require(sorted(requested)==sorted(actual))
    if base.parts:
        requested=re.findall(r"\b([a-z][a-z0-9_]*\.[012+-])\s+to\s+([a-z][a-z0-9_]*)",text)
        actual=[(s.pin.lower(),s.net.lower()) for s in plan.operations if s.action=="wire"]
        require(sorted(requested)==sorted(actual))
    if re.search(r"\b(route|autoroute)\b",text):
        require(any(s.action=="route" for s in plan.operations))
    for s in plan.operations:
        op=s.action
        if op in ("set","size","change","resize"):
            require(s.field not in seen)
            seen[s.field]=s.mm
        elif op in ("loaded","divider"):
            names=["upper","lower"]+(["load"] if op=="loaded" else [])
            require(("loaded" in text or "load" in roles)==(op=="loaded"))
            require(all(k in roles for k in names+["volts"]),"Specify source, upper, lower and any load resistance.")
            require(s.volts==roles["volts"] and s.kohm==[roles[k] for k in names])
            values.update(names+["volts"])
        elif op in ("shell","board"):
            obj=s.dimensions if op=="board" else s
            area="(?:board|pcb)" if op=="board" else "(?:shell|enclosure|case)"
            triple=r"\s*[x×*]\s*".join([NUMBER]*3)
            match=re.search(area+r"\s*"+triple+"|"+triple+r"\s*(?:mm\s*)?"+area,text)
            require(match and [float(x) for x in match.groups() if x]==[obj.length,obj.width,obj.height])
            for key in (["clearance"] if op=="board" else ["wall","floor"]):
                hit=re.search(r"(?:walls? and )?"+key+r"s?\s*(?:of\s*)?"+NUMBER+r"\s*mm|"+NUMBER+r"\s*mm\s*(?:walls? and )?"+key,text)
                require(hit and float(hit[1] or hit[2])==getattr(obj,key))
            if op=="board":
                sizes.pop("board.clearance",None)
        elif op in ("value","add"):
            key={"rl":"load"}.get(s.ref.lower(),s.ref.lower())
            if op=="add" and s.kind in ("source","ground"):
                require(not base.parts)
                if s.kind=="ground":
                    continue
                key="volts"
            if op=="add" and not base.parts:
                require(s.kind in ("source","resistor"),"Only resistor branches are supported in a new primitive DC graph.")
            if op=="add" and base.parts:
                require("add" in text and s.kind in ("resistor","load"))
            if op=="value":
                part=next((p for p in base.parts if p.ref==s.ref),None)
                require(part and part.kind in ("resistor","load"))
            require(key in roles and key not in values and roles[key]==s.value)
            values.add(key)
        elif op in ("remove","disconnect","place"):
            name=getattr(s,"ref",getattr(s,"pin","")).lower()
            require(re.search(r"\b"+op+r"\s+"+re.escape(name)+r"(?!\w)",text))
            if op=="place":
                require(re.search(r"\b"+name+r"\s+at\s+"+re.escape(f"{s.x:g}")+r"\s*,\s*"+re.escape(f"{s.y:g}")+r"\s*mm",text))
        elif op=="wire" and base.parts:
            require(re.search(re.escape(s.pin.lower())+r"\s+to\s+"+re.escape(s.net.lower())+r"\b",text))
        elif op=="route":
            require(re.search(r"\b(route|routing|autoroute)\b",text))
    if any(s.action in ("board","shell") for s in plan.operations) or not base.parts:
        for area,pattern in (("board",r"\b(board|pcb)\b"),("shell",r"\b(enclosure|shell|case)\b")):
            if re.search(pattern,text) and not (base.board if area=="board" else base.enclosure):
                require(any(s.action==area for s in plan.operations),"Include every requested mechanical object.")
    require(seen==sizes and values=={k for k in roles if "." not in k})
    require(len(re.findall(OHM,text))==len(values-{"volts"}))
    require(len(re.findall(r"\b(?:length|width|height)\b",text))==len([k for k in seen if k.split(".")[1] in ("length","width","height")]))


def check_result(prompt,a,steps):
    text=prompt.lower()
    for step in steps:
        if step.action=="check":
            require({"dc":a.linear,"fit":a.board,"enclosure":a.enclosure,"routing":a.layout}[step.name],
                    "That check has no supported input.")
    if not any(s.action=="add" and s.kind=="source" for s in steps):
        return
    from .linear import compile_network
    d=compile_network(a)
    require("out" in text and "series" in text and "ground" in text,
            "Specify the series path to OUT and return branches to ground.")
    path,_,tail=text.partition("series")
    refs=lambda t:re.findall(r"\bR\d+\b",t.upper())
    series,returns=refs(path),refs(tail)
    edges={b.ref:{b.a,b.b} for b in d.branches}
    require(series and returns and set(edges)==set(series+returns))
    node=d.high
    visited={node,d.ground}
    for ref in series:
        require(node in edges[ref])
        node=next(iter(edges[ref]-{node}))
        require(node not in visited)
        visited.add(node)
    require(node=="OUT" and all(edges[r]=={"OUT",d.ground} for r in returns))
