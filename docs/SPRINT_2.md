# Sprint 2 owner log · 31 December 2026 WAT

21:55–22:04. Read the recovery documentation and preview/CODEX.md. HEAD 8d3b843. No AGENTS.md found. Existing dirty owner DB excluded. Keep tools/forgemind_sprint2 and untracked root copies CODEX.md, RC_Demo.html, benchmark.py, examples, forge_sprint, generate.py, ideal_parts.csv, rc_batch.py, report.py, results.txt, test_sprint.py and tests.log out of product changes. Nothing in production depends on them.

Baseline commands from root in installed Python. Set PYTHONUTF8=1, OPENBLAS_NUM_THREADS=1, CORE_SECONDS=30 and DATABASE_URL=sqlite://. Every integration uses a fresh disposable file and private directory.
- python tools/forgemind_sprint2/rc_benchmark/benchmark.py passed seven pairs and replayed both archives. Wide 10.3416/1.3822 s scalar/batch, narrow 8.7568/0.2907 s.
- Push-Location tools/forgemind_sprint2/preview then python -m unittest -v checks then Pop-Location. 15 passed in 22.934 s. Synthetic HTTP only.
- python -m pytest tests/engineering -q --tb=short --basetemp="$env:TEMP/forge-test-$([guid]::NewGuid())" returned 35 passed, one failure. First enclosure hit 30 s.
- python -u tests/browser_demo.py with output redirected in memory to a fresh temporary folder passed both enclosures, restart, RC wide/narrow and replay. Existing demo bytes untouched. No live gateway configuration.

## 22:04–22:07 • RC and gateway

From root, python -m pytest tests/engineering/test_rc_versions.py -q -s --tb=short with unique --basetemp as above returned 9 passed. Wide scalar 13.0325 s vs vector 0.5923 s. Narrow 10.3203 vs 1.1053 s. Both original unversioned archives replayed with scalar, and a new off-grid batch archive replayed despite an opposite environment setting. RK45 still integrates twice, now over a vector with a shared shortest time constant, without adding a plot point.

python -u tests/measure_core.py first failed on an unsupported Headers.update keyword. Fixed the test. Repeated locally with fresh database and two distinct jobs. Cold means first job in the API process. Warm means second job, still with a new Python worker. Both selected 15 kΩ. Times in seconds, integration includes enumeration and checks. Export includes ZIP writing, storage covers file reads, hashes and artifact flush. Wall includes HTTP run creation through status read.

| Job | Worker imports | Integration | Export | Storage | API wall |
|---|---:|---:|---:|---:|---:|
| Cold | 3.8032 | 0.8476 | 0.0411 | 0.0117 | 5.9605 |
| Warm | 3.6452 | 0.6922 | 0.0315 | 0.0075 | 5.8433 |

Enabled rc_batch.v1 for worker dispatch after measured benefit and parity. CORE_RC_SOLVER=rc_scalar.v1 restores the original worker. Direct solve(d) and unversioned replay stay scalar.

python -m pytest tests/engineering/test_gateway.py tests/engineering/test_core.py -k "gateway or provider" -q --tb=short reported four passes and a sandbox loopback connection failure. Outside sandbox all five passed with a synthetic HTTP server and mocked responses. No real gateway, private input or inference.


## 22:07–22:12 • development lab and CAD recovery

From apps/web ran .\node_modules\.bin\tsc.cmd --noEmit, npm.cmd run lint, npm.cmd run build. All passed. Extended the browser journey to include the three development models, archive replay and deliberate fallback without a configured key. First expanded suite returned 56 passes and a timeout on the second CAD job. Chromium reproduced it. Cancellation, transient retry, active quota, owner isolation, stale review and approval binding passed before this failure.

The installed OCP binding did not expose Bnd_Box.Get() as a usable Python object. Using CornerMin and CornerMax instead gave 3.126 s and 0.145 s for the two build, export and reopen operations in one disposable process. These are diagnostic geometry timings only. Switched the fresh workers to this same engine directly and added legacy file regression tests.

## Reproduce from PowerShell

Use the installed Python environment with apps/api/requirements-test.txt and Chromium, and npm ci in apps/web if dependencies are absent. From the repository root use these local test commands. They require no provider credentials. Close any test instances occupying ports 8000 and 3127 first.

~~~powershell
$env:PYTHONUTF8 = "1"
$env:OPENBLAS_NUM_THREADS = "1"
$env:CORE_SECONDS = "30"
$env:DATABASE_URL = "sqlite://"
python tools/forgemind_sprint2/rc_benchmark/benchmark.py
Push-Location tools/forgemind_sprint2/preview
python -m unittest -v checks
Pop-Location
python -m pytest tests/engineering -q --tb=short --basetemp="$env:TEMP/forge-test-$([guid]::NewGuid())"
python -u tests/measure_core.py
Push-Location apps/web
.\node_modules\.bin\tsc.cmd --noEmit
npm.cmd run lint
npm.cmd run build
Pop-Location
python -u tests/browser_demo.py
Push-Location apps/api
python -m app.core.replay ../../docs/demo/example.zip
python -m app.core.replay ../../docs/demo/narrow.zip
Pop-Location
~~~

