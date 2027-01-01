# Connected workspace

## Sprints 5–9

The existing project_snapshots payload carries optional linear mode, placement, copper and thermal inputs. Older payloads default to the original solver. bench_v1 adds append-only observations. Owner-scoped reports derive dependent checks from immutable revision bindings and latest eligible jobs. Review ZIP version 2 projects the same graph. [Walkthrough and limits](SPRINTS_5_9.md)


## Sprint 4

conversation_v1 adds builder_turns, grouped by the existing project. Each row contains owner, unique owner/send key, prompt, mode, parent, review state, validated operation plan and accepted revision link. Only pending edits contain a prospective assembly. Accepted changes use project_snapshots. Explicit sends create a project and turn together. Save flushes into the same database transaction as the existing job batch. Reloading only reads saved data. The results endpoint follows owned revision bindings, and reports the latest attempt for each binding.

The dashboard sends /api/builder/turns with the saved parent, selected artifact and session draft digest. Review /preview recomputes the selected subset. Applying checks the current parent, expiry, digest and state, then queues affected checks. The original assembly, historical revision IDs and session draft remain recoverable. Another browser tab has separate unsaved drafts. A conflicting saved revision requires renewed review. Cancellation aborts the browser request and the server checks disconnects before writing. Started workers use the existing cancellation endpoint.


Studio.tsx owns in-memory drafts and undo history. Inspector and Schematic edit the same typed Assembly. Explicit approval sends a PATCH to /api/projects/{project_id}/snapshots. The offline assistant first calls /proposals and presents a diff. Gateway extraction in standalone Experiments goes through /core/proposals and the server-only client described in [Gateway](AI_GATEWAY.md). No provider handles engineering calculations.

assembly_v1 adds project_snapshots with UUID, project, parent, unique sequence and edit key per project, payload, field origins and bindings. A database transaction creates immutable snapshots and necessary design_revisions. A stale parent conflicts. Repeated identical edit keys return the saved record. Old projects start with an empty assembly and keep Core history in Experiments. Never downgrade a live workspace. Downgrade drops snapshot history and leaves previous tables. tests/engineering/connected.py exercises that operation on synthetic data only.

The server resolves pins to nets and derives supported physics by role. A versioned digest includes model inputs, solver configuration and numerical package versions. Positions, symbolic net names and board dimensions stay outside circuit physics. An exact previous binding may be reused. A voltage-only revision records its source job and checks the original ordered corners at the same measurement time before ranking again. Fit depends on verified CAD. Its deterministic output is derived on read using the approved board.

Run checks creates existing EngineeringJob and core_runs records. A unique active owner serialises native work. Independent waiting jobs are promoted after completion and on startup. A conditional claim prevents a double start. Existing time, memory and heartbeat limits apply. Stale heartbeats are checked at startup. A fresh running claim at startup is checked again after the stale interval. Only an unchanged heartbeat can expire that claim. The history view resolves the latest attempt for a bound experiment. Earlier attempts retain their own Core IDs.

## Project package 1.0

Export is an authenticated ZIP, served private and uncached. project.json contains the accepted assembly, dependencies, numerical summaries and revision and job links. parts.json and wiring.json are projections of that assembly. catalogue.json and sources.json identify the synthetic definitions and references. Where available, enclosure/ holds STEP and STL and circuit/ holds experiment.zip. manifest.json describes limits and SHA-256 for each other entry. The API checks stored file digests and reopens the outer archive. An incomplete project may contain no results. Extract a trusted circuit archive and run `python -m app.core.replay path/to/experiment.zip` from apps/api. Historical scalar and batch formats keep their existing dispatch. This version has no project importer.
