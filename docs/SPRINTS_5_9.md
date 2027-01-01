# Educational electronics walkthrough

Use the isolated [PowerShell setup](SPRINT_4.md#local-setup) with a fresh database and local storage. The new additive bench_v1 migration follows conversation_v1. Never use an owner database for a demo. No provider or device is required. See [model cards](LINEAR.md).

1. Choose Loaded divider in a fresh chat, inspect nominal assumptions, then approve. Open Simulation to check OUT against 5/3 V. Connections shows shared pin labels. Select RL and rotate. Undo or redo before saving.
2. Add enclosure and board from Inspector. In Board adjust dimensions, lock parts and route remaining nets. Dotted lines are outstanding work. Save, then run system checks in Evidence. Inspect mechanical fit, failures and earlier revisions.
3. Ask “Disconnect load”, cancel, repeat and approve. Expect 2.5 V nominal. Review removal of routes linked to removed pins. Ask “Set ambient to 25 C; set thermal resistance to 100 K/W; set temperature limit to 28 C”. Inspect margins and rerun only affected jobs.
4. In Bench declare synthetic limits of 2.4–2.6 V. Fill the worksheet after declaration, supply instrument, operator, ISO time with offset, conditions, uncertainty and raw V readings. Import a single matching JSON object or edit in place. History is append-only. A physical entry is an owner assertion. Do not mark simulated readings as physical.
5. Download the revision from Evidence. Inspect the version 2 hash manifest, BOM, terminal list, drawing, assembly graph, requirements, job archive, system checks and bench records. Private observations are included. Keep packages private. Circuit archives replay with the existing command from apps/api. There is no project ZIP importer.

## Release boundary

All normal parts are synthetic. Manufacturing is blocked by default. The API can read an optional absolute server-controlled FORGE_MAPPING_REGISTER JSON file outside the repository. Keys must match manifest assembly_hash. Each independently reviewed record must include reviewer, drawing_revision, pattern front-round-1.2-pitch-5, exact pin_centres_mm from board/layout.json and datasheets keyed by reference. The owner is responsible for independently verifying provenance. No such approvals ship. Only current, fully routed, rule-clean boards with compatible KiCad 9 DRC can include front SMD review plots. Unsupported openings, drills and through-hole devices are excluded. Internal RS-274X syntax checks do not replace independent CAM inspection. Never order from these files without engineering review.

## Combined verification

From the root in the existing Python and Node environment run `powershell -NoProfile -File tests/verify.ps1`. Windows PowerShell uses tests/verify.py for process isolation, per-stage logs, deadlines and exit codes. The runner strips inherited credentials, uses temporary storage and the loopback fixture on 3127 and 8314, and rebuilds for port 8000 at the end. Close only your own test servers before running. The runner uses the installed toolchain for regression and checks package installs separately. Logs and matrix.json remain in the printed temporary evidence directory. Unavailable optional binaries return 127. No live inference, external messages or hardware actions.
