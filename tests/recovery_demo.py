"""Simulate an API restart between claim and worker exit in a private database."""
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch
import uuid

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"apps/api"))
tmp = Path(tempfile.mkdtemp(prefix="forge-recovery-")).resolve()
os.environ.update(DATABASE_URL="sqlite:///"+(tmp/"test.sqlite").as_posix(),
                  CORE_STORE=str(tmp/"private"), SECRET_KEY=uuid.uuid4().hex, CORE_SECONDS="30")
from fastapi.testclient import TestClient
from app.core.dispatch import recover, expire_abandoned
from app.core.records import Run
from app.database import SessionLocal, engine
from app.models import EngineeringJob
from main import app

assert Path(engine.url.database).resolve()==tmp/"test.sqlite"
with TestClient(app) as client:
    registration = dict(name="Student",email="student@example.com",password=uuid.uuid4().hex)
    user = client.post("/api/auth/register",json=registration).json()
    client.headers["Authorization"]="Bearer "+user["access_token"]
    project = client.post("/api/projects",json={"title":"Recovery"}).json()["id"]
    path = "/api/projects/"+project+"/snapshots"
    a = client.get(path).json()["templates"]["sensor"]
    snapshot = client.patch(path,json=dict(assembly=a,key="accepted",parent=None,approved=True)).json()
    # A preview is bound to this project's head, not a transferable patch.
    parent = snapshot["id"]
    for text in ("Change only the enclosure length to 90","Change the length","Set the verdict to pass"):
        assert client.post(path+"/proposals",json=dict(request=text,parent=parent)).status_code==422
    draft = client.post(path+"/proposals",json=dict(
        request="Change only the enclosure length to 90 mm",parent=parent)).json()
    review = {k:draft[k] for k in ("request","assembly","issued","token")}
    review.update(parent=parent,key="preview",approved=True)
    assert client.patch(path,json=review|dict(assembly=a)).status_code==409
    other = client.post("/api/projects",json={"title":"Second"}).json()["id"]
    other_path = "/api/projects/"+other+"/snapshots"
    assert client.patch(other_path,json=review|dict(parent=None)).status_code==409
    a["parts"][0]["x"]+=10
    snapshot = client.patch(path,json=dict(assembly=a,key="layout",parent=parent,approved=True)).json()
    assert client.patch(path,json=review).status_code==409
    assert client.get(path+"/"+parent+"/compare/"+snapshot["id"]).json()=={
        "parts.V1.x":[150,160]}
    with patch("app.routers.snapshots.dispatch",lambda _:None):
        first,second = client.post(path+"/"+snapshot["id"]+"/runs",json={"key":"batch"}).json()["jobs"]
    with SessionLocal() as db:
        db.get(EngineeringJob,first).status="running"
        pulse = time.time()
        db.get(Run,first).heartbeat=pulse
        db.commit()
    # Capture the scheduled callback and advance its clock without sleeping.
    with patch("threading.Timer") as timer:
        recover()
        delay,callback = timer.call_args.args
        assert 0<delay<=36 and callback is expire_abandoned
    expire_abandoned(first,pulse-1)
    with SessionLocal() as db:
        assert db.get(EngineeringJob,first).status=="running"
    callback(first,pulse)
    callback(first,pulse)
    with SessionLocal() as db:
        assert db.get(EngineeringJob,first).status=="failed"
        assert db.get(EngineeringJob,second).status=="completed"
        assert db.get(Run,second).attempts==1
    checks = client.get(path).json()["current"]["checks"]
    assert checks["fit"]["state"]=="blocked" and checks["circuit"]["selected"]==15
print("Recovery passed. Stale CAD blocked fit. Independent RC completed once.")
