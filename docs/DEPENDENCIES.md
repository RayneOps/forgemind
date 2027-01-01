# Local dependency record

## Sprints 5–9

No new runtime libraries. Optional external KiCad CLI 9 (GPL, separately installed) enables Windows review DRC. Absence blocks review plots. No ngspice dependency. Node 24 runs placement tests with the built-in test runner. Existing CAD licence review remains open. [Walkthrough and limits](SPRINTS_5_9.md)


## Sprint 4

The builder adds no production packages. HTTPX, Pydantic, SQLAlchemy, Alembic, Lucide and the existing browser test stack are reused. The browser fixture uses psutil to verify child process ownership before contacting a test listener.


**Sprint 3**
No new production packages. The editor uses browser SVG, existing React and Next.js (MIT), Lucide (ISC), Python standard library ZIP and existing SQLAlchemy and Alembic (MIT). Uvicorn standard includes dotenv support. See [setup](SPRINT_3.md).


Python 3.14.3 on Windows, Node 24.14.1. Direct recovery pins in apps/api/requirements.txt. Web uses the original npm lockfile without new packages. Keep original licenses with any redistribution. Binary distribution and transitive license review are pending. No third-party engine is a RayneOps invention.

| Upstream | Installed | License and distribution | Role, risk and fallback |
|---|---|---|---|
| [build123d](https://github.com/gumyr/build123d) | 0.13.0 | Apache-2.0, retain license, notices and change notices | CAD API can change. Block exports if unavailable. |
| [CadQuery OCP](https://github.com/CadQuery/OCP) | cadquery-ocp-novtk 8.0.1.1.0 | Apache-2.0 wheel metadata. Verify binding wheel notices and OCCT LGPL-2.1 with exception obligations, provide applicable source and relinking rights before shipping binaries | Native geometry and STEP reader, wheel portability risk. Keep RC independent. |
| [Alembic](https://github.com/sqlalchemy/alembic) | 1.20.1 | MIT, preserve copyright and permission | Schema transitions, ORM compatibility risk. Restore backed-up data on failure. |
| [psutil](https://github.com/giampaolo/psutil) | 7.2.2 | BSD-3-Clause, retain terms, disclaimer and attribution | Sample child RSS. OS visibility varies. Fail closed on monitoring error. |
| [Playwright](https://github.com/microsoft/playwright-python) | 1.64.1 | Apache-2.0, include license and applicable notices. Chromium separate third-party notices | Test only. Browser version drift, manual journey fallback. |
| [HTTPX2](https://pypi.org/project/httpx2/) | 2.16.0 | BSD-3-Clause, retain terms and attribution | Existing TestClient dependency, pin against API drift. Browser tests provide alternate coverage. |
| [bcrypt](https://github.com/pyca/bcrypt) | 4.3.0 | Apache-2.0, retain license and notices | Existing Passlib backend, version warning. Keep compatible pin pending auth upgrade. |
| [NumPy](https://numpy.org/) and [SciPy](https://scipy.org/) | 2.5.4 and 1.18.1 | BSD-3-Clause plus binary component notices | Existing numerical stack. Recheck tolerances after upgrades. Block numerical verdict if unavailable. |

No Pint package was installed. The development card only accepts a small alias set and stores the conversion scales. A general-purpose units layer is pending.


Sprint 2 reuses the pinned [HTTPX](https://www.python-httpx.org/) 0.28.1 synchronous client for the opt-in local gateway (BSD-3-Clause, preserve attribution and terms). No new install or lockfile change. Transport errors require explicit offline selection. NumPy and SciPy also supply vector integration, matrix exponentials and the complete elliptic integral. Gateway credentials stay in server environment variables.

## Sprint 3 installation review

Fresh wheel installation of apps/api/requirements.txt succeeded. pip check reported no broken requirements. Importing the API and constructing both sample experiment designs succeeded. Pip flagged yanked CAD packages, including cadquery-ocp-proxy 8.0.1.1.0, with the stated reason that newer releases have licence fixes. The installed pins were preserved for this sprint. Before redistribution, review the exact CAD wheel licences and validate replacement versions against both historical STEP and STL fixtures. The installed frontend toolchain also warned that ESLint 9.39.5 is deprecated. Plan a separate toolchain upgrade with a clean build and lint regression.


### Sprint 5–9 installation note

The installer again flagged cadquery-ocp-novtk and cadquery-ocp-proxy 8.0.1.1.0 as withdrawn for licence fixes. Review replacement wheels and replay the historical CAD evidence before any binary redistribution. No changes to pins or private registries. The current stack logs a passlib bcrypt version lookup warning during authentication. Synthetic registration and login are checked separately.
