# Sprint 3 · owner log

31 December 2026 WAT. The checkout had no root ForgeMind_Sprint3_Codex.md. Used the complete supplied attachment. Read the prior sprint docs, manifest and browser fixture. No AGENTS.md. HEAD 8b101c5c7ca3efefda8d571163c800eeecdc98af. Only tracked modification on arrival was the private database. No Git writes.

22:52 · Confirmed temporary SQLite paths in tests/engineering/test_core.py and tests/browser_demo.py. Baseline with 30 s workers, synthetic accounts, isolated output and test-only 3127. Checked availability of 8000, 3127, 4100 and 3000 before launch. Started engineering pytest, frontend type checks, lint, build and Chromium. Port 4100 was free. Read the sibling Gateway route and schema declarations only. Never read a real .env or owner database.

Baseline engineering tests 61 passed in 286.89 s. TypeScript, lint and Next production build passed. Reviewed baseline auth, projects and CAD captures. Ignore audit in LOCAL_FILES.md. Six Gateway tests passed with MOCK_PORT=4100 in 3.86 s. Live inference unverified.

Added assembly_v1, snapshot APIs, fit, reviewed instructions, dependency binding and target-only evaluation. Running synthetic acceptance tests. UI inventory in UI_SYSTEM.md.


Browser baseline passed, including archive replay and restart. Production connected journey passed on 3127 at all four viewport sizes. Compared captures and adjusted wiring labels, project sorting width, mobile sheets, chart focus and results layout. The first full rerun hit a 4100 bind conflict. No request was sent to that listener. Seven Gateway tests subsequently passed with a dynamically allocated local server. See [release evidence](sprint3/EVIDENCE.md).

## Handoff

Completed the connected classroom workflow, private export, history, offline instructions, Gateway mock, route redesign and regression checks. 65 engineering tests passed. The subsequent heartbeat recovery fix passed a separate restart test in both Python environments. Production frontend checks and both browser origins passed. The [evidence report](sprint3/EVIDENCE.md) links all 16 screenshots and documents timing and limitations. See the owner command groups below for the explicit file list.

Partial coverage remains in secondary tool styling, arbitrary schematic layouts, mobile interaction outside Chromium and live provider validation. Connected instructions use deterministic offline parsing. Gateway drafting is in Experiments. No live provider was authorised. The tracked database and withdrawn CAD package versions require private review before distribution. The workspace remains uncommitted.

## Run locally in PowerShell

