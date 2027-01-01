"""Fixed operations only. Parent monitors process resources and lifetime."""
import sys,json,socket,os,time
started = time.perf_counter()
from pathlib import Path
from .contracts import validate,Enclosure,Charge,Divider,Oscillator,Pendulum
from .geometry import build,reopen

def offline(*args):
    raise PermissionError("Offline worker")

if __name__=="__main__":
    socket.socket.connect=offline
    socket.socket.connect_ex=offline
    socket.socket.sendto=offline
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
            result["solver_version"]="occt_enclosure.v1"
            result["settings_version"]="sharp_mm.v1"
            stages({"build":(),"persist":("build",),"reopen":("persist",)},
                {"build":lambda:build(design,folder),"persist":persist,"reopen":verify},states)
        elif design.model_id=="linear.v1":
            from .linear import solve
            result.update(solve(design))
            states["nodal"]="completed"
        elif isinstance(design, Charge):
            from .charge import solve, SCALAR
            ready = time.perf_counter()
            result.update(solve(design, os.environ.get("CORE_RC_SOLVER", SCALAR)))
            result["timing"] = {"startup_s": ready-started, "integration_s": time.perf_counter()-ready}
            states["simulate_and_compare"] = "completed"
        elif isinstance(design, (Divider, Oscillator, Pendulum)):
            from .development import simulate
            result.update(simulate(design))
            states[design.model_id] = "completed"
        else:
            raise ValueError("No registered worker")
    finally:
        (folder/"stages.json").write_text(json.dumps(states),encoding="utf8")
    result["stages"]=states
    (folder/"output.json").write_text(json.dumps(result,allow_nan=False),encoding="utf8")
