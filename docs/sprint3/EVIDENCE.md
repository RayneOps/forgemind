# Sprint 3 verification

Baseline 8b101c5, Windows, 30 s Core job limit, isolated SQLite and private output directories. See [run.json](run.json) for timings and viewport sizes and [runbook](../SPRINT_3.md) for commands. No owner project data was used.

## Before

61 engineering tests passed in 286.89 seconds. TypeScript, ESLint, Next.js production build and the existing browser journey passed. The unchanged screens were captured before the UI rewrite. The baseline browser exercised the original workflows during backend development, so it is not a byte-for-byte isolated rebuild of the original commit.

[Authentication](before/auth.png) · [Project dashboard](before/projects.png) · [90 mm enclosure](before/cad90.png)

## Connected workspace

The browser fixture registers a synthetic account, creates the sample, saves and runs checks. A 74 mm board fails. After an explicit length proposal, applying 90 mm and rerunning restores fit. The test verifies STL display, charge comparison and the downloaded project archive. Pointer movement persists across reload. Keyboard selection, disconnect and repair recover the circuit result. Sign-out ends the session. Page exceptions fail the test. The normal 3000 fixture separately tested sign-up, saving and reopening on desktop and mobile without CORE_BROWSER_TEST.

[Landing](after/landing.png) · [Authentication](after/auth.png) · [Projects](after/projects.png) · [1440 × 900](after/workspace.png) · [1280 × 720](after/workspace-1280.png) · [768 × 1024](after/workspace-768.png) · [390 × 844](after/workspace-390.png) · [Mobile assistant](after/assistant-390.png) · [Tablet assistant](after/assistant-768.png)

[Proposed change](after/review.png) · [Saved STL](after/orbit.png) · [Envelope](after/fit.png) · [Measured response](after/simulation.png)

## Numerical and transport evidence

The two native RC timing jobs selected 15 kΩ. Cold wall time was 13.834 s and warm wall time was 13.273 s. Startup accounted for 9.018 and 8.096 s respectively. Integration took 1.028 and 1.463 s. Worker startup dominated. The 30 s limit was unchanged. No performance gain is inferred from two runs.

The 4100 synthetic HTTP test passed first. A later full run had 63 passes and one bind failure. A listener was confirmed on that port and left alone. The dynamic test then passed with the other six Gateway tests. No live account, model eligibility or inference was checked. No request was sent to an existing listener.

The new tests cover fit, graph rejection, cross-owner access, idempotent edits and runs, layout reuse, board-only edits, original trace re-evaluation, wire repair, dependency changes, archive integrity, native cancellation, restricted child environment, migration rollback on a synthetic database and labelled divider spans.

Gitleaks reported no findings over 20 commits, API app, web app, workspace components, web library and engineering tests. The tracked database remains a private review item. No index writes. See [local files](../LOCAL_FILES.md).

## Limits

The API uses the existing development authentication stack. Passlib emits a trapped bcrypt version warning on first use in this installation. Registration and session restore worked. Do not use development defaults for public service. Model evidence is independent and cannot establish integrated physical performance. The connected assistant uses explicit offline instructions. Gateway extraction remains a separate experiment action. Editing and layout use the shared model, with pin assignments in Inspector. Wire routing is orthogonal and can overlap for arbitrary layouts. The workspace retains the existing secondary analytical forms. Device emulation covers Chromium only.

## Release checks

65 passed in 508.52 s using the dynamic mock port. The count increased by three assembly tests and one divider provenance test. The final TypeScript check, lint, Next production build and git diff --check passed.

The final connected production journeys passed on both 3000 and 3127. The standalone browser journey also passed on 3127. Reopened geometry measured 22,112 and 24,232 mm³ for 80 and 90 mm lengths. The original download was byte-identical after restart. RC at 150 ms produced 20 cases each. The wide band selected 15 kΩ and the narrow band had no feasible candidate. Divider, damped oscillator and pendulum archives replayed. Missing Gateway configuration returned the expected 503. Screenshot hashes are in run.json.

After the main suite a restart review found that an orphaned fresh heartbeat could retain an owner lock until another restart. Added a delayed expiry check. The separate tests/recovery_demo.py passed against this final change. It checks stale and cross-project approvals, mismatched values, layout-only comparison, ambiguous and missing-unit requests, and calls the captured expiry callback twice. A changed heartbeat protected the active claim. The abandoned CAD claim failed, fit remained blocked and exactly one independent RC attempt finished. The timer delay was inspected rather than waiting for the interval. A host interruption caused one temporary SQLite open failure. A rerun in a new private root passed. This extra check is outside the 65-test count.

## Clean environments

Offline-only resolution lacked FastAPI wheels and npm reported ENOTCACHED. Fresh temporary installs with registry access succeeded on 1 January 2027. The Python environment passed pip check, API import and the private recovery demo including native RC work. A clean frontend npm ci with install scripts disabled installed 419 packages and loaded Next 16.4.3, TypeScript 5.9.3 and React 19.3.0. Builds and complete browser tests used the original checkout dependencies. Review [dependency warnings](../DEPENDENCIES.md) before redistribution.
