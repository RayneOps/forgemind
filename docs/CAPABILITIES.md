# Capability register · 30 December 2026

Use this register in place of the historical alpha status document. Working means observed in the listed scope only.

| Area | Status | Evidence and dependencies |
|---|---|---|
| Control systems | Partial | Reference suite, SciPy transfer response. signal.margin unavailable. No margin claim. |
| Firmware | Partial | Host GCC 10.3 compile-only reference suite. Target triple recorded. Missing board toolchain unavailable. No flashing or execution. |
| Electronics | Partial | Reference calculations. Legacy form sends two resistors, limited to divider/network. Core ideal RC requires SciPy. |
| Mechanical | Partial | Core open-top enclosure, build123d 0.13 with OCCT. Legacy analytical box/cylinder estimates only. |
| Mobile robotics | Partial · experimental registry entry | No tested runtime in this sprint. |
| Mechatronics | Planned | Requires integrated validation. |
| Aerial robotics | Planned | No sprint runtime. |
| Robotic arms | Partial · experimental registry entry | No verified solver journey. |
| Simulation | Planned as general domain | Only the narrow RC and existing control tests apply. |
| Manufacturing | Planned | No DFM or fabrication approval. |
| Offline drafting | Partial | Exact canonical examples and unit spellings, editable form. Other wording requires manual review. |
| Live AI | Blocked for evidence | No authorized live execution. Provider boundary tested separately from any network. |
| Orchestration | Partial | Existing planner retained. Fixed CAD stage DAG and independent Core job lifecycles. No general multi-job scheduling or automatic plan execution. |
| Human model review and measurements | Planned | Pending independent reviewer, lab conditions and consent. No physical evidence. |

See [demo evidence](demo/README.md) and [log](BUILD_LOG.md). No integrated PCB fit, wiring, hardware validation, safety or manufacturability determination.
