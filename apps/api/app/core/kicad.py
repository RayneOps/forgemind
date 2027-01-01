"""KiCad 9 review adapter. Never import a user-supplied PCB into the CLI."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from .assembly import Assembly
from .pcb import inspect_board


def board_file(a: Assembly) -> bytes:
    d=inspect_board(a)
    ids={v:i+1 for i,v in enumerate(sorted({p.net for p in a.pins}))}
    nets={p.pin:p.net for p in a.pins}
    b=a.board
    lines=['(kicad_pcb (version 20241229) (generator "forgemind")',
           f'(general (thickness {d["layout"]["thickness"]}))',
           '(layers (0 "F.Cu" signal) (2 "B.Cu" signal) (1 "F.Mask" user) (3 "B.Mask" user) (5 "F.SilkS" user) (25 "Edge.Cuts" user))',
           '(setup (pad_to_mask_clearance 0))','(net 0 "")']
    lines.extend(f'(net {i} "{name}")' for name,i in ids.items())
    for p in d["layout"]["places"]:
        ref,x,y=p["ref"],p["x"],p["y"]
        lines.append(f'(footprint "ForgeMind:{ref}" (layer "F.Cu") (at {x} {y}) (attr smd)')
        for pin,(px,py) in d["pads"].items():
            if pin.split(".")[0]!=ref:
                continue
            net=nets.get(pin)
            link=f'(net {ids[net]} "{net}")' if net else ""
            lines.append(f'(pad "{pin.split(".")[1]}" smd circle (at {px-x} {py-y}) (size 1.2 1.2) (layers "F.Cu" "F.Mask") {link})')
        lines.append(")")
    for s in d["segments"]:
        x,y,u,v=s["points"]
        lines.append(f'(segment (start {x} {y})(end {u} {v})(width 0.25)(layer "F.Cu")(net {ids[s["net"]]}))')
    lines.append(f'(gr_rect (start 0 0)(end {b.length} {b.width})(stroke(width 0.05)(type default))(fill none)(layer "Edge.Cuts"))')
    lines.append(")")
    return "\n".join(lines).encode()


def check_board(a: Assembly) -> dict:
    tool=shutil.which("kicad-cli")
    if not tool:
        return dict(state="unavailable",reason="KiCad CLI 9 required")
    with tempfile.TemporaryDirectory() as tmp:
        def call(*args):
            return subprocess.run([tool,*args],cwd=tmp,timeout=12,check=True,capture_output=True,
                env={k:v for k,v in os.environ.items() if k.upper() in ("PATH","SYSTEMROOT","TEMP","TMP","HOME","APPDATA")})
        try:
            if not call("version").stdout.strip().startswith(b"9."):
                return dict(state="unavailable",reason="Only KiCad 9 is supported")
            Path(tmp,"review.kicad_pcb").write_bytes(board_file(a))
            call("pcb","drc","--format","json","-o","result.json","review.kicad_pcb")
            result=json.loads(Path(tmp,"result.json").read_bytes())
            issues=result["violations"]+result["unconnected_items"]
            return dict(state="failed" if issues else "passed",issues=len(issues),scope="KiCad review only")
        except (OSError,subprocess.SubprocessError,ValueError,KeyError):
            return dict(state="failed",reason="KiCad reopen or DRC failed")
