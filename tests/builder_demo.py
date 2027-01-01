"""Sprint 4 UI verification against production Next with no provider credentials."""
import hashlib
import json
import time
import uuid
import zipfile
from playwright.sync_api import sync_playwright, expect
import browser_demo as fixture
from engineering.test_builder import SENSOR, SOLAR

origin="http://127.0.0.1:3127"
out=fixture.out
errors=[]


def journey(page):
    fixture.isolate(page)
    global server
    page.set_default_timeout(45000)
    page.on("pageerror",lambda error:errors.append(str(error)))
    button=lambda name:page.get_by_role("button",name=name,exact=True)
    composer=page.get_by_label("Describe your project")
    article=page.locator("article").last

    def capture(name):
        page.wait_for_timeout(380)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=out/(name+".png"))
        print(name,flush=True)

    def send(text):
        expect(composer).to_be_enabled(timeout=30000)
        count=page.locator("article").count()
        composer.fill(text)
        composer.press("Enter")
        expect(page.locator("article")).to_have_count(count+1,timeout=30000)
        expect(article.locator(".bubble")).to_contain_text(text[:24],timeout=15000)

    def approve():
        article.get_by_text("Update all affected",exact=True).click()
        article.locator(".output").wait_for()

    def ready(answer):
        expect(article).to_contain_text(answer,timeout=135000)
        article.get_by_text("Download",exact=True).wait_for(timeout=135000)
        article.locator(".output").scroll_into_view_if_needed()

    page.goto(origin+"/auth")
    button("Create account").click()
    page.get_by_placeholder("Your name").fill("Student")
    page.get_by_placeholder("you@example.com").fill(uuid.uuid4().hex+"@example.com")
    page.get_by_placeholder("Min 8 characters").fill(uuid.uuid4().hex)
    button("Create Account").click()
    composer.wait_for()
    expect(composer).to_be_focused(timeout=15000)
    assert page.evaluate("getComputedStyle(document.documentElement).colorScheme")=="light"
    composer.press("Shift+Enter")
    expect(composer).to_have_value("\n")
    composer.fill("")
    capture("empty")
    page.get_by_label("Theme",exact=True).select_option("dark")
    page.reload()
    composer.wait_for()
    assert page.evaluate("getComputedStyle(document.documentElement).colorScheme")=="dark"
    capture("dark")
    page.get_by_label("Theme",exact=True).select_option("light")
    page.get_by_label("Builder mode").select_option("gateway")
    composer.fill(SENSOR)
    button("Send").click()
    expect(page.locator(".conversation [role=alert]")).to_contain_text("Gateway unavailable")
    expect(composer).to_have_value(SENSOR)
    page.get_by_label("Builder mode").select_option("offline")
    start=time.monotonic()
    send(SENSOR)
    ready("Selected 15 kΩ")
    expect(article).to_contain_text("22,112")
    expect(article).to_contain_text("3 mm per end")
    print("Initial build seconds",time.monotonic()-start,flush=True)
    capture("build")
    project_url=page.url
    send("Set board length to 74 mm")
    expect(article).to_contain_text("1 mm per end")
    expect(article).to_contain_text("Reuse · enclosure, circuit")
    approve()
    ready("Fit fail")
    capture("failed-fit")
    send("Change only the enclosure length to 90 mm")
    expect(article).to_contain_text("6 mm per end")
    article.locator(".proposal").scroll_into_view_if_needed()
    capture("impact")
    approve()
    ready("24,232")
    capture("accepted")
    send("Tighten the voltage range to 3.15–3.17 V")
    approve()
    ready("No candidate")
    capture("failed-requirement")
    button("Workspace").click()
    button("Select R1").wait_for()
    capture("workspace")
    board=page.get_by_label("Board length (mm)",exact=True)
    board.fill("73")
    button("Save revision").wait_for()
    button("Conversation").click()
    expect(page.get_by_text("Unsaved workspace draft",exact=False)).to_be_visible()
    send("What is the current board length?")
    expect(article).to_contain_text("Board 74")
    button("Workspace").click()
    expect(board).to_have_value("73")
    button("Save revision").click()
    page.get_by_text("r5 · Saved",exact=True).wait_for()
    button("Conversation").click()
    send("What is the current board length?")
    expect(article).to_contain_text("Board 73")
    send("Change only the enclosure length to 92 mm")
    article.get_by_text("Cancel",exact=True).click()
    expect(article).to_contain_text("Cancelled")
    server.terminate()
    server.wait()
    server=fixture.backend()
    page.reload()
    expect(article).to_contain_text("Cancelled")
    send("Set board length to 72 mm and change the enclosure length to 94 mm")
    button("Review individually").click()
    page.locator(".proposal input").last.click()
    expect(page.locator(".proposal input").last).not_to_be_checked()
    expect(article).to_contain_text("7 mm per end")
    button("Apply selected").click()
    ready("7 mm per end")
    with page.expect_download() as event:
        article.get_by_text("Download",exact=True).click()
    dest=fixture.tmp/"revised.zip"
    event.value.save_as(dest)
    with zipfile.ZipFile(dest) as package:
        assert package.testzip() is None
        design=json.loads(package.read("project.json"))["assembly"]
        assert design["board"]["length"]==72 and design["enclosure"]["length"]==90
        for name,value in json.loads(package.read("manifest.json"))["sha256"].items():
            assert hashlib.sha256(package.read(name)).hexdigest()==value
    button("New project").click()
    send(SOLAR)
    expect(article).to_contain_text("MPPT")
    expect(page.locator("article")).to_have_count(1)
    capture("clarification")
    page.set_viewport_size(dict(width=768,height=1024))
    capture("tablet")
    page.set_viewport_size(dict(width=390,height=844))
    capture("mobile")
    send("<script>window.forgeInjected=1</script>")
    assert not page.evaluate("window.forgeInjected")
    page.goto(project_url)
    expect(article).to_contain_text("7 mm per end",timeout=60000)
    capture("mobile-result")
    assert not errors,errors
    print("Builder journey passed",flush=True)


if __name__=="__main__":
    server=fixture.backend()
    try:
        web=fixture.start(["node","node_modules/next/dist/bin/next","start","-H","127.0.0.1","-p","3127"],fixture.root/"apps/web",origin)
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch()
                page=browser.new_page(viewport={"width":1440,"height":900},color_scheme="dark")
                try:
                    journey(page)
                except Exception:
                    print(page.locator("body").inner_text()[-600:],errors)
                    raise
                finally:
                    browser.close()
        finally:
            web.terminate()
            web.wait()
    finally:
        server.terminate()
        server.wait()
