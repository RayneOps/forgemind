"""Production Next build plus two API lifetimes. Synthetic local account only."""
import os,sys,json,uuid,time,subprocess,tempfile,urllib.request,hashlib,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

root=Path(__file__).resolve().parents[1]
api=root/"apps/api"
out=Path(tempfile.mkdtemp(prefix="forge-browser-"))
print("Browser evidence directory",out,flush=True)
out.mkdir(parents=True,exist_ok=True)
tmp=Path(tempfile.mkdtemp(prefix="sensor-"))
env=os.environ|dict(CORE_BROWSER_TEST="1",DATABASE_URL="sqlite:///"+tmp.as_posix()+"/demo.sqlite",CORE_STORE=str(tmp/"private"),
    SECRET_KEY=uuid.uuid4().hex,PYTHONUTF8="1")
for key in ("RAYNEOPS_AI_BASE_URL","RAYNEOPS_AI_API_KEY","RAYNEOPS_AI_CHAT_MODEL"):
    env.pop(key,None)

def start(cmd,cwd,url):
    # A health response from an existing service is not proof that our child started.
    import socket
    from urllib.parse import urlsplit
    target=urlsplit(url)
    with socket.socket() as guard:
        if hasattr(socket,"SO_EXCLUSIVEADDRUSE"):
            guard.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        guard.bind(("127.0.0.1",target.port))
    proc=subprocess.Popen(cmd,cwd=cwd,env=env)
    try:
        for _ in range(300):
            if proc.poll()!=None:
                raise RuntimeError("Local server failed to start")
            try:
                import psutil
                if not any(c.status=="LISTEN" and c.laddr.port==target.port
                           for c in psutil.Process(proc.pid).net_connections(kind="tcp")):
                    time.sleep(.5)
                    continue
                urllib.request.urlopen(url,timeout=2).close()
                return proc
            except OSError:
                time.sleep(1)
        raise TimeoutError(url)
    except BaseException:
        proc.terminate()
        raise

def backend():
    assert env["DATABASE_URL"]=="sqlite:///"+tmp.as_posix()+"/demo.sqlite"
    port=str(int(os.environ.get("FORGE_TEST_API_PORT","8000")))
    return start([sys.executable,"-m","uvicorn","main:app","--host","127.0.0.1","--port",port,"--log-level","warning"],api,"http://127.0.0.1:"+port+"/api/health")

def isolate(page):
    """Never send registration to a server other than this test origin."""
    from urllib.parse import urlsplit
    port=int(os.environ.get("FORGE_TEST_API_PORT","8000"))
    def guard(route):
        target=urlsplit(route.request.url)
        if target.hostname!="127.0.0.1" or target.port not in (3127,3000,port):
            route.abort()
        else:
            route.continue_()
    page.route("**/*",guard)


