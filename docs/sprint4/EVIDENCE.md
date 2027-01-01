# Sprint 4 verification

Baseline 3683573. Temporary databases and synthetic accounts only. No live model requests.

## Reproduction

Use the [PowerShell guide and walkthrough](../SPRINT_4.md). Production Next.js served Chromium on 3127 with the temporary API on 8314. Ports 8000 and 3000 were occupied. Each fixture owns its database and private output directory. Images contain synthetic engineering inputs. Screenshots are from the final isolated production run.

## Results

* Sprint 3 recorded 65 passing engineering tests. The Sprint 4 suite passed 69 in 325.90 s. The four new tests cover unit binding, layout impact, connected transport and history, and field-specific clarification. The standalone recovery run blocked stale CAD and ran independent RC once. Full RC wall time measured 7.34 s cold and 6.19 s warm with a 30 s worker limit. Measurements include local machine contention.
* builder_demo.py passed. The complete sensor request reached downloadable results in 15.80 s on the final run and 25.14 s on a previous run. Shell volume was 22,112 mm³ with 15 kΩ selected. The 74 mm board failed at 1 mm per end. Increasing enclosure length to 90 mm restored 6 mm. The 3.15–3.17 V band failed because even the closest candidate spans 3.0526–3.2734 V. The manual revision, cancellation, restart and partial approval preserved the 90 mm enclosure and changed only the board to 72 mm. ZIP contents and manifest hashes passed. A separate solar thread asked for ratings without generating a converter. Script input stayed inert.
* returning_demo.py passed. A clean assembly_v1 database without builder_turns upgraded successfully. A returning account edited the board, cancelled an enclosure proposal, reopened after API restart, then approved a new proposal and downloaded revision 3. The package retained both dimensions.
* The controlled loopback provider exercises Gateway permissions and structured proposals with synthetic data. Missing credentials, unavailable alias and invalid proposals do not authorize local substitutions. Live rayneops-gem eligibility and inference remain unverified.

* workspace_demo.py passed at 3127 including symbol drag, wiring invalidation and repair, revised CAD orbit, simulation, ZIP integrity, reload and responsive layouts at 1280, 768 and 390 pixels.
* browser_demo.py passed on an isolated rerun. An earlier 90 mm job exceeded its 30 s budget and correctly returned inconclusive. The unchanged limit allowed both sizes on retry. The original STEP was byte-identical after restart. RC, divider, oscillator and pendulum archives replayed. Missing Gateway credentials returned the expected 503.
* TypeScript, ESLint and the isolated production build passed. The optional normal-port smoke run could not bind 3000. No existing service was stopped.

## Visual record

[Empty conversation](empty.png) · [Dark preference](dark.png) · [Build](build.png) · [Fit failure](failed-fit.png) · [Impact](impact.png) · [Approved change](accepted.png) · [Failed requirement](failed-requirement.png) · [Editable workspace](workspace.png) · [Solar clarification](clarification.png) · [Tablet](tablet.png) · [Phone](mobile.png) · [Phone results](mobile-result.png)

## Limits

Local language support is scoped to registered operations and explicit units. Unsupported requests can remain briefs. Individual review is available for separable edits. An expired or stale proposal requires resubmission. Stopping a client request cannot guarantee that a remote provider stopped processing. Passlib logged a nonfatal bcrypt version warning during synthetic authentication.
