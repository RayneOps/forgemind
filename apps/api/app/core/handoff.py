"""Review package projections. Only fixed paths and validated engineering identifiers."""
from pathlib import PurePosixPath
from .assembly import Assembly,PARTS
from .package import table
from .pcb import inspect_board


def check_limits(files: dict[str,bytes]) -> None:
    if len(files)>100 or sum(map(len,files.values()))>32000000:
        raise ValueError("Package too large")
    for name,value in files.items():
        path=PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name or len(value)>16000000:
            raise ValueError("Unsafe package member")


def materials(a: Assembly) -> dict[str,bytes]:
    pins={c.pin:c.net for c in a.pins}
    from .assembly import CATALOGUE
    bom=[["Reference","Kind","Options","Unit","Tolerance fraction","Source","Rating"]]
    wiring=[["Terminal","Net","Peers"]]
    netlist=["* ForgeMind ideal.2 · review netlist, catalogue units"]
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 500">']
    by_net={}
    for p in a.parts:
        values=" / ".join(map(str,p.values))
        unit=CATALOGUE[p.kind]["unit"]
        bom.append([p.ref,p.kind,values,unit,p.tolerance,"ideal.2","unknown"])
        nets=[]
        for t in PARTS[p.kind][1]:
            pin=p.ref+"."+t
            net=pins.get(pin,"")
            nets.append(net or "?")
            wiring.append([pin,net," ".join(c.pin for c in a.pins if c.net==net and c.pin!=pin)])
            if net:
                by_net.setdefault(net,[]).append([p.x,p.y+len(nets)*13])
        netlist.append(" ".join([p.ref,p.kind,*nets,values,unit]))
        svg.append(f'<text x="{p.x-28}" y="{p.y}" font-size="11">{p.ref} {p.kind}</text>')
        for i,net in enumerate(nets,1):
            svg.append(f'<text x="{p.x}" y="{p.y+13*i}" font-size="10">{net}</text>')
    for points in by_net.values():
        for x,y in points[1:]:
            svg.append(f'<path d="M{points[0][0]} {points[0][1]} L{x} {y}" stroke="#3571aa" opacity=".45"/>')
    files={"bom.csv":table(bom),"wiring.csv":table(wiring),"netlist.txt":"\n".join(netlist),
           "schematic.svg":"".join(svg)+"</svg>",
           "bench/worksheet.csv":table([["revision","plan","kind","unit","operator","time","instrument","calibration","conditions","uncertainty","readings"]]),
           "ASSEMBLY.md":"Educational review only. Verify pin mapping, polarity, ratings, isolation and mounting before any physical work. No release authority. Reopen project.json, compare hashes in manifest.json and run python -m app.core.replay circuit/experiment.zip from apps/api if present."}
    if a.board:
        d=inspect_board(a)
        files["board/placement.csv"]=table([["Reference","x_mm","y_mm","degrees","locked"]]+
            [[p[k] for k in ("ref","x","y","angle","locked")] for p in d["layout"]["places"]])
        b=a.board
        files["board/drawing.svg"]=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 {b.length+2} {b.width+2}"><rect width="{b.length}" height="{b.width}" fill="none" stroke="black" stroke-width=".2"/>'+''.join(f'<circle cx="{x}" cy="{y}" r=".6"><title>{pin}</title></circle>' for pin,(x,y) in d["pads"].items())+"</svg>"
    return {k:v.encode() for k,v in files.items()}