def run(page):
    isolate(page)
    global server
    page.set_default_timeout(60000)
    page.on("response",lambda response:print(response.status,response.url.split("?")[0],flush=True) if response.status>=400 else None)
    page.on("pageerror",lambda err:print("Page error",err))
    page.goto("http://127.0.0.1:3127/auth")
    button=lambda name:page.get_by_role("button",name=name,exact=True)
    button("Create account").click()
    page.get_by_placeholder("Your name").fill("Student")
    page.get_by_placeholder("you@example.com").fill(uuid.uuid4().hex+"@example.com")
    page.get_by_placeholder("Min 8 characters").fill(uuid.uuid4().hex)
    button("Create Account").click()
    page.get_by_label("Describe your project").fill("What can I build?")
    button("Send").click()
    button("Workspace").click()
    page.get_by_text("Project tools",exact=True).click()
    button("Experiments").click()
    area=page.locator("section.core")
    manifest=[]
    def generate(label,verdict):
        button("Generate and test").click()
        page.wait_for_function("""()=>{const el=document.querySelector('section.core');return el && (/Execution · (failed|cancelled)/.test(el.innerText)||el.querySelector('[role=alert]')||el.innerText.includes('Download '))}""",timeout=210000)
        print(label,area.inner_text()[-750:],flush=True)
        expect(area).to_contain_text("Design · "+verdict,timeout=10000)
        if label.startswith("cad"):
            area.locator('svg[aria-label="Generated STL"] polygon').first.wait_for()
        else:
            expect(area.locator("tbody tr")).to_have_count(4,timeout=60000)
        area.screenshot(path=out/(label+".png"))
    def download(ext,label):
        with page.expect_download() as event:
            button("Download "+ext.upper()).click()
        path=tmp/(label+"."+ext)
        event.value.save_as(path)
        manifest.append(dict(file=path.name,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        return path
    expect(button("Generate and test")).to_be_enabled(timeout=90000)
    button("Extract example").click()
    generate("cad80","pass")
    part=download("step","original")
    download("stl","original")
    page.locator("#length").fill("90")
    generate("cad90","pass")
    download("step","revised")
    download("stl","revised")
    server.terminate()
    server.wait()
    server=backend()
    page.reload()
    if not button("Generate and test").is_visible():
        page.get_by_text("Project tools",exact=True).first.wait_for()
        if not button("Experiments").is_visible():
            page.get_by_text("Project tools",exact=True).click()
        button("Experiments").click()
    area.get_by_text("Historical · 80 mm",exact=False).first.click()
    button("Download STEP").wait_for()
    assert download("step","restarted").read_bytes()==part.read_bytes()
    area.screenshot(path=out/"restart.png")
    subprocess.run([sys.executable,"-c","from app.core.geometry import reopen;from app.core.contracts import PRESETS;from pathlib import Path;import sys;print(reopen(PRESETS[0],Path(sys.argv[1]),Path(sys.argv[2])))",str(part),str(tmp/"original.stl")],cwd=api,env=env,check=True)
    button("RC selection").click()
    generate("wide","pass")
    archive=download("zip","wide")
    subprocess.run([sys.executable,"-m","app.core.replay",str(archive)],cwd=api,env=env,check=True)
    with zipfile.ZipFile(archive) as z:
        version=json.loads(z.read("manifest.json"))

    page.locator("#lower_V").fill("3.15")
    page.locator("#upper_V").fill("3.17")
    generate("narrow","fail")
    narrow=download("zip","narrow")
    subprocess.run([sys.executable,"-m","app.core.replay",str(narrow)],cwd=api,env=env,check=True)
    area.get_by_text("Historical · 3–3.3 V",exact=False).first.click()
    button("Download ZIP").wait_for()
    expect(area.locator("tbody tr")).to_have_count(4,timeout=60000)
    area.screenshot(path=out/"history.png")
    for name in ("original.step","original.stl","revised.step","revised.stl","narrow.zip"):
        (out/name).write_bytes((tmp/name).read_bytes())
    (out/"example.zip").write_bytes(archive.read_bytes())
    (out/"run.json").write_text(json.dumps(dict(downloads=manifest,environment=version,seconds=env.get("CORE_SECONDS","30"),memory=env.get("CORE_MIB","512")),indent=2),encoding="utf8")
    for title,metric,slug in [("Unloaded divider","output_V","divider"),
                              ("Damped oscillator","final_m","oscillator"),
                              ("Simple pendulum","period_s","pendulum")]:
        button(title).click()
        button("Generate and test").click()
        expect(area).to_contain_text(metric,timeout=60000)
        expect(area).to_contain_text("Checks · passed")
        expect(area).to_contain_text("Design · not evaluated")
        area.screenshot(path=out/(slug+".png"))
        archive=download("zip",slug)
        subprocess.run([sys.executable,"-m","app.core.replay",str(archive)],cwd=api,env=env,check=True)
    button("RC selection").click()
    button("RayneOps Gateway").click()
    expect(button("Generate and test")).to_be_disabled()
    button("Extract draft").click()
    expect(area.get_by_role("alert")).to_contain_text("unavailable",timeout=15000)
    button("Offline form").click()
    button("Use reviewed form only").click()
    expect(button("Generate and test")).to_be_enabled()
    print("Browser journey passed",flush=True)

if __name__=="__main__":
    server=backend()
    try:
        web=start(["node","node_modules/next/dist/bin/next","start","-H","127.0.0.1","-p","3127"],root/"apps/web","http://127.0.0.1:3127/auth")
        try:
            with sync_playwright() as playwright:
                browser=playwright.chromium.launch()
                run(browser.new_page(viewport={"width":1600,"height":1100}))
                browser.close()
        finally:
            web.terminate()
            web.wait()
    finally:
        server.terminate()
        server.wait()
