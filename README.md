# ForgeMind | Local sensor lab

## Sprints 5–9

Start in conversation with a loaded divider. Edit the accepted network, route a synthetic board, review system checks and record observations. [Walkthrough and limits](docs/SPRINTS_5_9.md)


## Sprint 4

[Sprint 4 builder setup](docs/SPRINT_4.md) · Sign in to describe a design, review changes and open the editable assembly. Light is the default.


**Sprint 3**
Start with [Sprint 3](docs/SPRINT_3.md) for the connected classroom sensor, setup, offline demo and tests.


## Sprint 2

[Run the lab, compare solver timings and configure the optional local gateway](docs/SPRINT_2.md). The default is offline. The divider, damped oscillator and pendulum are development examples awaiting human review. The prior sensor demonstration remains in docs/demo.

## One minute with the services running

Open http://localhost:3000/auth, create a synthetic account and enter Classroom sensor. Choose **Start Project**. On **Core** review the offline enclosure, Generate and test, rotate the STL and download both files. Change length to 90 and run again. Select RC, run, then change only the voltage limits to 3.15 and 3.17 and rerun. Open the earlier revision to see its evidence.

Independent geometric checks and ideal circuit simulations only. No automated PCB fit, wiring, integrated hardware validation, physical test or verified AI execution.

[Windows setup and evidence](docs/demo/README.md) | [Trace a click](docs/START_HERE.md) | [Status](docs/CAPABILITIES.md) | [Build log](docs/BUILD_LOG.md) | [Decisions](docs/DECISIONS.md) | [Dependencies](docs/DEPENDENCIES.md)

The original tracked database must stay private. Use the isolated setup above. The following historical overview predates recovery. Current capabilities and setup take precedence.

# ForgeMind AI — AI-Native Engineering Workstation

Private Alpha · v0.1.0

ForgeMind is a multidisciplinary AI engineering platform that enables engineers to move from an objective to real, testable engineering artifacts. It runs actual engineering tools, not fabricated results.

## Quick Start

### Backend API

```powershell
cd apps/api
# Install dependencies
pip install fastapi uvicorn sqlalchemy pydantic pydantic[email] python-jose[cryptography] passlib[bcrypt] "bcrypt==4.3.0" httpx numpy scipy sympy openai anthropic

# Start server
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
# Docs: http://localhost:8000/api/docs
```

### Frontend

```powershell
cd apps/web
npm install
npm run dev
# App: http://localhost:3000
```

## Engineering Domains — Implementation Status

| Domain | Status | Tools | Notes |
|--------|--------|-------|-------|
| Control Systems | **Working** | scipy.signal, numpy | Transfer functions, PID, step response, Bode, stability |
| Firmware | **Working** | GCC 10.3.0 | C/C++ compile, diagnostics, scaffolding |
| Electronics | **Partial** | numpy | Analytical calculations; KiCad/ngspice planned |
| Mechanical CAD | **Experimental** | build123d 0.13.0 | Box/cylinder geometry validated; enclosure export has API mismatch |
| Mobile Robotics | **Planned** | — | ROS2/Gazebo integration planned |
| Robotic Arms | **Planned** | — | Analytical FK scaffolded |
| Engineering Simulation | **Planned** | — | CalculiX/Gmsh/OpenFOAM planned |
| Mechatronics | **Planned** | — | Multi-domain coordination |
| Aerial Robotics | **Planned** | — | Civilian only; PX4/ArduPilot planned |
| Manufacturing | **Planned** | — | DFM/BOM planned |

## Verified Engineering Results (Reference Tests)

- **Control**: 7/7 reference tests passing
  - First-order G(s)=1/(s+1): settling 3.9s ✓
  - Critically damped: 0% overshoot ✓
  - Unstable pole detection ✓
  - Bode plot: -3dB at ω=1 rad/s ✓
- **Firmware**: 7/7 reference tests passing
  - Valid C compiles successfully ✓
  - Invalid C fails with correct error count ✓
  - Custom code compilation ✓
- **Electronics**: 7/7 reference tests passing
  - Voltage divider: Vout = Vin × R2/(R1+R2) ✓
  - RC filter cutoff frequency ✓
  - Power budget calculation ✓

## Architecture

```
apps/
  api/          FastAPI backend, SQLite DB (PostgreSQL in production)
  web/          Next.js 16 + TypeScript + Tailwind CSS frontend
apps/api/app/
  models.py     SQLAlchemy ORM models
  auth.py       JWT authentication
  domain_registry.py   All 10 engineering domains with status
  routers/      REST API endpoints
  workers/      Real engineering tool execution
  services/     Agent orchestration
```

## Key Technical Decisions

1. **SQLite for dev, PostgreSQL-ready** — SQLAlchemy allows zero-code migration
2. **python-control incompatible with Python 3.14** — scipy.signal used directly
3. **build123d 0.13.0 works on Python 3.14** — export API differs from docs, workaround applied
4. **bcrypt 4.3.0 required** — bcrypt 5.0.0 incompatible with passlib
5. **No Docker** — process-based workers; Docker recommended for production
6. **Ruflo evaluated but not integrated** — requires Docker runtime; built-in orchestrator used

## What Is NOT Implemented Yet

- Cross-compiler targets (Arduino, ESP32, STM32) — requires toolchain installation
- KiCad/ngspice circuit simulation — planned
- ROS2/Gazebo robotics simulation — planned  
- FEA (CalculiX/Gmsh) — planned
- File upload handling — planned
- WebSocket live job updates — currently uses polling
- Multi-user collaboration — infrastructure ready, not exposed
- Production deployment (Docker, PostgreSQL, nginx) — requires configuration


[Engineering proposals and isolated setup](docs/ENGINEER.md)
