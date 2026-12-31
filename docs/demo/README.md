# Classroom sensor demonstration

[One-page evidence summary, screenshots and actual outputs](EVIDENCE.md)

## Windows PowerShell

Use the repository root and Python 3.14.3, Node 24.14.1 and GCC for host firmware tests. Installation may require registry access. The recorded runs use preinstalled packages. Use a fresh folder for a new session, keep the same folder for a restart.

```powershell
$demo = Join-Path $env:TEMP ("sensor-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $demo
$env:DATABASE_URL = "sqlite:///" + ($demo.Replace("\","/")) + "/demo.sqlite"
$env:CORE_STORE = Join-Path $demo "private"
$env:SECRET_KEY = python -c "import secrets;print(secrets.token_hex(32))"
$env:CORE_SECONDS = "30"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r apps/api/requirements.txt
Set-Location apps/api
python -m alembic upgrade head
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Second terminal from root

```powershell
Set-Location apps/web
npm.cmd ci
npm.cmd run build
npm.cmd run start -- -H 127.0.0.1
```

If port 3000 is occupied, use a separate terminal with CORE_BROWSER_TEST set to 1 before starting the API and pass -p 3127 to Next. Open http://127.0.0.1:3127/auth. The browser harness uses this alternative automatically.

Use [the walkthrough](../START_HERE.md). Stop with Ctrl+C. For restart rerun only uvicorn in the same terminal. The original recovery capture used 150 seconds. Current checks retain the 30-second target, RSS ceiling 512 MiB. Never point DATABASE_URL at the tracked database.

For automated reproduction stop both servers first. From the root in the activated environment

```powershell
python -m pip install -r apps/api/requirements-test.txt
python -m playwright install chromium
$env:PYTHONUTF8 = "1"
$env:CORE_SECONDS = "30"
python -m pytest tests/engineering -s -q --basetemp="$env:TEMP/forge-test-$([guid]::NewGuid())"
python -u tests/browser_demo.py
Set-Location apps/api
python -m app.core.replay ../../docs/demo/example.zip
python -m app.core.replay ../../docs/demo/narrow.zip
```

## 90 seconds

| Time | Action and narration |
|---|---|
| 0–15 | A student needs an editable housing and a resistor that still works when parts vary. We are using offline examples and independent tests. |
| 15–40 | Review 80 × 50 × 30 mm with 2 mm walls and floor. Run, rotate the saved mesh and open the downloaded STEP. Show the 90 mm revision alongside the original. |
| 40–65 | Show 5 V charging 10 µF. Inspect 15 kΩ across the nominal and four corners. The 12 kΩ option charges too far by 150 ms. |
| 65–80 | Tighten only the limits to 3.15–3.17 V. Nominal still passes. The extremes miss. No candidate works. |
| 80–90 | Reopen the earlier revision and its evidence ZIP. State that there are no physical measurements or integrated checks. |

Use prepared historical revisions for slow cold starts and explicitly label them as saved runs. See [pilot protocol](PILOT.md).
