"""Isolated Windows verification. Pass stage names to rerun a subset."""
import json,os,secrets,shutil,socket,subprocess,sys,tempfile,time
from pathlib import Path
import psutil

sys.stdout.reconfigure(encoding="utf-8",errors="replace")

root=Path(__file__).resolve().parents[1]
web=root/"apps/web"
logs=Path(tempfile.mkdtemp(prefix="forge-evidence-"))
scratch=tempfile.TemporaryDirectory(prefix="forge-run-")
tmp=Path(scratch.name)
env={k:v for k,v in os.environ.items() if k.upper() in {
    "PATH","PATHEXT","SYSTEMROOT","WINDIR","SYSTEMDRIVE","COMSPEC","USERPROFILE","APPDATA","LOCALAPPDATA",
    "PROGRAMFILES","PROGRAMFILES(X86)","PROCESSOR_ARCHITECTURE","NUMBER_OF_PROCESSORS","HOME","VIRTUAL_ENV"}}
env.update(TEMP=str(tmp),TMP=str(tmp),SECRET_KEY=secrets.token_hex(32),CORE_SECONDS="30",MOCK_PORT="0",
           DATABASE_URL="sqlite:///"+(tmp/"test.sqlite").as_posix(),CORE_STORE=str(tmp/"storage"),
           PYTHONUTF8="1",PYTHONDONTWRITEBYTECODE="1",OPENBLAS_NUM_THREADS="1",NEXT_TELEMETRY_DISABLED="1",
           FORGE_TEST_API_PORT="8314",NEXT_PUBLIC_API_URL="http://127.0.0.1:8314/api")
assert Path(env["DATABASE_URL"][10:]).resolve().parent==tmp.resolve() and Path(env["CORE_STORE"]).parent==tmp
print("Evidence",logs,"scratch",tmp,"Python",sys.version.split()[0],flush=True)
stages={}
only=set(sys.argv[1:])
py=sys.executable


def run(label,args,cwd=root,timeout=600,extra=None):
    if only and label not in only:
        return
    start=time.monotonic()
    out=logs/(label+".log")
    with out.open("wb") as output:
        try:
            p=subprocess.Popen(args,cwd=cwd,env=env|(extra or {}),stdout=output,stderr=subprocess.STDOUT)
            try:
                code=p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                for child in psutil.Process(p.pid).children(recursive=True):
                    try:
                        child.kill()
                    except psutil.NoSuchProcess:
                        pass
                p.kill()
                p.wait()
                code=124
        except OSError:
            code=127
    for folder in tmp.glob("forge-browser-*"):
        for image in folder.glob("*.png"):
            if image.stem in {"light-1440","light-768","light-390","dark-1440","dark-768","dark-390","network-board","network-stack","network-bench","engineer-1440","engineer-390"}:
                dest=logs/image.name
                if not dest.exists():
                    shutil.copyfile(image,dest)
    duration=round(time.monotonic()-start,2)
    stages[label]={"exit":code,"seconds":duration}
    (logs/"matrix.json").write_text(json.dumps(stages,indent=2))
    print(label,code,duration,flush=True)
    if not label.startswith("scan") and label not in ("wheel","npm","licenses","pipcheck"):
        print(out.read_text(encoding="utf8",errors="replace")[-900:],flush=True)


try:
    install=tmp/"web"
    install.mkdir()
    for f in ("package.json","package-lock.json"):
        shutil.copyfile(web/f,install/f)
    if not only or only.intersection({"wheel","pipcheck","licenses","venv"}):
        # --target + PYTHONPATH would still expose unrelated packages in site-packages.
        with tempfile.TemporaryDirectory(dir=tmp) as isolated:
            env_dir=Path(isolated)/"venv"
            interpreter=str(env_dir/"Scripts/python.exe")
            if only:
                only.update({"venv","wheel"})
            run("venv",[py,"-m","venv",str(env_dir)])
            if stages["venv"]["exit"]==0:
                run("wheel",[interpreter,"-m","pip","--isolated","install","--no-compile","--no-input",
                    "--disable-pip-version-check","--timeout","12","--retries","1","-r","apps/api/requirements.txt"],
                    timeout=480,extra={"TEMP":isolated,"TMP":isolated})
                if stages["wheel"]["exit"]==0:
                    run("pipcheck",[interpreter,"-m","pip","check"])
                    run("licenses",[interpreter,"-c","from importlib.metadata import distributions;print([(d.name,d.version,d.metadata.get('License-Expression') or d.metadata.get('License','')[:48]) for d in distributions()])"])
    run("npm",["npm.cmd","ci","--ignore-scripts","--no-audit","--no-fund","--prefer-offline","--fetch-retries=1"],install,360)
    run("node",["node","--version"])
    run("kicad",["kicad-cli","version"])
    run("ngspice",["ngspice","--version"])
    run("engineering",[py,"-m","pytest","tests/engineering","-q","-p","no:cacheprovider","--tb=short","--durations=8"],timeout=1200)
    run("recovery",[py,"tests/recovery_demo.py"])
    for i in range(2):
        run("timing"+str(i),[py,"tests/measure_core.py"])
    if "test" in json.loads((web/"package.json").read_bytes())["scripts"]:
        run("frontend",["npm.cmd","test"],web)
    else:
        print("Frontend unit script unavailable")
    run("types",[str(web/"node_modules/.bin/tsc.cmd"),"--noEmit","--incremental","false"],web)
    run("lint",["npm.cmd","run","lint"],web)
    run("build",["npm.cmd","run","build"],web)
    if stages.get("build",{}).get("exit",0)==0:
        for name in ("network","returning","builder","workspace","browser","upgrade","engineer"):
            run(name,[py,"-u","tests/"+("returning" if name=="upgrade" else name)+"_demo.py"],
                extra={"FORGE_UPGRADE_FROM":"conversation_v1"} if name=="upgrade" else {})
    for i,folder in enumerate(("apps/api/app","apps/api/migrations","apps/web/app","apps/web/components","apps/web/lib","tests")):
        run("scan"+str(i),["gitleaks","dir",folder,"--no-banner","--redact","--log-level","error"])
    run("normal",["npm.cmd","run","build"],web,extra={"NEXT_PUBLIC_API_URL":"http://127.0.0.1:8000/api"})
finally:
    scratch.cleanup()
sys.exit(int(not stages or any(v["exit"] for v in stages.values())))
