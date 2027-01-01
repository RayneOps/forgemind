"""Controlled loopback plans. No real Gateway key, user data or upstream calls."""
import os
import json
import sys
import threading
import uuid
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
from test_builder import SENSOR,SOLAR
from fastapi.testclient import TestClient
from app.database import engine
from main import app

assert Path(engine.url.database).resolve()==Path(sys.argv[1]).resolve()/"chat.sqlite"
plans={SENSOR:"sensor","Set board length to 74 mm":"edit","What changed?":"question"}


class Provider(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def respond(self,data):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_GET(self):
        assert self.path=="/v1/models"
        self.respond(dict(data=[{"id":"rayneops-gem"}]))

    def do_POST(self):
        assert self.path=="/v1/chat/completions"
        body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert body["model"]=="rayneops-gem" and body["response_format"]["type"]=="json_object"
        text=body["messages"][-1]["content"]
        content=json.dumps(dict(operations=[dict(action=plans.get(text,"edit"),source=text)]))
        if "housing" in text:
            content=json.dumps(dict(operations=[dict(action="edit",source=text,field="enclosure.length",millimetres=92)]))
        if text=="invalid":
            content="{"
        self.respond(dict(choices=[dict(message=dict(content=content))]))


with HTTPServer(("127.0.0.1",0),Provider) as server, TestClient(app) as c:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    def register():
        data=dict(name="Test",email=uuid.uuid4().hex+"@example.com",password=uuid.uuid4().hex)
        return {"Authorization":"Bearer "+c.post("/api/auth/register",json=data).json()["access_token"]}
    other=register()
    c.headers.update(register())
    url="/api/builder/turns"
    def send(text,**options):
        return c.post(url,json=dict(key=uuid.uuid4().hex,text=text,mode="gateway")|options)
    assert send(SENSOR).status_code==503
    os.environ.update(RAYNEOPS_AI_BASE_URL=f"http://127.0.0.1:{server.server_port}/v1",RAYNEOPS_AI_API_KEY="synthetic")
    os.environ["RAYNEOPS_AI_CHAT_MODEL"]="unavailable"
    assert send(SENSOR).status_code==503
    os.environ["RAYNEOPS_AI_CHAT_MODEL"]="rayneops-gem"
    assert send("invalid").status_code==502
    assert send("run arbitrary code").status_code==422
    assert c.get("/api/projects").json()==[]
    first=send(SENSOR,key="once")
    assert first.is_success,first.text
    assert send(SENSOR,key="once").json()==first.json()
    pid=first.json()["project"]
    path="/api/projects/"+pid+"/conversation"
    assert c.get(path,headers=other).status_code==404
    thread=c.get(path).json()
    sid=thread["parent"]
    assert sid and len(thread["turns"])==1
    result=c.get(path+"/results/"+sid).json()
    assert result["evidence"]["count"]==20 and "22,112" in result["message"],result["message"]
    args=dict(project=pid,parent=sid)
    assert send("What changed?",**args).is_success
    assert send("I want the housing to be 93 mm long",**args).status_code==422
    natural=send("I want the housing to be 92 mm long",**args)
    assert natural.is_success,natural.text
    assert c.get(path).json()["turns"][-1]["impact"]["changes"]=={"enclosure.length":[80,92]}
    assert c.post(path+"/"+natural.json()["id"],json=dict(choice="cancel")).is_success
    edit=send("Set board length to 74 mm",**args)
    decision=path+"/"+edit.json()["id"]
    assert c.post(decision,json=dict(choice="apply",draft="changed")).status_code==409
    assert c.post(decision,json=dict(choice="apply"),headers=other).status_code==404
    accepted=c.post(decision,json=dict(choice="apply"))
    assert accepted.is_success,accepted.text
    assert c.post(decision,json=dict(choice="apply")).json()==accepted.json()
    assert "Fit fail" in c.get(path+"/results/"+accepted.json()["revision"]).json()["message"]
    assert send("Set board length to 74 mm",**args).status_code==409
    assert c.get("/api/builder/status").json()["structured"]
    os.environ["RAYNEOPS_AI_CHAT_MODEL"]="changed"
    assert not c.get("/api/builder/status").json()["structured"]
    solar=send(SOLAR,mode="offline").json()["project"]
    assert not c.get("/api/projects/"+solar+"/conversation").json()["parent"]
    assert c.get("/api/projects/"+solar+"/requirements").json()[0]["text"].startswith("Requirements brief")
    server.shutdown()
