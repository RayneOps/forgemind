"""Build through the top and verify the persisted interchange files."""
from collections import Counter
from pathlib import Path
import math
import struct
from .contracts import Enclosure

def build(d: Enclosure, folder: Path):
    import build123d as b
    align=(b.Align.CENTER,b.Align.CENTER,b.Align.MIN)
    shell=b.Box(d.length,d.width,d.height,align=align)
    cavity=b.Box(d.length-2*d.wall,d.width-2*d.wall,d.height,align=align)
    part=shell-b.Pos(0,0,d.floor)*cavity
    check(part,d)
    if not b.export_step(part,folder/"part.step") or not b.export_stl(part,folder/"part.stl"):
        raise ValueError("Export failed")

def check(part,d: Enclosure):
    import build123d as b
    l,w,h=d.length,d.width,d.height
    x,y,z=l-2*d.wall,w-2*d.wall,h-d.floor
    expected=l*w*h-x*y*z
    bounds=list(part.bounding_box().size)
    # A full cavity probe checks clearance, including the mouth.
    probe=b.Pos(0,0,h-z/2)*b.Box(x,y,z)
    if (len(part.solids())!=1 or not part.is_valid or
        any(abs(a-b)>.01 for a,b in zip(bounds,[l,w,h])) or
        abs(part.volume-expected)>expected*.001 or
        not part.is_inside((0,0,d.floor/2)) or part.is_inside((0,0,h-z/2)) or
        (probe-part).volume < x*y*z*.999999):
        raise ValueError("Solid, bounds, volume or clearance failed")
    return dict(bounds_mm=bounds,cavity_mm=[x,y,z],volume_mm3=part.volume,expected_mm3=expected,
                solid_count=1,floor_material=True,cavity_clear=True)

def mesh(data: bytes,d: Enclosure):
    count=struct.unpack_from("<I",data,80)[0]
    if count<4 or len(data)!=84+50*count:
        raise ValueError("Broken STL length")
    edges=Counter()
    vertices=[]
    for *coords,_ in struct.iter_unpack("<12fH",data[84:]):
        if not all(map(math.isfinite,coords)):
            raise ValueError("Nonfinite STL")
        a,b,c=[tuple(coords[i:i+3]) for i in (3,6,9)]
        if len({a,b,c})!=3:
            raise ValueError("Collapsed face")
        vertices.extend([a,b,c])
        edges.update([(a,b),(b,c),(c,a)])
    bounds=[max(axis)-min(axis) for axis in zip(*vertices)]
    if any(n!=1 or edges[b,a]!=1 for (a,b),n in edges.items()) or any(
        abs(a-b)>.01 for a,b in zip(bounds,[d.length,d.width,d.height])):
        raise ValueError("Open mesh or incorrect dimensions")
    return dict(triangles=count,closed=True,mesh_mm=bounds)

def reopen(d: Enclosure,step: Path,stl: Path):
    import build123d as b
    return check(b.import_step(step),d) | mesh(stl.read_bytes(),d)
