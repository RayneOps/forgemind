"""Exercise the same routes as the workspace, including after reconnect."""
import sys,hashlib,uuid,os
from pathlib import Path
sys.path.insert(0,os.getcwd())
from fastapi.testclient import TestClient
from main import app
from app.database import engine
from app.core.replay import replay
root=Path(sys.argv[1])
assert str(root)==os.environ["CORE_STORE"]
def register(c):
    response=c.post("/api/auth/register",json=dict(name="Demo",email=f"{uuid.uuid4().hex}@example.com",password=uuid.uuid4().hex))
    assert response.is_success,response.text
    return {"Authorization":"Bearer "+response.json()["access_token"]}
with TestClient(app) as c:
    print("Synthetic DB ready",flush=True)
    owner=register(c)
    other=register(c)
    c.headers.update(owner)
    pid=c.post("/api/projects",json=dict(title="Sensor")).json()["id"]
    base=f"/api/projects/{pid}/core"
    models=c.get(base+"/models").json()
    from unittest.mock import patch
    import json
    from app.core import dispatch
    from test_gateway import fixture
    text, draft = fixture()
    proposal = dict(request=text,mode="gateway")
    with patch("app.routers.core.Gateway.__call__",return_value=json.dumps(draft)):
        assert c.post(base+"/proposals",headers=other,json=proposal).status_code==404
        assert c.post(base+"/proposals",json=proposal|{"reviewed":draft["design"]|dict(C=12)}).json()["status"]=="needs clarification"
        response=c.post(base+"/proposals",json=proposal).json()
    assert response["status"]=="draft" and c.get(base+"/revisions").json()==[]
    accepted=proposal|{k:response[k] for k in ("spans","design","issued","token")}|dict(approved=True)
    assert c.post(base+"/revisions",json=accepted|dict(approved=False)).status_code==409
    assert c.post(base+"/revisions",json=accepted|dict(design=draft["design"]|dict(C=12))).status_code==409
    alt=c.post("/api/projects",json=dict(title="Another")).json()["id"]
    assert c.post(f"/api/projects/{alt}/core/revisions",json=accepted).status_code==409
    assert c.post(base+"/revisions",json=accepted).is_success
    assert c.post(base+"/revisions",json=accepted).status_code==409

    # Hold the queue so cancellation and idempotent re-dispatch are deterministic.
    request=dict(design=models["presets"][2],request=models["examples"][2])
    test_rev=c.post(base+"/revisions",json=request).json()["id"]
    test_url=base+"/revisions/"+test_rev+"/runs"
    with patch("app.routers.core.dispatch",lambda _:None):
        held=c.post(test_url,json={"key":"hold"}).json()["id"]
        assert c.post(test_url,json={"key":"another"}).status_code==429
        cancel_url=base+"/runs/"+held+"/cancel"
        assert c.post(cancel_url,headers=other).status_code==404
        assert c.post(cancel_url).json()["status"]=="cancelled"
    dispatch.dispatch(held)
    assert c.get(base+"/runs/"+held).json()["verdict"]=="not evaluated"
    execute=dispatch.execute
    attempts=[]
    def transient(*args):
        attempts.append(1)
        if len(attempts)==1:
            raise BlockingIOError("synthetic busy")
        return execute(*args)
    with patch.object(dispatch,"execute",transient):
        retried=c.post(test_url,json={"key":"retry"}).json()["id"]
    retry_result=c.get(base+"/runs/"+retried).json()
    assert retry_result["status"]=="completed" and retry_result["attempts"]==2
    assert len(retry_result["files"])==1 and c.post(test_url,json={"key":"retry"}).json()["id"]==retried
    print("Project-bound draft, stale approval, cancellation and transient retry passed",flush=True)
    history=[]
    for index,change in [(0,{}),(0,dict(length=90)),(1,{}),(1,dict(lower_V=3.15,upper_V=3.17))]:
        frozen=dict(design=models["presets"][index]|change,request=models["examples"][index],parent=history[-1] if change else None)
        rev=c.post(base+"/revisions",json=frozen).json()["id"]
        history.append(rev)
        url=base+"/revisions/"+rev+"/runs"
        print("Start",index,change,flush=True)
        run=c.post(url,json=dict(key=rev)).json()["id"]
        assert c.post(url,json=dict(key=rev)).json()["id"]==run
        if change:
            assert c.post(url,json=dict(key=history[-2])).status_code==409
        path=base+"/runs/"+run
        result=c.get(path).json()
        print(result["status"],result["logs"],result.get("checks"),result.get("selected"),result["verdict"],flush=True)
        assert result["status"]=="completed"
        if index:
            assert result["count"]==20 and result["verdict"]==("fail" if change else "pass")
            assert result["selected"]==(None if change else 15)
        else:
            assert abs(result["checks"]["volume_mm3"]-(24232 if change else 22112))<.01
        for f in result["files"]:
            link=path+"/export?format="+f["format"]
            assert c.get(link,headers=other).status_code==404
            data=c.get(link).content
            assert hashlib.sha256(data).hexdigest()==f["sha256"]
            if f["format"]=="step" and not change:
                original=link,data
            if f["format"]=="zip":
                dest=root/"download.zip"
                dest.write_bytes(data)
                replay(dest)
    assert c.get(path+"/export?format=../step").status_code==404
engine.dispose()
# A second synthetic database exercises upgrade from the original table layout
# via a separate migration test. Keep this history intact for restart.
with TestClient(app,headers=owner) as c:
    assert c.get(original[0]).content==original[1]
    next((root/pid/history[0]).glob("*.step")).unlink()
    assert c.get(original[0]).status_code==404
