"""Two fresh-worker RC jobs. Include HTTP, queue, imports and commit in wall time."""
import os
import sys
import tempfile
import uuid
from pathlib import Path
from time import perf_counter

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/"apps/api"))
folder = Path(tempfile.mkdtemp(prefix="forge-measure-"))
os.environ.update(DATABASE_URL="sqlite:///"+folder.as_posix()+"/test.sqlite",
                  CORE_STORE=str(folder/"files"), CORE_SECONDS="30",
                  SECRET_KEY=uuid.uuid4().hex, CORE_RC_SOLVER="rc_batch.v1")

from fastapi.testclient import TestClient
from main import app

with TestClient(app) as client:
    auth = client.post("/api/auth/register",json=dict(name="Fixture",email="fixture@example.com",password=uuid.uuid4().hex))
    client.headers["Authorization"]="Bearer "+auth.json()["access_token"]
    project = client.post("/api/projects",json={"title":"Timing"}).json()["id"]
    base = f"/api/projects/{project}/core"
    model = client.get(base+"/models").json()
    payload = dict(request=model["examples"][1],design=model["presets"][1])
    revision = client.post(base+"/revisions",json=payload).json()["id"]
    for key in ("cold","warm"):
        start = perf_counter()
        job = client.post(f"{base}/revisions/{revision}/runs",json={"key":key}).json()["id"]
        result = client.get(f"{base}/runs/{job}").json()
        wall = perf_counter()-start
        stats = result["manifest"] or {}
        print(key, result["status"], result["logs"], result.get("selected"),
              dict(wall_s=wall,**{k:stats.get(k) for k in ("timing","export_s","storage_s","runtime_s")}),flush=True)
