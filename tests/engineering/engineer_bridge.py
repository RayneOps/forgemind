"""Real loopback API, disposable SQLite and private files. No live run without explicit opt-in."""
import contextlib,json,math,os,secrets,socket,sys,tempfile,threading,time,uuid
from collections import Counter
from pathlib import Path
import httpx,uvicorn

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/"apps/api"))
live=sys.argv[1:]==["--free-ceiling=15"]
url=os.environ["RAYNEOPS_AI_BASE_URL"]
if not __debug__:
    raise SystemExit("Run without Python optimization to enforce all checks.")
if not (url.startswith("http://127.0.0.1:") and url.endswith("/v1")):
    raise SystemExit("Only a loopback Gateway can be used.")
if not live:
    assert os.environ.get("FORGE_CONTROLLED")=="1" and url!="http://127.0.0.1:4100/v1"
else:
    assert url=="http://127.0.0.1:4100/v1" and os.getenv("ULTRA_FREE_VERIFIED")=="YES"
alias="rayneops-engineer"
# Set the store before importing any application module, including test helpers.
scratch=tempfile.TemporaryDirectory(prefix="engineer-http-")
folder=scratch.name
os.environ.update(RAYNEOPS_AI_CHAT_MODEL=alias,SECRET_KEY=secrets.token_hex(32),
    DATABASE_URL="sqlite:///"+Path(folder,"api.db").as_posix(),CORE_STORE=str(Path(folder,"store")),
    CORE_SECONDS="30",ENGINEER_REPAIR="0")
from test_engineer import GRAPH,PAIR,LOADED,Assembly,compile_network,solve
from test_builder import SENSOR
from app.core import inference

@contextlib.contextmanager
def isolated():
    with scratch,socket.socket() as sock:
        from main import app
        from app.database import engine
        assert Path(engine.url.database).resolve().parent==Path(folder).resolve()
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
        server=uvicorn.Server(uvicorn.Config(app,log_level="critical",access_log=False))
        thread=threading.Thread(target=server.run,kwargs=dict(sockets=[sock]),daemon=True)
        thread.start()
        try:
            for _ in range(300):
                if server.started: break
                time.sleep(.1)
            assert server.started
            with httpx.Client(base_url=f"http://127.0.0.1:{port}/api/",timeout=90,trust_env=False) as c:
                auth=c.post("auth/register",json=dict(name="Demo",email=uuid.uuid4().hex+"@example.com",password=uuid.uuid4().hex))
                c.headers["Authorization"]="Bearer "+auth.json()["access_token"]
                yield c
        finally:
            server.should_exit=True
            thread.join(60)
            engine.dispose()


def turn(c,text,mode="gateway",**extra):
    result=c.post("builder/turns",json=dict(key=uuid.uuid4().hex,text=text,mode=mode,**extra))
    if result.is_error:
        detail=str(result.json().get("detail",""))
        raise RuntimeError(detail if detail.startswith(("Schema mismatch.","Gateway ","Inference deadline")) else "rejected")
    path="projects/"+result.json()["project"]+"/conversation"
    t=c.get(path).json()["turns"][-1]
    return path,t


