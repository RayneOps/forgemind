# Sprint 4 · Describe it, build it, edit it

Baseline 36835731ec412fa058f9af739c41f91a8ebd2ce8. The root prompt was absent. Used the complete supplied Sprint 4 document. Sprint 3 publication checks at that tree passed 65 engineering tests, standalone recovery, TypeScript, lint and production build. No Git writes during Sprint 4. The tracked owner database is out of scope.

## One-minute founder walkthrough

1. Sign in. The empty composer is the starting point. Choose Classroom sensor to populate the complete request, read it and press Enter. This uses the explicit local mode without credentials.
2. Watch the actual enclosure and circuit jobs. Check the shell volume, side gap and selected resistance. Open the workspace, select R1, then return to Conversation.
3. Send “Set board length to 74 mm”. Compare the predicted 1 mm gap against the 2 mm requirement. Approve and inspect the failure. The electrical result stays current.
4. Send “Change only the enclosure length to 90 mm”. Review the 6 mm end gap and apply. Download the revised ZIP.
5. Start a new conversation and choose Solar panel. The brief asks for ratings and acknowledges unsupported conversion checks. Cold workers may extend the walkthrough.

## Local setup

Use Python 3.14 and Node 24. In a fresh checkout run the following once from the repository root. For an existing working environment skip installation.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r apps/api/requirements.txt pytest playwright psutil
.\.venv\Scripts\python.exe -m playwright install chromium
Push-Location apps/web
npm.cmd ci
Pop-Location
```

Choose free ports before starting. Do not stop another application. Run in PowerShell from the root. This creates a new private workspace. Reuse its paths for a restart. Uvicorn starts migrations automatically.

```powershell
Get-NetTCPConnection -State Listen -LocalPort 8000,3000,3127,4100 -ErrorAction SilentlyContinue
if (Test-Path .venv/Scripts/python.exe) { $env:Path = (Resolve-Path .venv/Scripts).Path + ";" + $env:Path }
$local = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("forge-" + [guid]::NewGuid()))
$env:DATABASE_URL="sqlite:///" + ($local.FullName.Replace("\","/")) + "/builder.sqlite"
$env:CORE_STORE=Join-Path $local.FullName "private"
$env:SECRET_KEY=python -c "import secrets; print(secrets.token_hex(32))"
$env:CORE_SECONDS="30"
$env:RAYNEOPS_AI_API_KEY=" "
$env:RAYNEOPS_AI_CHAT_MODEL="rayneops-gem"
Set-Location apps/api
python -c "from app.database import engine; from pathlib import Path; print(Path(engine.url.database).resolve())"
```

Verify the printed path is inside the new folder. Then start the API with `python -m uvicorn main:app --host 127.0.0.1 --port 8000`. For an explicitly configured private environment follow [Gateway](AI_GATEWAY.md) and check the database target before starting. No key is necessary for local tools.

In a separate terminal at the root

```powershell
Set-Location apps/web
$env:NEXT_PUBLIC_API_URL="http://127.0.0.1:8000/api"
npm.cmd run build
npm.cmd run start -- -H 127.0.0.1 -p 3000
```

Open http://127.0.0.1:3000. Stop local services before browser verification. In the root using the installed Python environment

```powershell
$env:DATABASE_URL="sqlite://"
$env:PYTHONUTF8="1"
$env:CORE_SECONDS="30"
$env:OPENBLAS_NUM_THREADS="1"
$env:MOCK_PORT="0"
python -m pytest tests/engineering -q
python tests/recovery_demo.py
python tests/measure_core.py
Push-Location apps/web
.\node_modules\.bin\tsc.cmd --noEmit
npm.cmd run lint
npm.cmd run build
Pop-Location
python tests/builder_demo.py
python tests/returning_demo.py
python tests/browser_demo.py
python tests/workspace_demo.py
python tests/workspace_demo.py --normal
```

If port 8000 is occupied, leave it alone. In the same verification shell set both variables below before building and running browser scripts. Rebuild with the normal public URL afterwards. The fixture checks its own child listener before making requests.

```powershell
$env:FORGE_TEST_API_PORT="8314"
$env:NEXT_PUBLIC_API_URL="http://127.0.0.1:8314/api"
```

## Implementation map

* API registration in apps/api/main.py. The additive migration is apps/api/migrations/versions/conversation_v1.py. The app/core modules conversation.py, planning.py and builder_status.py define persisted turns, trusted operations and diagnostics. app/routers/builder.py binds them to existing snapshots, workers and exports. core/gateway.py and core/snapshots.py extend shared behaviour.
* apps/web/app/dashboard/page.tsx coordinates conversation and Workspace. See components/builder, components/workspace/Studio.tsx and lib/builder.ts. Theme bootstrapping is in app/layout.tsx with app/builder.css and studio.css.
* Tests in tests/engineering/test_builder.py, builder_journey.py and tests/builder_demo.py. Previous browser scripts now enter through chat. [Evidence](sprint4/EVIDENCE.md) records exact outcomes.

## File inventory

Paths relative to the repository root. Existing owner databases and prior reference packages remain outside this change.

| Area | Files |
| --- | --- |
| API | apps/api/.env.example, apps/api/main.py, apps/api/migrations/versions/conversation_v1.py |
| apps/api/app | core/builder_status.py, core/conversation.py, core/gateway.py, core/planning.py, core/snapshots.py, routers/builder.py |
| apps/web | app/layout.tsx, app/studio.css, app/builder.css, app/dashboard/page.tsx, lib/builder.ts |
| apps/web/components | builder/Conversation.tsx, builder/Library.tsx, builder/Outputs.tsx, builder/Review.tsx, builder/Settings.tsx, workspace/Legacy.tsx, workspace/Studio.tsx |
| tests | engineering/test_builder.py, engineering/builder_journey.py, browser_demo.py, builder_demo.py, returning_demo.py, workspace_demo.py |
| Guidance | README.md and docs/{START_HERE,ARCHITECTURE,AI_GATEWAY,CAPABILITIES,UI_SYSTEM,BUILD_LOG,DECISIONS,DEPENDENCIES,SPRINT_4}.md |
| Verification | docs/sprint4/EVIDENCE.md and linked synthetic PNGs |

The embedded editor receives the active project ID directly, including its older experiment tools. Manual saves refresh conversation context while keeping editor selection. Chat approvals reload the editor from the accepted snapshot. Proposal validation compares the saved parent and the client draft digest. Treat browser draft storage as tab-local and save a revision before switching devices.
