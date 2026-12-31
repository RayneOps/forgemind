"""Replay only validated RC inputs, without archive extraction."""
import sys,json,zipfile
from .package import digest
from .contracts import Charge
from .charge import solve

def replay(path):
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist())>16_000_000:
            raise ValueError("Archive too large")
        manifest=json.loads(z.read("manifest.json"))
        for name in set(z.namelist())-{"manifest.json"}:
            if digest(z.read(name))!=manifest["hashes"][name]:
                raise ValueError("Corrupt payload")
        result=solve(Charge.model_validate(json.loads(z.read("design.json"))["design"]))
        for key in ("selected","verdict","numerical","closest"):
            if result[key]!=manifest[key]:
                raise ValueError("Decision changed")
        for a,b in zip(result["cases"],json.loads(z.read("checks.json")),strict=True):
            if a["outcome"]!=b["outcome"] or not abs(a["V"]-b["V"])<=1e-6:
                raise ValueError("Case mismatch")
        print(result["verdict"],result["selected"],len(result["cases"]))

if __name__=="__main__":
    replay(sys.argv[1])
