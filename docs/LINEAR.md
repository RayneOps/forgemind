# Educational models · ideal.2

The server catalogue identifies terminals, valid numeric ranges and ideal polarity. No manufacturer part, rating, measured dimension or tolerance is implied. A load is a resistor across OUT and RETURN. A connector is a pair of independent contacts. The ordered chain reports the drop across its last resistor. Use V and Ω or kΩ. Nominal DC has no specified uncertainty. For example send “Loaded divider 5 V 1000 Ω upper 1 kΩ lower 1 kΩ load”, then “Set RL to 2 kΩ”. Edit and resubmit for a revised proposal.

Consulted [OpenStax University Physics Volume 2 §10.3](https://openstax.org/books/university-physics-volume-2/pages/10-3-kirchhoffs-rules) for junction current balance and loop voltage balance. Independent series-parallel check uses Vout = Vs × (R2 || RL) / (R1 + R2 || RL). Human review pending. Existing RC cards remain in apps/api/app/core. No datasheets consulted or physical parts approved.


## linear.v1 · expm.1

One ideal step source, one return, linear resistances in kΩ converted to Ω, grounded shunt capacitors in µF converted to F. Open connector contacts contribute no conductance. Join terminals by net name, independent of screen position or wire crossings. Currents run from terminal 1 to 2 and into the positive source terminal. Positive watts mean absorption. DC uses Gv = i with fixed supply and ground. Block a singular system, condition number above 10¹² or KCL error above 1 nA. Resistance corners are exhaustive up to six uncertain resistances. The transient is nominal only. Initial capacitor voltages are zero. Eliminate algebraic nodes, propagate deviations from steady state with exp(−C⁻¹G Δt), compare half steps at 10⁻⁸ V absolute and 10⁻⁷ relative. Compare a single shunt against the Thevenin exponential. No nonlinear, parasitic or thermal feedback model. A completed solve without a requirement is ungraded. No external simulator or physical correlation claimed.


## board.1

Edit project.json assembly.layout through the board view. Places use ref, x, y, clockwise angle and locked. Track endpoints are named pins with horizontal or vertical first bends. Rectangular keepouts are [x1,y1,x2,y2]. Front copper uses 0.25 mm lines, synthetic 1.2 mm round contacts at 5 mm pitch, square conservative clearance checks and upper-left millimetres. The router only tries two orthogonal paths per pair. Rejected paths remain outstanding. Positions are synthetic. Mounting apertures are paired along the centre line. The front slot starts 1 mm above the floor. Stack height includes substrate plus 4 mm. Cable clearance is unknown.

KiCad 9 review interchange uses front SMD copper and Edge.Cuts. Consulted [KiCad 9 CLI, PCB DRC](https://docs.kicad.org/9.0/en/cli/cli.html). Optional external GPL tool. No automatic installation. Board interchange omits openings, keepouts and mechanical detail. Use layout JSON and STEP together. Missing tools and physical mappings block release.


## system.1

One-way steady DC estimate T = ambient °C + nominal electrical loss W × supplied K/W. No dynamic cooling, hotspot, board field, temperature-dependent resistance or uncertainty propagation. Equivalent power check by source balance. Internal model revision 1, human review pending. No physical correlation. Supply all three quantities with “Set ambient to 25 C; set thermal resistance to 100 K/W; set temperature limit to 26 C”. A supplied limit makes missing inputs blocking. Positive margin means headroom. RC pulsed losses are outside this estimate. Run system checks in Evidence. Select an earlier revision to compare. Worker nodes are queued, cheap dependent checks recompute on each read of that revision.


After accepting a nominal loaded divider try “Choose R1 from 1, 2, 3 kΩ for 0.9-1.1 V”. Ranking maximises minimum distance to the two bounds. Lower resistance breaks ties. The search is nominal. After approval the saved interval is checked against the recorded DC range. Review before applying.


To restore a removed load send “Add load RL 1000 ohms from OUT to RETURN”. Other accepted DC operations include “Add resistor R3 2 kΩ from VIN to OUT” and “Connect R3.1 to RETURN”. Existing nets only. Review the new wiring and placement before any handoff.
