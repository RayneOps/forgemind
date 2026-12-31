# ForgeMind | Sensor lab evidence

30 December 2026 · Local synthetic project · Offline examples · Human model review pending

A student needs to hand off a housing and decide whether a resistor will work when component values vary. ForgeMind stores the requirement, checks the generated files and shows why each resistor passes or fails. The two tests are independent. No automatic PCB fit, wiring or integrated hardware validation is provided.

| Claim | Recorded result | Evidence |
|---|---|---|
| Editable enclosure | 80 × 50 × 30 mm, 2 mm walls and floor. Single solid, cavity 76 × 46 × 28 mm, 22,112 mm³. | [80 mm](cad80.png) / [STEP](original.step) / [STL](original.stl) |
| Changed length only | At 90 mm the cavity becomes 86 × 46 × 28 mm and the volume 24,232 mm³. | [Comparison](cad90.png) / [STEP](revised.step) / [STL](revised.stl) |
| Saved bytes survive restart | First STEP matched after API restart. Separate process reopened downloaded STEP and checked 28-triangle closed STL. | [Reopened](restart.png) · [Hashes](run.json) |
| Ideal RC selection | 15 kΩ alone satisfies 3.00–3.30 V. Twenty cases include four nominal and sixteen tolerance corners. | [Wide](wide.png) · [Synthetic ZIP](example.zip) |
| Narrow requirement fails | At 3.15–3.17 V the 15 kΩ nominal point passes but both extremes miss. No feasible candidate. | [Narrow](narrow.png) / [ZIP](narrow.zip) · [Earlier evidence](history.png) |

## Voltage comparison

Ideal 5 V step from zero, 10 µF, ±1% R and ±5% C, sampled at 150 ms over a 600 ms simulation. Rounded volts from the wide-band run. Verdict uses unrounded values.

| kΩ | Minimum | Nominal | Maximum | Wide | Narrow |
|---|---|---|---|---|---|
| 10 | 3.784676 | 3.884349 | 3.985352 | High | High |
| 12 | 3.461591 | 3.567476 | 3.676397 | High | High |
| 15 | 3.052617 | 3.160603 | 3.273366 | Pass | Both sides |
| 18 | 2.721209 | 2.827009 | 2.938602 | Low | Low |

RayneOps implemented the form, frozen revision history, authorized storage, geometry probes, finite candidate search, numerical comparisons and replay. build123d and Open CASCADE supply geometry and interchange. SciPy integrates the state. The exponential reference checks numerical agreement within this ideal model. It cannot establish physical validity.

The old worker lost exports. A missing package also caused a visible failed run during recovery. The local demo uses a longer timeout. Live AI, clean dependency installation, human review, physical parts, pilot outcomes and market impact remain unverified. [Reproduce](README.md) · [Execution log](../BUILD_LOG.md) · [Pilot](PILOT.md)
