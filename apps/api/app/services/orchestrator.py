"""
Engineering orchestrator — coordinates specialist agents for engineering tasks.

Design principles:
- Tasks persist in PostgreSQL; agent memory is NOT authoritative
- Agents communicate via structured task records, not shared context
- AI provider is optional; deterministic planning works without it
- Minimum necessary specialists are selected
"""
import json
from typing import Optional
from sqlalchemy.orm import Session
from app import models
from app.domain_registry import DOMAIN_REGISTRY


SPECIALIST_REGISTRY = {
    "requirements": {
        "name": "Requirements Engineer",
        "description": "Elicits requirements, extracts constraints, identifies missing information",
        "domains": ["all"],
    },
    "mechanical": {
        "name": "Mechanical Engineer",
        "description": "CAD modeling, mechanical calculations, geometry inspection",
        "domains": ["mechanical"],
    },
    "electronics": {
        "name": "Electronics Engineer",
        "description": "Circuit design, component selection, schematics, power budgeting",
        "domains": ["electronics"],
    },
    "firmware": {
        "name": "Embedded Systems Engineer",
        "description": "Firmware architecture, C/C++ generation, compilation, hardware interfaces",
        "domains": ["firmware"],
    },
    "robotics": {
        "name": "Robotics Engineer",
        "description": "Robot architecture, kinematics, simulation setup",
        "domains": ["mobile_robotics", "robotic_arms"],
    },
    "control": {
        "name": "Control Systems Engineer",
        "description": "Transfer functions, PID design, stability analysis",
        "domains": ["control_systems"],
    },
    "simulation": {
        "name": "Simulation Engineer",
        "description": "FEA/CFD setup, solver selection, results interpretation",
        "domains": ["simulation"],
    },
    "manufacturing": {
        "name": "Manufacturing Engineer",
        "description": "DFM review, BOM generation, assembly instructions",
        "domains": ["manufacturing"],
    },
    "verification": {
        "name": "Verification Engineer",
        "description": "Independent calculation checks, constraint validation, artifact review",
        "domains": ["all"],
    },
    "documentation": {
        "name": "Documentation Engineer",
        "description": "Engineering reports, design specifications, technical handoff",
        "domains": ["all"],
    },
}

# Domain keyword → specialist mappings
DOMAIN_KEYWORD_MAP = {
    "mechanical": ["mechanical", "cad", "enclosure", "bracket", "housing", "geometry", "3d", "part", "assembly"],
    "electronics": ["circuit", "pcb", "schematic", "resistor", "capacitor", "voltage", "current", "power", "electronics", "electrical"],
    "firmware": ["firmware", "embedded", "microcontroller", "arduino", "esp32", "stm32", "gpio", "uart", "spi", "i2c", "pwm", "code", "c++", "programming"],
    "control": ["pid", "controller", "transfer function", "stability", "control system", "feedback", "bode", "step response", "actuator"],
    "mobile_robotics": ["robot", "mobile robot", "wheeled", "differential drive", "navigation", "slam", "ros"],
    "robotic_arms": ["arm", "manipulator", "kinematics", "inverse kinematics", "joint", "end effector"],
    "simulation": ["simulation", "fea", "finite element", "stress analysis", "cfd", "fluid", "thermal"],
    "manufacturing": ["manufacturing", "fabrication", "3d print", "cnc", "bom", "assembly", "prototype"],
}


class EngineeringOrchestrator:
    def __init__(self, db: Session, project_id: str, coordinator_task_id: str):
        self.db = db
        self.project_id = project_id
        self.coordinator_task_id = coordinator_task_id

    def plan(self, objective: str, domain_hints: list, project_context: dict) -> dict:
        """
        Decompose engineering objective into tasks, select minimum specialist team.
        Local planning only. No provider calls.
        """
        # Rule-based domain detection
        detected_domains = self._detect_domains(objective, domain_hints)
        selected_specialists = self._select_specialists(detected_domains)
        task_plan = self._build_task_plan(objective, detected_domains, selected_specialists)

        ai_plan = None
        # Create subtasks in DB
        created_tasks = self._create_subtasks(task_plan)

        reasoning = (
            f"Detected domains: {', '.join(detected_domains)}. "
            f"Selected specialists: {', '.join(selected_specialists)}. "
            f"Created {len(created_tasks)} tasks."
        )
        return {
            "objective": objective,
            "detected_domains": detected_domains,
            "selected_specialists": selected_specialists,
            "task_plan": task_plan,
            "created_task_ids": [t.id for t in created_tasks],
            "ai_plan": ai_plan,
            "reasoning": reasoning,
        }

    def _detect_domains(self, objective: str, hints: list) -> list:
        text = objective.lower()
        detected = set(hints)
        for domain, keywords in DOMAIN_KEYWORD_MAP.items():
            if any(kw in text for kw in keywords):
                detected.add(domain)
        if not detected:
            detected.add("mechanical")  # default: mechanical for unclassified objectives
        return sorted(detected)

    def _select_specialists(self, domains: list) -> list:
        specialists = {"requirements"}  # always include requirements engineer
        for specialist, info in SPECIALIST_REGISTRY.items():
            if "all" in info["domains"]:
                continue  # requirements/verification/documentation added separately
            if any(d in domains for d in info["domains"]):
                specialists.add(specialist)
        # Always add verification for engineering work
        specialists.add("verification")
        return sorted(specialists)

    def _build_task_plan(self, objective: str, domains: list, specialists: list) -> list:
        tasks = []
        task_num = 1

        tasks.append({
            "step": task_num,
            "agent": "requirements",
            "description": f"Elicit requirements and constraints for: {objective}",
            "inputs": {"objective": objective},
            "depends_on": [],
        })
        task_num += 1

        for specialist in specialists:
            if specialist in ("requirements", "verification", "documentation"):
                continue
            info = SPECIALIST_REGISTRY.get(specialist, {})
            tasks.append({
                "step": task_num,
                "agent": specialist,
                "description": f"{info.get('name', specialist)}: analyze and produce engineering artifacts",
                "inputs": {"objective": objective, "domains": domains},
                "depends_on": [1],  # depends on requirements
            })
            task_num += 1

        tasks.append({
            "step": task_num,
            "agent": "verification",
            "description": "Independent verification of engineering artifacts and calculations",
            "inputs": {"objective": objective},
            "depends_on": list(range(2, task_num)),
        })

        return tasks

    def _create_subtasks(self, task_plan: list) -> list:
        created = []
        for task_def in task_plan:
            task = models.AgentTask(
                project_id=self.project_id,
                parent_task_id=self.coordinator_task_id,
                agent_type=task_def["agent"],
                task_description=task_def["description"],
                status="pending",
                inputs_json=task_def.get("inputs", {}),
            )
            self.db.add(task)
            created.append(task)
        self.db.commit()
        return created
