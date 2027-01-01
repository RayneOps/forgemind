# From click to an engineering file

## Sprints 5–9

Use a fresh disposable database. Choose Loaded divider after signing in. The walkthrough covers chat, editing, system checks and the private handoff. [Walkthrough and limits](SPRINTS_5_9.md)


## Sprint 4

Follow [the builder walkthrough](SPRINT_4.md). Start in Conversation. Workspace uses the same saved assembly. No live provider is needed for the classroom exercise.


**Sprint 3**
Follow [the current runbook](SPRINT_3.md) before startup. Always check the database target first.


With both services running, open http://localhost:3000/auth and create a synthetic account. Enter Classroom sensor in the dashboard objective and choose **Start Project**. Core opens by default. Leave the offline example in place, choose Extract example and review the values. Only the five full examples and the documented unit spellings parse offline. Edit the form for other values. The accepted form takes precedence over the original text.

## Follow the request

1. `apps/web/app/workspace/[projectId]/page.tsx` mounts `components/workspace/Core.tsx`. The form gets the examples from /models. The initial enclosure has external length 80, width 50, height 30, wall and floor 2, all in mm.
2. `apps/web/lib/core.ts` uses the bearer token from `lib/api.ts`. Generate and test posts a revision and starts its job. `apps/api/main.py` mounts `app/routers/core.py`. The router resolves a non-deleted project belonging to this user, validates the design with `app/core/contracts.py`, and stores the accepted values.
3. `app/core/records.py` links that revision and the idempotency key to an EngineeringJob in `app/models.py`. `migrations/versions/core_v1.py` creates missing tables on startup. `app/core/dispatch.py` claims the queued row and monitors the worker.
4. `child.py` accepts a fixed task. `geometry.py` cuts through the top with a cutter starting at the floor. The worker copies STEP and STL out of temporary storage, reopens STEP and checks the mesh. `storage.py` resolves private UUID keys. The browser requests downloads with authorization. `ExperimentView.tsx` projects triangles from the downloaded STL.
5. Change length to 90. Generate again and click Historical 80 mm. Compare volumes of 22,112 and 24,232 mm³. These fixtures have sharp corners and no holes. The STL format does not carry units. Import as mm.
6. Choose RC selection. R is in kΩ, C in µF, times in ms, tolerances as fractions. `charge.py` converts to SI, integrates nominal and four corners and repeats with tighter settings. At 150 ms the 15 kΩ option has the highest passing minimum margin. Change only lower_V and upper_V to 3.15 and 3.17. Nominal still passes but both extremes miss. `package.py` produces a ZIP. Run `python -m app.core.replay path-to-file.zip` in apps/api. 
7. The two experiments share a project and have independent histories. No PCB fit, wiring, integrated hardware or physical validation. The separate Agents tab generates a plan only.

## Troubleshooting

| Symptom | Action |
|---|---|
| Unresolved fields | Restore an exact example or manually check every input and choose Use reviewed form only. |
| API inaccessible | Check /api/health on localhost port 8000. Use localhost port 3000 for the web app. |
| 404 on download | Sign in as the owner and check the same CORE_STORE was retained. Missing or changed bytes require a new run. |
| Inconclusive | Inspect the log. Check the pinned Python environment and resource budget. Do not report a design failure. |
| Missing board compiler | Install the appropriate cross-toolchain separately. Generic compilation is host-only. |
| Plot or preview missing | Reopen the saved revision. Check downloads and SHA-256 independently. |
| SQLite version issue | Stop the server and back up the disposable database together with its private files. On a synthetic copy only, alembic downgrade base drops Core links and revisions but retains legacy rows. Restore the backup to recover history. |

The original tracked apps/api/forgemind.db is outside this workflow. The owner should preserve a private backup and handle index removal separately. Ignoring a path does not remove past Git history.


## Sprint 2 additions

* Open **RC selection**. Expand Synthetic ideal parts to append a resistor or replace C. Edit the comma-separated list to remove a candidate. The topology stays fixed. Tolerances do not change with the selector.
* **Unloaded divider** uses two series resistors from source to return. Inspect the tap voltage, current and power. No dynamic trace exists for this DC calculation.
* **Damped oscillator** and **Simple pendulum** plot displacement or angle versus seconds. The oscillator compares final position against a matrix exponential. Pendulum period comes from zero crossings and is compared with the elliptic integral. These checks assess numerical agreement. With no design requirement, the design status remains not evaluated.
* **RayneOps Gateway** is optional. Use synthetic RC or enclosure text only. Extract draft fills the form. Check against form compares an independently returned draft with the form. Review the highlighted units, defaults and assumptions, then tick approval. After edits, request a fresh check or deliberately choose Offline form and accept the manual form. Draft generation cannot run a worker.
* Each new run is saved under a revision. Select a history entry to inspect the previous diagram and numbers. ZIP replay uses the archived solver identifier. The two original archives always replay through the scalar implementation.

See [Sprint 2](SPRINT_2.md) for configuration, timing and verification details.
