# Engineering proposals

Composer → dedicated application key → Gateway JSON → typed operations → independent role and graph checks → editable impact → approved snapshot → workers → private evidence.

|Mode|Capability|
|---|---|
|Offline|Existing deterministic parser, no key|
|Older alias|Existing compatibility protocol|
|rayneops-engineer|engineer.1 object, explicit Gateway choice, one optional schema correction|
|Unverified|Real provider identity until admin audit, free eligibility, fabrication, unsupported power conversion|

Start the Gateway per its docs/ENGINEER.md. Use fresh PowerShell consoles and run from the ForgeMind root. Never reuse a personal database for this demo.

~~~powershell
Get-ChildItem Env: | Where-Object Name -Match '^(RAYNEOPS_|DATABASE_URL|CORE_STORE|ENGINEER_)' | Select-Object Name
$dir=New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
$env:DATABASE_URL='sqlite:///'+($dir.FullName.Replace('\','/'))+'/demo.sqlite'
$env:CORE_STORE=Join-Path $dir.FullName 'private'
$env:SECRET_KEY=[guid]::NewGuid().ToString('N')
$env:RAYNEOPS_AI_BASE_URL='http://127.0.0.1:4100/v1'
$env:RAYNEOPS_AI_CHAT_MODEL='rayneops-engineer'
$env:RAYNEOPS_AI_API_KEY=(Get-Credential -UserName ForgeMind -Message 'Dedicated Gateway application key in password field').GetNetworkCredential().Password
$env:CORE_SECONDS='30'
python -m uvicorn main:app --app-dir apps/api --host 127.0.0.1 --port 8000
# Second console
Set-Location apps/web
npm.cmd run dev -- --hostname 127.0.0.1
~~~

Stop each with Ctrl+C. Close the new consoles to clear process overrides. Revert the alias to the previous value and restart for compatibility. No schema migration is needed. Only the API owns RAYNEOPS_AI_API_KEY. Never configure NVIDIA in this repository.

## Two-minute owner demo

Register a synthetic account. Choose Gateway only after owner free verification. Ask for a loaded divider with 5 V and an upper 1 kohm. Answer lower 3.3 kohm and load 4700 ohms. Review the bill, wiring and assumptions. Revise in Inspector and recompute, or apply all. Inspect Evidence and download historical files. In a new project try the GRAPH request in tests/engineering/test_engineer.py. The two series resistors total 3 kΩ, the parallel legs total 2 kΩ and nominal OUT should be 2 V. Synthetic placement leaves airwires until routed. Mounting, cables and thermal performance are unverified.

engineer.1 requires kind and a short rationale. See core/inference.py for examples and core/engineer.py for the discriminated contract. Ordered operations have unique IDs and optional after dependencies. Arrays must be actual arrays. Units are V, kΩ, µF and mm. New primitive DC networks currently require explicit series-to-OUT and named return branches. Unsupported language may require restatement. Only scalar selections can be split. Manual changes require fresh preview. Supported checks follow snapshot dependencies.

|Failure|Recovery|
|---|---|
|Gateway denied or timeout|Check owner grants and quota. Gateway 45 s, API 55 s, browser 65 s, native jobs 30 s|
|Schema mismatch|Inspect field path. ENGINEER_REPAIR=0 disables the single shape correction|
|Scope or graph rejected|Supply role-specific quantities, unlock or repair wiring|
|Engineering check failed|Inspect real results and revise the saved design|

Run .\tests\verify.ps1 for isolated regressions and the Gateway runner for the paired HTTP test. Optional owner-only live benchmark in the configured API console after stopping the demo server and confirming the exact binding with no fallback, no retries and free eligibility:

~~~powershell
.\tests\ultra-live.ps1 -FreeVerified -Ceiling 15
# From Gateway root with emitted IDs
.\scripts\engineer.ps1 -AuditIds ID1,ID2
~~~

One Gateway probe, twelve benchmark requests, one separate graph, no repairs or transport retries. One spare request is unused. Compare each request with the corresponding event including latency and tokens. Unknown IDs or missing events make the run incomplete. Target remains 12/12 accepted within ten seconds. Direct provider baseline was 7/12 accepted, 5/12 within ten seconds and 2.92 s median among accepted requests.


## Verification and change map

Run .\tests\engineer-ui.ps1 for the controlled graph demonstration. The production test build uses API port 8314, the temporary Next server uses 3127, and the runner restores the default build. Run .\tests\verify.ps1 -Only engineering,frontend,types,lint,build,network,returning,builder,workspace,browser,upgrade,engineer,normal for combined regressions. Synthetic providers are local. No owner access is needed.

The API changes are in apps/api/app/core/{engineer,intent,inference,builder_status,conversation}.py and routers/builder.py. The UI changes are in apps/web/components/builder/{Conversation,Review,Settings,EngineeringDraft}.tsx and apps/web/lib/builder.ts. Verification uses tests/engineering/{test_engineer,engineer_bridge}.py, tests/engineer_demo.py, tests/verify.py and the two PowerShell entry points. README and docs/engineer.env.example point to this profile.
