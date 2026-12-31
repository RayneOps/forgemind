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
    checks=[]
    files={"README.md":"Offline simulation only. Replay with python -m app.core.replay FILE.zip from apps/api.",
        "design.json":design,"requirements.json":design["design"],"sources.json":metadata("catalogue"),
        "card.json":metadata("card"),"checks.json":checks,
        "report.html":f'<h1>Ideal RC decision: {result["verdict"]}</h1><p>Selected kOhm: {result["selected"]}. No physical evidence.</p>'}
    for item in result["cases"]:
        checks.append({k:v for k,v in item.items() if k!="trace"})
        files[f'traces/{len(checks)}.csv']=table([["ms","V"],*[(i*design["design"]["duration_ms"]/120,v) for i,v in enumerate(item["trace"])]])
    files["candidates.csv"]=table([list(checks[0]),*[list(row.values()) for row in checks]])
    with zipfile.ZipFile(path,"x",zipfile.ZIP_DEFLATED) as z:
        hashes={}
        for name,value in files.items():
            data=(value if isinstance(value,str) else json.dumps(value)).encode()
            hashes[name]=digest(data)
            z.writestr(name,data)
        z.writestr("manifest.json",json.dumps(manifest|{k:v for k,v in result.items() if k!="cases"}|dict(hashes=hashes)))
