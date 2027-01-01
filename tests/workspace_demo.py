"""Production browser checks on normal and isolated origins. Synthetic accounts only."""
import hashlib
import json
import sys
import uuid
import zipfile
from playwright.sync_api import expect, sync_playwright
import browser_demo as fixture

port = "3000" if "--normal" in sys.argv else "3127"
if port=="3000":
    fixture.env.pop("CORE_BROWSER_TEST",None)
origin = "http://127.0.0.1:"+port
out = fixture.out
errors = []


def check(page):
    fixture.isolate(page)
    page.set_default_timeout(60000)
    page.on("pageerror",lambda error: errors.append(str(error)))
    def button(name):
        return page.get_by_role("button", name=name, exact=True)
    def capture(label):
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.screenshot(path=out/(label+".png"))
        print(label,flush=True)
    page.goto(origin)
    page.get_by_text("Open ForgeMind",exact=False).wait_for()
    capture("landing")
    page.get_by_text("Open ForgeMind",exact=False).click()
    button("Create account").click()
    capture("auth")
    page.get_by_placeholder("Your name").fill("Student")
    page.get_by_placeholder("you@example.com").fill(uuid.uuid4().hex+"@example.com")
    page.get_by_placeholder("Min 8 characters").fill(uuid.uuid4().hex)
    page.keyboard.press("Enter")
    page.get_by_label("Describe your project").fill("Build a classroom sensor")
    capture("projects")
    button("Send").click()
    button("Workspace").click()
    button("Classroom sensor").click()
    button("Save revision").click()
    button("Run checks").wait_for()
    capture("workspace")
    if port=="3000":
        page.reload()
        button("Select R1").wait_for()
        page.set_viewport_size(dict(width=390,height=844))
        page.reload()
        button("Select R1").wait_for()
        capture("normal-mobile")
        return
    def execute():
        button("Run checks").click()
        expect(page.locator("footer")).to_contain_text("Selected 15 kΩ",timeout=100000)
        expect(page.locator("footer")).to_contain_text("fit · pass",timeout=100000)
    execute()
    page.get_by_label("Board length (mm)",exact=True).fill("74")
    button("Save revision").click()
    expect(page.locator("footer")).to_contain_text("fit · fail")
    button("AI assistant").click()
    button("Draft from request").click()
    button("Apply").scroll_into_view_if_needed()
    capture("review")
    button("Apply").click()
    execute()
    page.locator(".tabs").get_by_text("Mechanical").click()
    button("Orbit").click()
    page.locator('svg[aria-label="Generated STL"] polygon').first.wait_for()
    capture("orbit")
    button("Top").click()
    capture("fit")
    page.locator(".tabs").get_by_text("Simulation").click()
    page.locator(".report tbody tr").first.wait_for()
    capture("simulation")
    with page.expect_download() as event:
        button("Export project").click()
    path = fixture.tmp/"project.zip"
    event.value.save_as(path)
    with zipfile.ZipFile(path) as z:
        assert not z.testzip()
        for name,value in json.loads(z.read("manifest.json"))["sha256"].items():
            assert hashlib.sha256(z.read(name)).hexdigest()==value
    button("Schematic").click()
    r = button("Select R1")
    box = r.bounding_box()
    x,y=box["x"]+box["width"]/2,box["y"]+box["height"]/2
    page.mouse.move(x,y)
    page.mouse.down()
    page.mouse.move(x+35,y+15)
    page.mouse.up()
    button("Save revision").click()
    page.get_by_text("r4 · Saved").wait_for()
    page.reload()
    button("Select R1").press("Enter")
    assert page.get_by_label("Layout x").input_value()!="390"
    wire = page.get_by_label("R1.1 net")
    wire.fill("")
    button("Save revision").click()
    expect(page.locator("footer")).to_contain_text("unsupported")
    wire.fill("VIN")
    button("Save revision").click()
    expect(page.locator("footer")).to_contain_text("Selected 15 kΩ")
    for width,height in [(1280,720),(768,1024),(390,844)]:
        page.set_viewport_size(dict(width=width,height=height))
        page.reload()
        button("Select C1").wait_for()
        expect(page.locator("footer")).to_contain_text("fit · pass")
        capture("workspace-"+str(width))
        if width<1000:
            button("Inspector panel").click()
            button("AI assistant").click()
            capture("assistant-"+str(width))
            button("Close panel").click()
    button("Conversation").click()
    button("Projects menu").click()
    button("Sign out").click()
    button("Sign In").wait_for()


if __name__=="__main__":
    server=fixture.backend()
    try:
        web=fixture.start(["node","node_modules/next/dist/bin/next","start","-H","127.0.0.1","-p",port],
            fixture.root/"apps/web",origin)
        try:
            with sync_playwright() as playwright:
                browser=playwright.chromium.launch()
                page=browser.new_page(viewport={"width":1440,"height":900})
                try:
                    check(page)
                    assert not errors,errors
                    print("Passed",port,flush=True)
                except Exception:
                    print(page.locator("body").inner_text()[-650:],errors)
                    raise
                finally:
                    browser.close()
        finally:
            web.terminate()
            web.wait()
    finally:
        server.terminate()
        server.wait()
