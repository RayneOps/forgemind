# Decisions · 30 December 2026

## Sprint 4

Keep one conversation per project using builder_turns. Store proposals separately from the canonical saved assembly. Resolve accepted actions on the server. Use a private per-tab editor draft keyed by user and project. Approval targets the saved parent explicitly and checks the submitted draft digest. Results use authenticated snapshot and job IDs.


**Sprint 3**
Reuse experiment revisions by physics signature. Keep the board check derived from reopened geometry. See [architecture](ARCHITECTURE.md).


* Extend EngineeringJob with a one-to-one Run and a frozen parent-linked revision. This retains job identity and the first artifact FK. Multiple files are indexed by the immutable result. Nested cases use JSON for this small bounded search. SQL reporting and separate case constraints remain future work.
* Local opaque files keep downloads private and portable without a cloud account. The filesystem and SQL transaction are separate. Handled failures remove new files. A process crash can leave orphan files. Preserve both stores during backup.
* The existing build123d 0.13 top-level export functions worked. The defect was the centred cutter and temporary-only output. Reject legacy export requests explicitly. Core is the persistent path.
* An orthographic SVG triangle view keeps this small binary mesh inspectable without another web dependency. Painter ordering may show seams. The STEP checks and edge checks decide geometry.
* Limit offline parsing to exact examples and explicit unit aliases. This trades language coverage for reproducible requirements. Fixed SI scales avoid an unverified dependency. General dimensional parsing is pending.
* RK45 step control and a separately evaluated exponential give comparable evidence. Positive R and C imply monotone dependence on their product for fixed step and time, so either extreme lies at a corner. No extrapolation to nonlinear models. Exclude decisions within 1 µV of a boundary.
* Use a supervised local child and sampled RSS. This bounds routine development runs but provides no hostile-code sandbox. No user code is accepted by Core. Keep local services on loopback. No human model approval, physical results or AI claims.


## Sprint 2 · 31 December 2026

- Integrate the independent RC states together using the shortest RC step bound. Both engines share parameter construction, uncertainty checks, corner ordering and ranking. Scalar remains the unversioned replay engine. A separate measurement sample is removed from the plot grid before export.
- Keep provider calls on the API process and local loopback. An expiring signed receipt binds the draft and spans to the owner, request, project, parent and current model head. A process restart invalidates outstanding drafts. This local design requires a shared receipt service or key strategy before multi-process deployment. Offline manual requests remain independent of provider availability.
- Fixed educational models share revisions and jobs. A divider produces static measurements. Motion models use a trace and an independent numerical check. No unconstrained experiment gets a design pass. Each card links to the original reference. No new parts database or vendor data.
- Browser artifacts now go into a new temporary directory. Archived recovery files are immutable test inputs.


### Enclosure startup budget

The baseline missed the worker budget at 80 mm. A second API run and a browser run timed out at 90 mm under load. Loading the build123d convenience layer in a new process for every job adds overhead. The current worker calls the already installed Open CASCADE binding directly. It builds the same through-cut solid, exports both formats and verifies the saved files. The cavity test measures any intersection of the probe with the shell. The old demonstration remains build123d evidence. No second CAD library or relaxed timeout was introduced.
