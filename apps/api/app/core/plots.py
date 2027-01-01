"""Restricted front SMD review plots. No drill, slots, pours or production release."""
import json
import os
import re
from pathlib import Path
from .assembly import Assembly
from .pcb import inspect_board
from .package import digest


def identity(a: Assembly) -> str:
    return digest(json.dumps(a.model_dump(),sort_keys=True).encode())


def approved(a: Assembly) -> bool:
    # Out-of-band review record. Never accept a verification flag from a project payload.
    path=os.getenv("FORGE_MAPPING_REGISTER")
    if not path:
        return False
    try:
        source=Path(path)
        if not source.is_absolute() or source.stat().st_size>1000000:
            return False
        row=json.loads(source.read_bytes())[identity(a)]
        return bool(row["reviewer"] and row["drawing_revision"] and row["pattern"]=="front-round-1.2-pitch-5" and
                    row["pin_centres_mm"]==inspect_board(a)["pads"] and
                    all(row["datasheets"][p.ref] for p in a.parts))
    except (ValueError,OSError,KeyError,TypeError):
        return False


def plots(a: Assembly) -> dict[str,bytes]:
    """Generate deterministic RS-274X geometry for review or a synthetic coupon."""
    d=inspect_board(a)
    b=a.board
    if d["verdict"]!="pass" or not d["pads"] or a.enclosure.features or max(b.length,b.width)>=999:
        raise ValueError("Unsupported features or incomplete layout")
    def xy(x,y):
        return f"X{round(x*1e6)}Y{round((b.width-y)*1e6)}"
    def file(body):
        data="\n".join(["G04 Engineering review only*","%FSLAX36Y36*%","%MOMM*%",
            "%ADD10C,1.200*%","%ADD11C,0.250*%","%ADD12C,0.100*%","%ADD13C,1.300*%","G01*",*body,"M02*"])
        for line in data.splitlines()[8:-1]:
            if not re.fullmatch(r"(D1[0-3]|X\d{1,9}Y\d{1,9}D0[123])\*",line):
                raise ValueError("Plot command out of range")
        return data.encode()
    pads=[xy(x,y)+"D03*" for x,y in d["pads"].values()]
    tracks=[]
    for segment in d["segments"]:
        x,y,u,v=segment["points"]
        tracks.extend([xy(x,y)+"D02*",xy(u,v)+"D01*"])
    edge=[xy(0,0)+"D02*"]+[xy(x,y)+"D01*" for x,y in [(b.length,0),(b.length,b.width),(0,b.width),(0,0)]]
    return {"front.gtl":file(["D10*",*pads,"D11*",*tracks]),
            "front.gts":file(["D13*",*pads]),"outline.gko":file(["D12*",*edge])}
