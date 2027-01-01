"""Existing Sprint 3 assembly -> migration -> real login, manual edit, restart and ZIP."""
from pathlib import Path
import os
import subprocess
import sys
import uuid
import zipfile
import json

import browser_demo as fixture
from playwright.sync_api import sync_playwright,expect


def seed():
    sys.path.insert(0,str(fixture.api))
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import inspect
    from app.database import SessionLocal,engine
    from app.auth import hash_password
    from app.models import User,Project
    from app.core.assembly import template
    from app.core.snapshots import save
    assert Path(engine.url.database).resolve()==Path(sys.argv[2]).resolve()/"demo.sqlite"
    command.upgrade(Config("alembic.ini"),"assembly_v1")
    assert not inspect(engine).has_table("builder_turns")
    with SessionLocal() as db:
        user=User(name="Student",email="returning@example.com",hashed_password=hash_password(sys.stdin.read().strip()))
        db.add(user)
        db.flush()
        p=Project(owner_id=user.id,title="Existing sensor")
        db.add(p)
        db.flush()
        save(db,p,[],template(),"before","Synthetic Sprint 3")


def journey(page,password):
    global server
    fixture.isolate(page)
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.set_default_timeout(60000)
    button=lambda name:page.get_by_role("button",name=name,exact=True)
    page.goto("http://127.0.0.1:3127/auth")
    page.get_by_placeholder("you@example.com").fill("returning@example.com")
    page.get_by_placeholder("Min 8 characters").fill(password)
    button("Sign In").click()
    button("Existing sensor").click()
    button("Workspace").click()
    page.get_by_label("Board length (mm)",exact=True).fill("74")
    button("Save revision").click()
    page.get_by_text("r2 · Saved",exact=True).wait_for()
    button("Conversation").click()
    composer=page.get_by_label("Describe your project")
    def edit():
        composer.fill("Change only the enclosure length to 90 mm")
        composer.press("Enter")
        button("Update all affected").wait_for()
    edit()
    button("Cancel").click()
    page.get_by_text("Cancelled. No design changes.").wait_for()
    server.terminate()
    server.wait()
    server=fixture.backend()
    page.reload()
    page.get_by_text("Cancelled. No design changes.").wait_for()
    edit()
    button("Update all affected").click()
    button("Download").wait_for(timeout=150000)
    expect(page.locator("article").last).to_contain_text("6 mm per end")
    with page.expect_download() as event:
        button("Download").click()
    dest=fixture.tmp/"returning.zip"
    event.value.save_as(dest)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        data=json.loads(z.read("project.json"))
        assert data["number"]==3 and data["assembly"]["board"]["length"]==74
        assert data["assembly"]["enclosure"]["length"]==90
    assert not errors
    print("Migrated assembly, manual edit, cancel, restart and package passed.")


if __name__=="__main__":
    if "--seed" in sys.argv:
        seed()
        sys.exit()
    password=uuid.uuid4().hex
    subprocess.run([sys.executable,str(Path(__file__).resolve()),"--seed",str(fixture.tmp)],
                   cwd=fixture.api,env=fixture.env,input=password,text=True,check=True)
    server=fixture.backend()
    try:
        web=fixture.start(["node","node_modules/next/dist/bin/next","start","-H","127.0.0.1","-p","3127"],
                          fixture.root/"apps/web","http://127.0.0.1:3127")
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch()
                journey(browser.new_page(viewport={"width":1440,"height":900}),password)
                browser.close()
        finally:
            web.terminate()
            web.wait()
    finally:
        server.terminate()
        server.wait()
