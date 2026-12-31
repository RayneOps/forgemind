# Decisions · 30 December 2026

* Extend EngineeringJob with a one-to-one Run and a frozen parent-linked revision. This retains job identity and the first artifact FK. Multiple files are indexed by the immutable result. Nested cases use JSON for this small bounded search. SQL reporting and separate case constraints remain future work.
* Local opaque files keep downloads private and portable without a cloud account. The filesystem and SQL transaction are separate. Handled failures remove new files. A process crash can leave orphan files. Preserve both stores during backup.
* The existing build123d 0.13 top-level export functions worked. The defect was the centred cutter and temporary-only output. Reject legacy export requests explicitly. Core is the persistent path.
* An orthographic SVG triangle view keeps this small binary mesh inspectable without another web dependency. Painter ordering may show seams. The STEP checks and edge checks decide geometry.
* Limit offline parsing to exact examples and explicit unit aliases. This trades language coverage for reproducible requirements. Fixed SI scales avoid an unverified dependency. General dimensional parsing is pending.
* RK45 step control and a separately evaluated exponential give comparable evidence. Positive R and C imply monotone dependence on their product for fixed step and time, so either extreme lies at a corner. No extrapolation to nonlinear models. Exclude decisions within 1 µV of a boundary.
* Use a supervised local child and sampled RSS. This bounds routine development runs but provides no hostile-code sandbox. No user code is accepted by Core. Keep local services on loopback. No human model approval, physical results or AI claims.
