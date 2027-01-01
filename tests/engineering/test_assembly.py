"""Disposable tests only. No default database engine in this process."""
import os
from pathlib import Path
import subprocess
import sys

import pytest
from pydantic import ValidationError

api = Path(__file__).resolve().parents[2]/"apps/api"
sys.path.insert(0,str(api))
from app.core.assembly import template, inspect, Assembly, fit, order


def test_sensor_and_fit():
    a = template()
    assert fit(a.board,[76,46,28])["clearance_mm"]==[3,3,16]
    a.board.length = 74
    assert fit(a.board,[76,46,28])["verdict"]=="fail"
    assert fit(a.board,[86,46,28])["verdict"]=="pass"
    assert inspect(template("divider"))["designs"]["circuit"]["top_kohm"]==10


def test_invalid_graph():
    a = template()
    a.pins.pop()
    assert inspect(a)["errors"]
    a.parts.append(a.parts[0])
    with pytest.raises(ValidationError):
        Assembly.model_validate(a.model_dump())
    with pytest.raises(ValueError):
        order({"fit":["cad"]})
    with pytest.raises(ValueError):
        order({"fit":["cad"],"cad":["fit"]})


def test_connected_project(tmp_path):
    env = os.environ | dict(DATABASE_URL="sqlite:///"+(tmp_path/"assembly.sqlite").as_posix(),
        CORE_STORE=str(tmp_path/"store"),PYTHONUTF8="1", CORE_SECONDS="30")
    subprocess.run([sys.executable,str(Path(__file__).with_name("connected.py")),str(tmp_path)],
        env=env,cwd=api,check=True,timeout=450)
