"""Fixed operations only. Parent monitors process resources and lifetime."""
import sys,json,socket
from pathlib import Path
from .contracts import validate,Enclosure
from .geometry import build,reopen

def offline(*args):
    raise PermissionError("Offline worker")

if __name__=="__main__":
    socket.socket.connect=offline
    folder=Path(sys.argv[1])
    design=validate(json.loads((folder/"input.json").read_bytes()))
    from .workflow import stages
    result={}
    states={}
    def persist():
        for ext,target in zip(["step","stl"],sys.argv[2:],strict=True):
            with Path(target).open("xb") as f:
                f.write((folder/f"part.{ext}").read_bytes())

    def verify():
        result.update(checks=reopen(design,*map(Path,sys.argv[2:])),verdict="pass",numerical="passed")

    try:
        if isinstance(design,Enclosure):
            stages({"build":(),"persist":("build",),"reopen":("persist",)},
                {"build":lambda:build(design,folder),"persist":persist,"reopen":verify},states)
        else:
            from .charge import solve
            stages({"simulate_and_compare":()}, {"simulate_and_compare":lambda:result.update(solve(design))},states)
    finally:
        (folder/"stages.json").write_text(json.dumps(states),encoding="utf8")
    result["stages"]=states
    (folder/"output.json").write_text(json.dumps(result,allow_nan=False),encoding="utf8")
