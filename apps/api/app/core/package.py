"""Portable data only, with a checksum for each payload."""
import csv,hashlib,io,json,platform,subprocess,sys,zipfile
from importlib.metadata import version
from pathlib import Path

def metadata(name):
    return json.loads(Path(__file__).with_name(name+".json").read_bytes())

def environment():
    def git(*args):
        try:
            return subprocess.check_output(["git","--no-optional-locks",*args],stderr=subprocess.DEVNULL,timeout=3,text=True).strip()
        except (OSError,subprocess.SubprocessError):
            return None
    changes=git("status","--porcelain")
    return dict(python=sys.version,platform=sys.platform+" "+str(sys.getwindowsversion() if sys.platform=="win32" else platform.release()),revision_sha=git("rev-parse","HEAD"),
        dirty=None if changes is None else bool(changes),versions={p:version(p) for p in
        ("scipy","numpy","build123d","cadquery-ocp-novtk","pydantic")})

def digest(data):
    return hashlib.sha256(data).hexdigest()

def table(rows):
    buf=io.StringIO()
    csv.writer(buf).writerows(rows)
    return buf.getvalue()

def export(path,design,result,manifest):
    if result.get("model_id")=="linear.v1":
        return write_archive(path,{"design.json":design,"linear.json":result},manifest | {
            k:result[k] for k in ("solver_version","settings_version","numerical","verdict")})
    if "model_id" in result:
        return export_development(path,design,result,manifest)
    checks=[]
    files={"README.md":"Offline simulation only. Replay with python -m app.core.replay FILE.zip from apps/api.",
        "design.json":design,"requirements.json":design["design"],"sources.json":metadata("catalogue"),
        "card.json":metadata("card"),"checks.json":checks,
        "report.html":f'<h1>Ideal RC decision: {result["verdict"]}</h1><p>Selected kOhm: {result["selected"]}. No physical evidence.</p>'}
    for item in result["cases"]:
        checks.append({k:v for k,v in item.items() if k!="trace"})
        files[f'traces/{len(checks)}.csv']=table([["ms","V"],*[(i*design["design"]["duration_ms"]/120,v) for i,v in enumerate(item["trace"])]])
    files["candidates.csv"]=table([list(checks[0]),*[list(row.values()) for row in checks]])
    write_archive(path, files, manifest | {k:v for k,v in result.items() if k!="cases"})


def export_development(path: Path, design: dict, result: dict, manifest: dict) -> None:
    model = result["model_id"]
    card = metadata("development")[model]
    files = {
        "README.md":"Development simulation. Replay from apps/api with python -m app.core.replay FILE.zip",
        "design.json":design, "card.json":card, "checks.json":result["verification"],
        "metrics.json":result["metrics"],
        "report.html":f"<h1>{model}</h1><p>Numerical check {result['numerical']}. No physical evidence.</p>",
    }
    series = result["series"]
    if series:
        files["trace.csv"] = table([["time_s",series["unit"]],*zip(series["time_s"],series["values"],strict=True)])
    write_archive(path, files, manifest | {k:v for k,v in result.items()
                                          if k not in ("series","metrics","verification")})


def write_archive(path: Path, files: dict, manifest: dict) -> None:
    with zipfile.ZipFile(path,"x",zipfile.ZIP_DEFLATED) as z:
        hashes={}
        for name,value in files.items():
            data=(value if isinstance(value,str) else json.dumps(value)).encode()
            hashes[name]=digest(data)
            z.writestr(name,data)
        z.writestr("manifest.json",json.dumps(manifest|dict(hashes=hashes)))
