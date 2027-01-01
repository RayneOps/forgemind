# Capability register · 31 December 2026

## Sprints 5–9

Ideal DC and grounded linear RC networks, bounded board layout, geometric fit, nominal DC thermal estimates and human-entered DC observations. Unknown ratings and unchecked physical mappings block fabrication. No full multiphysics or certified validation. [Walkthrough and limits](SPRINTS_5_9.md)


## Sprint 4

Conversation can build a supported sensor, shell, RC or divider, preview edits and run existing checks. Local language coverage is bounded. Solar conversion produces a requirements brief. No converter, transistor selection or MPPT implementation is verified.


**Sprint 3**
Connected checks support the synthetic board envelope, RC and unloaded divider. See [model limits](PHYSICS_LIBRARY.md).


Use this register in place of the historical alpha status document. Working means observed in the listed scope only.

| Area | Status | Evidence and dependencies |
|---|---|---|
| Control systems | Partial | Reference suite, SciPy transfer response. signal.margin unavailable. No margin claim. |
| Firmware | Partial | Host GCC 10.3 compile-only reference suite. Target triple recorded. Missing board toolchain unavailable. No flashing or execution. |
| Electronics | Partial | Reference calculations. Legacy form sends two resistors, limited to divider/network. Ideal RC tolerance search and unloaded divider. Synthetic parts only. |
| Mechanical | Partial | Core open-top enclosure, direct Open CASCADE 8 via the installed OCP binding. Archived build123d handoff retained. Legacy analytical box/cylinder estimates only. |
| Mobile robotics | Partial · experimental registry entry | No tested runtime in this sprint. |
| Mechatronics | Planned | Requires integrated validation. |
| Aerial robotics | Planned | No sprint runtime. |
| Robotic arms | Partial · experimental registry entry | No verified solver journey. |
| Simulation | Partial | Development-only damped oscillator and nonlinear simple pendulum with trace and independent numerical reference. |
| Manufacturing | Planned | No DFM or fabrication approval. |
| Offline drafting | Partial | Exact canonical examples and unit spellings, editable form. Other wording requires manual review. |
| Gateway | Partial | Optional server-only loopback transport with structured review and expiry. Synthetic HTTP and mocks only. No configured live inference. |
| Orchestration | Partial | Existing planner retained. Fixed CAD stage DAG and independent Core job lifecycles. No general multi-job scheduling or automatic plan execution. |
| Human model review and measurements | Planned | Pending independent reviewer, lab conditions and consent. No physical evidence. |

See [Sprint 2 verification and timings](SPRINT_2.md), [demo evidence](demo/README.md) and [log](BUILD_LOG.md). No integrated PCB fit, wiring, hardware validation, safety or manufacturability determination.
