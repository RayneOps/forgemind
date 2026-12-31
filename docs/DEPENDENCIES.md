# Local dependency record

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