Use Python 3.14 and Node 24. Work from the ForgeMind root. For a fresh environment run the following once. Skip the install block for a working existing environment. These are manual owner instructions.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r apps/api/requirements.txt pytest playwright
.\.venv\Scripts\python.exe -m playwright install chromium
Push-Location apps/web
npm.cmd ci
Pop-Location
```

For a local demo use a fresh directory even in an existing checkout. Verify no other service has the ports. Use another terminal for the web server. Do not stop unrelated services. Leave the Gateway off for offline mode.

```powershell
Get-NetTCPConnection -State Listen -LocalPort 3000,3127,4100,8000 -ErrorAction SilentlyContinue
if (Test-Path .venv/Scripts/python.exe) { $env:Path = (Resolve-Path .venv/Scripts).Path + ";" + $env:Path }
$demo = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("forge-" + [guid]::NewGuid()))
$env:DATABASE_URL = "sqlite:///" + ($demo.FullName.Replace("\","/")) + "/demo.sqlite"
$env:CORE_STORE = Join-Path $demo.FullName "private"
$env:SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
$env:CORE_SECONDS = "30"
$env:RAYNEOPS_AI_API_KEY = " "
Set-Location apps/api
python -c "from app.database import engine; from pathlib import Path; print(Path(engine.url.database).resolve())"
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Confirm the printed location is inside the new temporary folder before starting Uvicorn. For an intentionally configured local API with a separate reviewed database and a dedicated development key, use a fresh terminal, set up apps/api/.env privately using .env.example as a guide, and check the resolved database before startup. Never overwrite an existing file. The API migrates on startup.

```powershell
Set-Location apps/api
python -c "from dotenv import load_dotenv; load_dotenv('.env'); from app.database import engine; from pathlib import Path; print(Path(engine.url.database).resolve())"
python -m uvicorn main:app --env-file .env --host 127.0.0.1 --port 8000
```

In the second terminal from the repository root

```powershell
Set-Location apps/web
$env:NEXT_PUBLIC_API_URL="http://127.0.0.1:8000/api"
npm.cmd run build
npm.cmd run start -- -H 127.0.0.1 -p 3000
```

Open http://127.0.0.1:3000. Stop both processes with Ctrl+C before running browser tests. See [Gateway setup](AI_GATEWAY.md) for the isolated mock.

## Demonstration guide

1. Open ForgeMind, create a synthetic user, select Classroom example and Start Project.
2. Review the circuit and synthetic board assumptions. Save revision and Run checks. Inspect the 15 kΩ selection and 3 mm horizontal gaps.
3. In Inspector set Board length to 74 mm and save. Fit fails at 1 mm. The electrical evidence is unchanged.
4. Open AI assistant. Draft the length change to 90 mm, inspect the diff, apply and run. Open Mechanical, then Orbit. Check the fit again.
5. Draft the tighter voltage band, apply and run. Simulation shows no feasible candidate. Compare the prior revision in History. Export the project from Evidence. Allow extra time on cold machines.

## Reproduce tests

Use a terminal with the installed Python environment on PATH. From the root, with ports free

```powershell
$env:DATABASE_URL="sqlite://"
$env:CORE_SECONDS="30"
$env:PYTHONUTF8="1"
$env:OPENBLAS_NUM_THREADS="1"
python -m pytest tests/engineering -q
python tests/measure_core.py
python tests/recovery_demo.py
Push-Location apps/web
.\node_modules\.bin\tsc.cmd --noEmit
npm.cmd run lint
npm.cmd run build
Pop-Location
python tests/browser_demo.py
python tests/workspace_demo.py
python tests/workspace_demo.py --normal
git --no-optional-locks diff --check
```

The browser scripts print temporary output directories. Review synthetic captures before retaining them. Never copy runtime stores, database files or browser profiles. See [evidence](sprint3/EVIDENCE.md).


## Optional owner-only commits

Review the worktree and current staged names first. Stop if anything unrelated is staged. Run each block from the root only after reviewing those files. Git uses your configured name and email. Keep the private database separate. No Git write was run by the assistant.

```powershell
git --no-optional-locks status -sb
git diff --cached --name-only
git config user.name
git config user.email
git add -- .gitignore apps/web/.gitignore docs/LOCAL_FILES.md
git commit -m "chore: separate private runtime files and document reference copies"

git add -- apps/api/.env.example apps/web/.env.example apps/web/.env.local.example apps/api/app/config.py apps/api/app/services/orchestrator.py apps/api/app/core/gateway.py apps/api/app/core/provenance.py apps/web/next.config.ts apps/web/lib/api.ts apps/web/lib/core.ts tests/engineering/test_gateway.py docs/AI_GATEWAY.md
git commit -m "feat: restrict local Gateway configuration and verify divider drafts"

git add -- apps/api/main.py apps/api/app/core/assembly.py apps/api/app/core/snapshots.py apps/api/app/core/charge.py apps/api/app/core/dispatch.py apps/api/app/routers/core.py apps/api/app/routers/snapshots.py apps/api/migrations/versions/assembly_v1.py tests/recovery_demo.py tests/engineering/connected.py tests/engineering/test_assembly.py docs/ARCHITECTURE.md docs/PHYSICS_LIBRARY.md
git commit -m "feat: bind immutable assemblies to reusable engineering evidence"

git --literal-pathspecs add -- apps/web/app/page.tsx apps/web/app/layout.tsx apps/web/app/studio.css apps/web/app/auth/page.tsx apps/web/app/dashboard/page.tsx 'apps/web/app/workspace/[projectId]/page.tsx' apps/web/components/workspace/AppShell.tsx apps/web/components/workspace/Core.tsx apps/web/components/workspace/DevelopmentView.tsx apps/web/components/workspace/Drawing.tsx apps/web/components/workspace/Evidence.tsx apps/web/components/workspace/ExperimentView.tsx apps/web/components/workspace/Inspector.tsx apps/web/components/workspace/Legacy.tsx apps/web/components/workspace/Schematic.tsx apps/web/components/workspace/Studio.tsx apps/web/lib/assembly.ts tests/browser_demo.py tests/workspace_demo.py docs/UI_SYSTEM.md
git commit -m "feat: redesign project creation, experiment tools and connected workspace"

git add -- README.md docs/START_HERE.md docs/BUILD_LOG.md docs/CAPABILITIES.md docs/DECISIONS.md docs/DEPENDENCIES.md docs/SPRINT_3.md docs/sprint3/EVIDENCE.md docs/sprint3/run.json docs/sprint3/before/auth.png docs/sprint3/before/projects.png docs/sprint3/before/cad90.png docs/sprint3/after/auth.png docs/sprint3/after/landing.png docs/sprint3/after/projects.png docs/sprint3/after/workspace.png docs/sprint3/after/workspace-1280.png docs/sprint3/after/workspace-768.png docs/sprint3/after/workspace-390.png docs/sprint3/after/assistant-390.png docs/sprint3/after/assistant-768.png docs/sprint3/after/fit.png docs/sprint3/after/orbit.png docs/sprint3/after/review.png docs/sprint3/after/simulation.png
git diff --cached --stat
git commit -m "docs: add Sprint 3 runbook and synthetic verification evidence"
git remote get-url origin
git push origin HEAD
```

Only push after confirming the remote is RayneOps/forgemind and that the existing database history is safe to publish.
