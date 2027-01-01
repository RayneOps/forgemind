"""Open CASCADE directly avoids importing the entire interactive CAD stack per job."""
from collections import Counter
from pathlib import Path
import math
import struct
from .contracts import Enclosure


def box(length: float, width: float, height: float, bottom: float):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.gp import gp_Pnt
    return BRepPrimAPI_MakeBox(gp_Pnt(-length/2, -width/2, bottom), length, width, height).Shape()


def build(d: Enclosure, folder: Path) -> None:
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.StlAPI import StlAPI_Writer

    outer = box(d.length,d.width,d.height,0)
    cutter = box(d.length-2*d.wall,d.width-2*d.wall,d.height,d.floor)
    part = BRepAlgoAPI_Cut(outer,cutter).Shape()
    if d.features:
        from OCP.gp import gp_Pnt
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        if d.features.pitch:
            for x in (-d.features.pitch/2,d.features.pitch/2):
                tool=BRepPrimAPI_MakeBox(gp_Pnt(x-1,-1,-1),2,2,d.floor+2).Shape()
                part=BRepAlgoAPI_Cut(part,tool).Shape()
        if d.features.opening:
            w=d.features.opening
            tool=BRepPrimAPI_MakeBox(gp_Pnt(-w/2,-d.width/2-1,d.floor+1),w,d.wall+2,6).Shape()
            part=BRepAlgoAPI_Cut(part,tool).Shape()
    check(part,d)
    writer = STEPControl_Writer()
    if writer.Transfer(part,STEPControl_AsIs)!=IFSelect_RetDone or writer.Write(str(folder/"part.step"))!=IFSelect_RetDone:
        raise ValueError("STEP export failed")
    BRepMesh_IncrementalMesh(part,0.01)
    stl = StlAPI_Writer()
    stl.ASCIIMode = False
    if not stl.Write(part,str(folder/"part.stl")):
        raise ValueError("STL export failed")


def volume(shape) -> float:
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape,props)
    return props.Mass()


def check(part,d: Enclosure) -> dict:
    from OCP.Bnd import Bnd_Box
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepBndLib import BRepBndLib
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.TopAbs import TopAbs_IN,TopAbs_OUT,TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.gp import gp_Pnt
    solids = TopExp_Explorer(part,TopAbs_SOLID)
    if not solids.More() or not BRepCheck_Analyzer(part).IsValid():
        raise ValueError("Invalid solid")
    solid = solids.Current()
    solids.Next()
    if solids.More():
        raise ValueError("Expected one solid")
    l,w,h=d.length,d.width,d.height
    x,y,z=l-2*d.wall,w-2*d.wall,h-d.floor
    expected=l*w*h-x*y*z
    if d.features:
        expected-=(8*d.floor if d.features.pitch else 0)+(d.features.opening or 0)*6*d.wall
    bounds_box = Bnd_Box()
    BRepBndLib.AddOptimal_s(solid,bounds_box)
    lo, hi = bounds_box.CornerMin(), bounds_box.CornerMax()
    bounds = [hi.Coord(i)-lo.Coord(i) for i in range(1,4)]
    probe=box(x,y,z,d.floor)
    mass=volume(solid)
    def at(level: float):
        return BRepClass3d_SolidClassifier(solid,gp_Pnt(0,0,level),1e-7).State()
    if (any(abs(a-b)>.01 for a,b in zip(bounds,[l,w,h])) or
        abs(mass-expected)>expected*.001 or at(d.floor/2)!=TopAbs_IN or
        at(h-z/2)!=TopAbs_OUT or volume(BRepAlgoAPI_Common(probe,solid).Shape())>x*y*z*1e-6):
        raise ValueError("Solid, bounds, volume or clearance failed")
    return dict(bounds_mm=bounds,cavity_mm=[x,y,z],volume_mm3=mass,expected_mm3=expected,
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

def reopen(d: Enclosure, step: Path, stl: Path) -> dict:
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_RetDone
    reader = STEPControl_Reader()
    if reader.ReadFile(str(step))!=IFSelect_RetDone or not reader.TransferRoots():
        raise ValueError("Invalid STEP")
    return check(reader.OneShape(),d) | mesh(stl.read_bytes(),d)
