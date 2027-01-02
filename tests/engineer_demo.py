"""Controlled object provider plus production browser. No upstream access."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json,threading,sys,uuid
from playwright.sync_api import sync_playwright,expect
import browser_demo as f
sys.path.insert(0,str(f.root/"tests/engineering"))
from test_engineer import GRAPH,graph,proposal

origin="http://127.0.0.1:3127"
alias="rayneops-engineer"


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def reply(self,value):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(value).encode())

    def do_GET(self):
        assert self.path=="/v1/models"
        self.reply({"data":[{"id":alias}]})

    def do_POST(self):
        assert self.path=="/v1/chat/completions"
        data=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert data["model"]==alias and data["max_tokens"]==4096 and not data["stream"]
        assert json.loads(data["messages"][1]["content"])["request"]==GRAPH
        self.reply(dict(model=alias,choices=[dict(finish_reason="stop",message=dict(content=proposal(graph()).model_dump_json()))]))


def journey(page):
    f.isolate(page)
    page.set_default_timeout(60000)
    errors=[]
    page.on("pageerror",lambda e:errors.append(type(e).__name__))
    btn=lambda name:page.get_by_role("button",name=name,exact=True)
    page.goto(origin+"/auth")
    btn("Create account").click()
    for label,value in zip(["Your name","you@example.com","Min 8 characters"],
                           ["Fixture",uuid.uuid4().hex+"@example.com",uuid.uuid4().hex]):
        page.get_by_placeholder(label).fill(value)
    btn("Create Account").click()
    mode=page.get_by_label("Builder mode")
    expect(mode).to_have_value("offline",timeout=30000)
    mode.select_option("gateway")
    prompt=page.get_by_label("Describe your project")
    prompt.fill(GRAPH)
    prompt.press("Enter")
    btn("Apply all").wait_for()
    page.get_by_text("Draft bill of materials").wait_for()
    page.get_by_text("Board and mechanical envelope",exact=False).click()
    btn("3D envelopes").click()
    page.get_by_label("Assembly envelope projection").wait_for()
    expect(page.get_by_text("Gateway · rayneops-engineer",exact=False)).to_be_visible(timeout=30000)
    for width in (1440,390):
        page.set_viewport_size(dict(width=width,height=940))
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.screenshot(path=f.out/f"engineer-{width}.png")
    page.reload()
    expect(mode).to_have_value("gateway",timeout=30000)
    btn("Apply all").click()
    article=page.locator("article").last
    import re
    expect(article).to_contain_text(re.compile(r"OUT = 2 V|(?:circuit|enclosure) failed\."),timeout=150000)
    expect(article).to_contain_text("OUT = 2 V")
    expect(article).to_contain_text("Verified shell volume",timeout=90000)
    expect(article).to_contain_text("Fit pass",timeout=90000)
    assert not errors
    print("Engineer graph, board, shell, mobile, persisted mode and 2 V verified")


with ThreadingHTTPServer(("127.0.0.1",0),Handler) as provider:
    threading.Thread(target=provider.serve_forever,daemon=True).start()
    f.env.update(RAYNEOPS_AI_API_KEY=uuid.uuid4().hex,RAYNEOPS_AI_BASE_URL=f"http://127.0.0.1:{provider.server_port}/v1",
                 RAYNEOPS_AI_CHAT_MODEL=alias)
    api=f.backend()
    try:
        web=f.start(["node","node_modules/next/dist/bin/next","start","-H","127.0.0.1","-p","3127"],f.root/"apps/web",origin)
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch()
                try:
                    journey(browser.new_page(viewport=dict(width=1440,height=940)))
                finally:
                    browser.close()
        finally:
            web.terminate()
            web.wait()
    finally:
        api.terminate()
        api.wait()
        provider.shutdown()