def exercise(c,text):
    extra={}
    if text in (PAIR,"Set board length to 74 mm"):
        path,_=turn(c,SENSOR,"offline")
        extra=dict(project=path.split("/")[1],parent=c.get(path).json()["parent"])
        assert extra["parent"]
    start=time.monotonic()
    path,t=turn(c,text,**extra)
    elapsed=time.monotonic()-start
    if text.endswith("upper 1 kohm"):
        assert t["state"]=="clarification" and all(k in t["message"].lower() for k in ("lower","load"))
        assert not c.get(path).json()["parent"]
        return elapsed
    a=Assembly.model_validate(t["candidate"])
    if text==PAIR:
        assert a.board.width==37 and a.enclosure.length==92
    elif text.startswith("Set"):
        assert a.board.length==74
    else:
        parallel=1/(1/3.3+1/4.7)
        expected=2 if text==GRAPH else 5*parallel/(2.2+parallel)
        assert math.isclose(solve(compile_network(a))["nodes_V"]["OUT"],expected)
        target=path+"/"+t["id"]
        data=dict(choice="apply",digest=t["digest"])
        assert c.post(target,json=data|dict(digest="wrong")).status_code==409
        sid=c.post(target,json=data).json()["revision"]
        assert sid and c.post(target,json=data).json()["revision"]==sid
        assert c.get(path).json()["number"]==1
        deadline=time.monotonic()+100
        while True:
            result=c.get(path+"/results/"+sid).json()
            checks=result["events"]
            if checks and all(row["state"]=="completed" for row in checks):
                break
            assert time.monotonic()<deadline and not any(row["state"]=="failed" for row in checks)
            time.sleep(.5)
        snapshot=c.get(path.replace("/conversation","/snapshots")).json()["current"]
        saved=Assembly.model_validate(snapshot["assembly"])
        assert saved==a and math.isclose(solve(compile_network(saved))["nodes_V"]["OUT"],expected)
        assert snapshot["checks"]["circuit"]["files"]
    return elapsed


if not live:
    with isolated() as c:
        exercise(c,LOADED)
else:
    ids=[]
    durations=[]
    original=inference.completion
    async def observed(client,messages,trace):
        if len(ids)>=15: raise RuntimeError("ceiling")
        start=time.monotonic()
        try:
            return await original(client,messages,trace)
        finally:
            ids.append(trace[-1] if trace else "unknown")
            durations.append(time.monotonic()-start)
            print("request",ids[-1],"seconds",round(durations[-1],3),flush=True)
    inference.completion=observed
    os.environ["RAYNEOPS_AI_CHAT_MODEL"]=alias
    import asyncio
    async def probe():
        async with httpx.AsyncClient(timeout=49,trust_env=False) as client:
            await observed(client,[dict(role="user",content="Return a JSON object with ok true")],[])
    try:
        asyncio.run(probe())
    except Exception as exc:
        print("Gateway probe failed",type(exc).__name__,"0/12 benchmark attempted")
        print("AuditIds",",".join(ids))
        sys.exit(1)
    with isolated() as c:
        times=[]
        outcomes=Counter()
        workflow=[]
        graph_passed=False
        for i,text in enumerate(["Set board length to 74 mm",PAIR,LOADED,"Build a loaded divider with 5 V and an upper 1 kohm"]*3+[GRAPH]):
            start=time.monotonic()
            before=len(ids)
            status="failed"
            try:
                elapsed=exercise(c,text)
                print(i+1,"accepted",round(elapsed,3))
                status="accepted"
                if i<12:times.append(elapsed)
                else:graph_passed=True
            except RuntimeError as e:
                detail=str(e)
                status=("timeout" if "deadline" in detail or "timeout" in detail or "504" in detail else
                        "truncation" if "finish_length" in detail else
                        "schema" if detail.startswith("Schema mismatch.") else "rejected")
                print(i+1,detail[:120] if status=="schema" else status)
            except Exception as e:
                print(i+1,"failed",type(e).__name__)
            seconds=time.monotonic()-start
            print("workflow",round(seconds,3))
            if i<12:
                workflow.append(seconds)
                outcomes[status]+=1
                outcomes["attempted"]+=int(len(ids)>before)
                outcomes["unissued"]+=int(len(ids)==before)
        print("results",dict(outcomes),"timeout",outcomes["timeout"],"truncation",outcomes["truncation"],
              "schema",outcomes["schema"],"workflow total seconds",round(sum(workflow),3),"graph",graph_passed)
        print("accepted first pass",len(times),"/12 repaired 0 within 10",sum(t<=10 for t in times))
        if times:
            print("accepted p50 p95",*[sorted(times)[math.ceil(p*len(times))-1] for p in (.5,.95)])
    print("AuditIds",",".join(ids))


    if len(times)!=12 or max(times)>10 or not graph_passed or "unknown" in ids:
        sys.exit(1)
