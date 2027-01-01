import hashlib
import io
import json
from pathlib import Path
import sys
import uuid
import zipfile
sys.path.insert(0,str(Path.cwd()))
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from app.database import engine
from main import app

root = Path(sys.argv[1]).resolve()
assert Path(engine.url.database).resolve()==root/"assembly.sqlite"
with TestClient(app) as c:
    def register():
        user = dict(name="Test",email=uuid.uuid4().hex+"@example.com",password=uuid.uuid4().hex)
        return {"Authorization":"Bearer "+c.post("/api/auth/register",json=user).json()["access_token"]}

    other = register()
    c.headers.update(register())
    pid = c.post("/api/projects",json={"title":"Prototype"}).json()["id"]
    path = "/api/projects/"+pid+"/snapshots"
    assert c.get(path,headers=other).status_code==404
    a = c.get(path).json()["templates"]["sensor"]
    current = None

    def save(**extra):
        global current,a
        body = dict(parent=current,key=uuid.uuid4().hex,approved=True,assembly=a)|extra
        res = c.patch(path,json=body)
        assert res.is_success,res.text
        current = res.json()["id"]
        assert c.patch(path,json=body).json()["id"]==current
        a = res.json()["assembly"]
        return res.json()["checks"]

    def run(count):
        url = path+"/"+current
        data = {"key":uuid.uuid4().hex}
        jobs = c.post(url+"/runs",json=data).json()["jobs"]
        assert len(jobs)==count
        assert sorted(c.post(url+"/runs",json=data).json()["jobs"])==sorted(jobs)
        checks = c.get(url).json()["checks"]
        assert all(item["state"]=="completed" for item in checks.values()),checks
        return checks

    save()
    initial = run(2)
    assert initial["circuit"]["selected"]==15 and initial["fit"]["verdict"]=="pass"
    a["board"]["length"]=74
    a["parts"][0]["x"]=200
    assert save()["fit"]["verdict"]=="fail"
    run(0)
    for text in ("Change only the enclosure length to 90 mm","Tighten the voltage range to 3.15–3.17 V"):
        proposal = c.post(path+"/proposals",json=dict(parent=current,request=text)).json()
        review = {k:proposal[k] for k in ("request","token","issued","assembly")}
        assert c.patch(path,json=review|dict(parent=current,key="bad",approved=True,issued=0)).status_code==409
        save(**review)
        checks = run(1)
        assert checks["fit"]["verdict"]=="pass"
        if "90" in text:
            assert checks["circuit"]["job"]==initial["circuit"]["job"]
    assert checks["circuit"]["verdict"]=="fail"
    url = "/api/projects/"+pid+"/core/runs/"+checks["circuit"]["job"]
    assert c.get(url).json()["trace_source"]==initial["circuit"]["job"]
    pin = a["pins"].pop()
    assert save()["circuit"]["state"]=="unsupported"
    a["pins"].append(pin)
    assert save()["circuit"]["job"]==checks["circuit"]["job"]
    with zipfile.ZipFile(io.BytesIO(c.get(path+"/"+current+"/export").content)) as z:
        for name,value in json.loads(z.read("manifest.json"))["sha256"].items():
            assert hashlib.sha256(z.read(name)).hexdigest()==value
    for i in (1,2):
        a["parts"][i]["values"][0]+=1
        assert save()["circuit"]["state"]=="never run"

    # Cancel a real worker after Popen and verify its restricted environment and exit.
    import os
    import subprocess
    import threading
    from unittest.mock import patch
    launched = threading.Event()
    processes = []
    spawn = subprocess.Popen

    def record(cmd, *args, **kwargs):
        proc = spawn(cmd,*args,**kwargs)
        if "app.core.child" in cmd:
            processes.append((proc,kwargs["env"]))
            launched.set()
        return proc

    revision = c.get(path+"/"+current).json()["checks"]["circuit"]["revision"]
    core = "/api/projects/"+pid+"/core"
    with patch.dict(os.environ,RAYNEOPS_AI_API_KEY="synthetic"), patch.object(subprocess,"Popen",record):
        worker = threading.Thread(target=lambda:c.post(core+"/revisions/"+revision+"/runs",json={"key":"cancel"}))
        worker.start()
        assert launched.wait(30)
        proc,env = processes[0]
        assert not any("KEY" in k or "DATABASE" in k for k in env)
        job = c.get(path+"/"+current).json()["checks"]["circuit"]["job"]
        assert c.post(core+"/runs/"+job+"/cancel").json()["status"]=="cancelled"
        worker.join(40)
        assert not worker.is_alive() and proc.poll() is not None
        assert c.get(core+"/runs/"+job).json()["status"]=="cancelled"

from sqlalchemy import inspect
cfg = Config("alembic.ini")
command.downgrade(cfg,"core_v1")
assert not inspect(engine).has_table("project_snapshots")
command.upgrade(cfg,"head")
assert inspect(engine).has_table("project_snapshots")
