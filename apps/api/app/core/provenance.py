"""Conservative corroboration of explicit physical quantities, independent of model output."""
import math
import re
from .contracts import Charge, Enclosure, Divider, Design

NUMBER = r"(?<![\w.])[-+]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+-]?\d+)?"
SCALES = {
    "V":{"V":1, "mV":.001}, "ms":{"ms":1, "s":1000},
    "µF":{"µF":1,"μF":1,"uF":1,"nF":.001,"mF":1000,"F":1e6},
    "kΩ":{"kΩ":1,"kOhm":1,"kohm":1,"kiloohms":1,"Ω":.001,"ohm":.001,"ohms":.001},
    "mm":{"mm":1,"cm":10,"m":1000}, "fraction":{"%":.01},
}
LABELS = {
    "supply_V":r"source|supply|input", "top_kohm":r"above|top|upper", "bottom_kohm":r"below|bottom|lower",
    "Vs":r"step|supply|source|\bVs\b|input|charge from",
    "V0":r"initial|start|\bV0\b|uncharged",
    "at_ms":r"\bat\b|sample|measure|after",
    "duration_ms":r"duration|simulate|run for|total|simulation",
    "tolerance_R":r"resist|\bR\b",
    "tolerance_C":r"capacit|\bC\b",
    "wall":r"wall", "floor":r"floor|base",
}
UNITS = dict(supply_V='V',top_kohm='kΩ',bottom_kohm='kΩ',Vs="V",V0="V",lower_V="V",upper_V="V",at_ms="ms",duration_ms="ms",
             tolerance_R="fraction",tolerance_C="fraction",C="µF",R="kΩ")
DEFAULTS = {"model_id","unit","formats","geometry","resistance_unit"}
INJECTION = re.compile(r"ignore (?:all |previous |the )*instructions|system prompt|override|execute|verdict|<script|"+chr(96)*3+r"|__\w+__|import\s+\w+",re.I)


def fields(design: Design, key: str) -> tuple[list[float],str]:
    if key in ("lower_V","upper_V"):
        return [design.lower_V, design.upper_V], "V"
    if key in ("length","width","height"):
        return [design.length,design.width,design.height], "mm"
    value = getattr(design,key)
    return (value if isinstance(value,list) else [value]), UNITS.get(key,"mm")


def check_span(request: str, span: str, key: str, design: Design) -> set[int]:
    if not span or len(span)>180 or request.count(span)!=1:
        raise ValueError(key)
    offset = request.index(span)
    target, unit = fields(design,key)
    if key in LABELS and not re.search(LABELS[key],span,re.I):
        raise ValueError(key)
    # Match complete numeric tokens in the original text. Reject partial digits/units.
    cleaned = re.sub(r"(?<=\d)[–-](?=\d)", " ",request)
    cleaned = cleaned.replace("×"," ").replace("±"," ")
    matches = [m for m in re.finditer(NUMBER,cleaned) if offset<=m.start()<offset+len(span)]
    if len(matches)!=len(target):
        raise ValueError(key)
    if key in ("lower_V","upper_V") and not re.search(r"[-–]|\bto\b|\band\b",span):
        raise ValueError(key)
    scale = None
    for m,expected in reversed(list(zip(matches,target,strict=True))):
        suffix = re.match(r"\s*([a-zA-ZΩµμ%]+)",cleaned[m.end():])
        if suffix and suffix[1] not in ("or","and","to","x"):
            scale = SCALES[unit].get(suffix[1])
            if m.end()+suffix.end()>offset+len(span):
                raise ValueError(key)
        if scale is None or not math.isclose(float(m[0])*scale,expected,rel_tol=1e-12,abs_tol=1e-14):
            raise ValueError(key)
    return {m.start() for m in matches}


def verify(request: str, design: Design, spans: dict[str,str]) -> dict[str,str]:
    if INJECTION.search(request) or not isinstance(design,(Charge,Enclosure,Divider)):
        raise ValueError("request")
    if isinstance(design,Divider) and not re.search(r"\bunloaded\s+divider\b",request,re.I):
        raise ValueError("Specify an unloaded divider")
    if isinstance(design,Enclosure) and (not re.search(r"open[- ]top",request,re.I)
            or re.search(r"closed[- ]top|with (?:a )?lid|\b(?:OBJ|DXF)\b",request,re.I)):
        raise ValueError("geometry")
    required = set(design.model_dump())-DEFAULTS
    if not required.issubset(spans) or spans.keys()-set(design.model_dump()):
        raise ValueError("missing or unknown fields")
    if any(not span or span not in request for span in spans.values()):
        raise ValueError("unknown source span")
    evidence = {}
    used = {}
    for key in sorted(required):
        positions = check_span(request,spans[key],key,design)
        group = "bounds" if key in ("lower_V","upper_V") else "dimensions" if key in ("length","width","height") else key
        for pos in positions:
            if used.setdefault(pos,group)!=group:
                raise ValueError(key)
        evidence[key] = f"{spans[key]} → {getattr(design,key)} {UNITS.get(key,'mm')}"
    clean = re.sub(r"(?<=\d)[–-](?=\d)"," ",request.replace("×"," ").replace("±"," "))
    if set(used)!={m.start() for m in re.finditer(NUMBER,clean)}:
        raise ValueError("unassigned or conflicting quantities")
    return evidence
