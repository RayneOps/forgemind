# Recovery log

## Sprint 4

Added conversation-first creation, inline results, explicit review, theme preference and a controlled multi-turn transport test. See [Sprint 4 evidence](sprint4/EVIDENCE.md).


**Sprint 3**
Added assembly history and the redesigned Studio. See [verification](sprint3/EVIDENCE.md).

2026-12-30 · main 68748e6 · tracked owner DB dirty, excluded. No tracked AGENTS.md. Python 3.14.3, Node 24.14.1, GCC 10.3 x86_64-w64-mingw32. From root `$env:DATABASE_URL='sqlite://'; python -m pytest tests/engineering -q --tb=line` passed 21. From apps/web started npm.cmd run lint, .\node_modules\.bin\tsc.cmd --noEmit and npm.cmd run build. Inspect CAD export before recovery.

## 15:27-15:35 WAT - recovery and file proof

From apps/api, with DATABASE_URL=sqlite://, ran the following before changing the legacy worker.

```powershell
python -c "from app.workers.cad_worker import generate_part; print(generate_part(dict(geometry_type='enclosure',parameters=dict(width=80,height=30,depth=50,wall_thickness=2),export_formats=['step','stl'])))"
```

Both flags said generated, no retrievable bytes. The centred negative box retained a top. Baseline web typecheck and build succeeded, lint reported react-hooks/set-state-in-effect in auth-context. After replacing the export path, local build and import measured 22112.000000000007 mm^3 and a closed 28-triangle mesh. Added Core contracts, geometry, solver, private storage, migrations and routes. PowerShell BOM caused Alembic MissingSectionHeaderError. Removed BOM. Alembic runs at startup. Board toolchain fallback removed. General coordinator reports planned.

## 15:35-15:51 WAT - integration

Web commands from baseline reran successfully including npm.cmd run build. Cleaned trailing spaces with git diff --check. Pytest shared temporary folder denied access. A unique --basetemp isolated the rerun. One sandbox test process stalled and was interrupted. Outside sandbox 30 passed, 1 failed when the worker could not import Pydantic from Windows user site. Restored package search path without passing provider keys. Passlib logs a trapped bcrypt version warning. Browser synthetic registration succeeded but New Project hidden on empty dashboard. Corrected tests/browser_demo.py to use Start Project. First rerun API 80 mm passed with authenticated bytes. Continue through revision, RC, restart and screenshot gates. Reproduction commands in demo/README.md.

## 15:57 WAT - independent verification

The production Next build completed all six static pages. The second browser attempt hit EADDRINUSE on 3000. The harness now uses 3127 and API port 8000. Browser screenshots captured a real 28-triangle mesh and both CAD volumes. The restarted server returned the original bytes.

From root with installed interpreter, ran $env:PYTHONUTF8=1; $env:CORE_SECONDS=150; $env:DATABASE_URL='sqlite://'; python -m pytest tests/engineering -s -q --tb=short --basetemp="$env:TEMP/forge-test-$([guid]::NewGuid())". 32 passed in 445.04 s. This includes fresh and populated migrations, authenticated multi-revision API, cross-user denial, replays, missing file, idempotent retry, changed-key payload conflict and reconnect. Another four tests added during that run passed separately via python -m pytest tests/engineering/test_core.py -q -k 'stage_cycle or provider_double or corner_predictions or boundary_is' --tb=short (4 passed, 11 deselected, 48.66 s). No clean dependency reinstall. Test machine under memory pressure, 150 s allowance is a demo override. The research card remains unapproved.

## 16:03 WAT · browser and handoff

From root with CORE_SECONDS=150 and PYTHONUTF8=1, python -u tests/browser_demo.py passed with Chromium on 3127 and Uvicorn on 8000. Fresh synthetic SQLite, new account and project. Both CAD revisions, a real server restart, byte-identical 29,702-byte original STEP, separate process reopen, RC selection, failure and historical revision retrieval. See docs/demo/run.json. The wide simulation job recorded 44.98 seconds including overhead. Do not promise live completion within the default budget.

Both original downloads were copied by verified hash. Revised bytes and narrow ZIP were copied from the same isolated synthetic private store. No database is included. Both ZIPs passed payload checksum checks and a scan for account, token and local path markers. From apps/api ran python -m app.core.replay ../../docs/demo/example.zip (pass 15.0 20) and python -m app.core.replay ../../docs/demo/narrow.zip (fail None 20). Independently checked revised files with the command below.

~~~powershell
python -c "from app.core.contracts import PRESETS;from app.core.geometry import reopen,Path;print(reopen(PRESETS[0].model_copy(update={'length':90}),Path('../../docs/demo/revised.step'),Path('../../docs/demo/revised.stl')))"
~~~

Observed 24,232 mm³, 86 × 46 × 28 mm clearance and closed 28-triangle STL. The captured narrow screenshot shows the failed verdict before its plot arrived. Added a table wait and extra automated downloads to the harness after this run. Syntax checked with python -m compileall -q tests apps/api/app/core. Those harness refinements have not had another full browser run. The original production build preceded the last legacy CAD wording and whitespace edits. git diff --check passed excluding the owner database.

Remaining work includes full free-form provider integration, formal unit library and provenance, independent card review, normalized evidence constraints, hard OS isolation, distributed recovery and cancellation testing, a clean dependency install and pilot. No outreach, deployment or submission.


## 31 December 2026 · Sprint 2

[Owner log and verification commands](SPRINT_2.md) cover the unchanged baseline, RC performance, gateway contract, development models, failed cold CAD jobs and the direct OCCT recovery. Browser evidence now uses a disposable output directory. The archived demo is retained.


### Sprint 4 verification record

69 engineering tests passed along with standalone recovery and four isolated browser journeys. See [the evidence](sprint4/EVIDENCE.md) for timings, the CAD timeout and retry, and provider boundaries.
