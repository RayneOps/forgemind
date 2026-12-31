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