For interactive work use the [temporary file database setup](demo/README.md), not the in-memory test URL. The browser script prints a new temporary evidence path each time. It removes inherited gateway configuration from its server process, so a missing-key message is expected. The script resets no databases and publishes nothing.

### Optional local gateway

Use only an authorized synthetic local test gateway with upstream billing disabled. Supply RAYNEOPS_AI_API_KEY to the API through a server-side secret manager using a dedicated ForgeMind key. Never paste a key into the UI or a command saved in history. Example non-secret settings for an existing gateway on port 4100, set in the API terminal before starting Uvicorn.

~~~powershell
$env:RAYNEOPS_AI_BASE_URL = "http://127.0.0.1:4100/v1"
$env:RAYNEOPS_AI_CHAT_MODEL = "rayneops-fast"
~~~

The client appends /chat/completions. Only loopback addresses with /v1 are accepted. It follows no redirects and does not use environment proxies. The server logs the generated request ID. It limits the body to 64 KiB and draft to 12,000 bytes. HTTP 429 enters a 30-second process cooldown. A malformed draft permits one formatting correction. Ambiguous, extra or ungrounded values require manual review. Numeric source spans must quote complete quantities with their units and roles. Examples include 5000 mV step, 10000 nF, at 0.15 s and simulate 0.6 s. Use complete lists for R, dimensions and ranges. Only the enclosure and RC are gateway targets. A receipt expires after 15 minutes, on restart, or when the model head changes.

### Code map

| Work | Files under apps/api/app/core unless stated |
|---|---|
| RC parity and replay | charge.py, rc_batch.py, package.py, replay.py |
| Gateway and review | gateway.py, proposal.py, provenance.py, review.py, ../routers/core.py |
| Execution and deadlines | contracts.py, dispatch.py, child.py, geometry.py |
| Fixed educational models | development.py, development.json, ../workers/electronics_worker.py |
| Workspace | apps/web/lib/core.ts and components/workspace/Core.tsx, DevelopmentView.tsx, core.css |
| Regression | tests/engineering/test_rc_versions.py, test_gateway.py, test_development.py, test_core.py and journey.py, tests/measure_core.py, tests/browser_demo.py |

The source cards link to OpenStax University Physics II §10.2 for series resistance, I §15.5 for viscous damping and I §15.4 for the pendulum. These are educational development models without human approval or physical comparison. Ideal part choices have no vendor or procurement meaning. No arbitrary circuit wiring, PCB integration or electrical safety checks are implied.


## Browser evidence · 22:13 WAT

Production Next.js and a fresh API instance ran on 127.0.0.1 ports 3127 and 8000. The final journey passed with the 30-second worker budget. Each browser run contains a synthetic project. The archived [manifest](sprint2/run.json) records seven CAD and RC downloads, with identical original and post-restart STEP digests. The original recovery archives remain in docs/demo and all seven of their recorded SHA-256 checks matched.

| Experiment | Actual evidence |
|---|---|
| Enclosure | [80 mm](sprint2/cad80.png), [90 mm](sprint2/cad90.png), [restart](sprint2/restart.png). 22,112 and 24,232 mm³, closed 28-triangle meshes. |
| Ideal RC | [15 kΩ selected](sprint2/wide.png), [narrow failure](sprint2/narrow.png), [restored result](sprint2/history.png). Both new ZIPs replayed. |
| Development models | [Unloaded divider](sprint2/divider.png), [damped oscillator](sprint2/oscillator.png), [pendulum](sprint2/pendulum.png). Each exported and replayed independently. |
| Gateway unavailable | With credentials removed the API returned 503. Chromium checked the error, selected Offline form and confirmed Generate and test became available after manual review. |

No upstream inference, paid call, human model approval, hardware measurements or deployment. A trapped Passlib/bcrypt version warning remains on registration. Authentication, owner isolation and synthetic registration were exercised. The gateway cooldown and signed approvals are process-local. Network restrictions in the solver are Python socket guards and filtered environment variables, not OS-level confinement. The two API measurements are development samples, not throughput or reliability guarantees.

## 22:15 WAT · final acceptance

- Engineering suite as above, 61 passed in 163.60 s. Fresh and populated migrations, project and owner isolation, signed receipt rejection on edits, other project or changed head, one active job, queued cancellation, transient retry, retry deduplication, missing file, original CAD compatibility, old and new replay, RC parity and all development checks passed.
- Supplied benchmark rerun passed all seven comparisons. Original wide and narrow ZIPs replayed successfully. Supplied preview rerun passed 15 checks in 7.340 s, including its synthetic loopback server.
- Web typecheck, lint, six-page production build and expanded Chromium journey passed. Verified all sprint evidence links, the 30 s manifest setting, matching restarted STEP, ten domain entries and git diff --check. HEAD remained 8d3b843, no staged changes.
- The final registry label update was checked by importing the registry and asserting the count and experimental status. No real provider or live hardware was tested. Cancellation coverage exercised queued cancellation, not forced interruption of an in-flight native process.
