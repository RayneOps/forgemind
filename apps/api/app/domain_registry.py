"""
Domain registry — describes every engineering domain, its capabilities,
required tools, and current implementation status.

Status values: working | partial | experimental | planned | blocked
"""

from typing import Any

DOMAIN_REGISTRY: dict[str, dict[str, Any]] = {
    "control_systems": {
        "id": "control_systems",
        "name": "Control Systems & Automation",
        "description": "Transfer functions, PID controllers, stability analysis, simulation",
        "status": "working",
        "capabilities": [
            "transfer_function_analysis",
            "pid_controller_design",
            "step_response",
            "bode_plot_data",
            "stability_margins",
            "state_space_analysis",
            "parameter_sweep",
        ],
        "tools": ["numpy", "scipy"],
        "tool_versions": {"numpy": "2.5.1", "scipy": "1.18.x"},
        "accepted_inputs": ["transfer_function_spec", "state_space_spec", "pid_params"],
        "output_formats": ["json_report", "plot_data", "step_response_data"],
        "verification_methods": ["numerical_tolerance_check", "stability_eigenvalue_check"],
        "notes": "python-control incompatible with Python 3.14; implemented directly via scipy.signal",
    },
    "firmware": {
        "id": "firmware",
        "name": "Embedded Systems & Firmware",
        "description": "C/C++ project generation, compilation, static analysis",
        "status": "working",
        "capabilities": [
            "c_project_generation",
            "cpp_project_generation",
            "compilation_with_gcc",
            "build_diagnostics",
            "unit_test_scaffolding",
        ],
        "tools": ["gcc", "g++"],
        "tool_versions": {"gcc": "10.3.0 (tdm64)", "g++": "10.3.0 (tdm64)"},
        "accepted_inputs": ["firmware_spec", "c_source", "cpp_source"],
        "output_formats": ["compiled_binary", "build_log", "diagnostics_json"],
        "verification_methods": ["compilation_success", "warning_count", "error_count"],
        "notes": "Compilation runs in isolated temp directory. Hardware execution not verified.",
    },
    "electronics": {
        "id": "electronics",
        "name": "Electronics, Circuits & PCB",
        "description": "Circuit calculations, component selection, schematic artifacts, BOM",
        "status": "partial",
        "capabilities": [
            "ohms_law_calculation",
            "power_budget",
            "voltage_divider",
            "rc_filter_design",
            "component_compatibility_check",
            "bom_generation",
            "netlist_artifact",
        ],
        "tools": ["numpy"],
        "tool_versions": {"numpy": "2.5.1"},
        "accepted_inputs": ["circuit_spec", "component_list"],
        "output_formats": ["calculation_report", "bom_json", "netlist_text"],
        "verification_methods": ["kirchhoffs_laws_check", "power_balance_check"],
        "notes": "KiCad/ngspice integration planned. Current: analytical calculations only.",
    },
    "mechanical": {
        "id": "mechanical",
        "name": "Mechanical Design & CAD",
        "description": "Parametric 3D modeling, STEP/STL export, mass properties",
        "status": "experimental",
        "capabilities": [
            "parametric_part_spec",
            "mass_properties_calculation",
            "geometry_validity_check",
        ],
        "tools": ["build123d"],
        "tool_versions": {"build123d": "pending Python 3.14 compatibility check"},
        "accepted_inputs": ["enclosure_spec", "bracket_spec", "parametric_dimensions"],
        "output_formats": ["step_file", "stl_file", "validation_report"],
        "verification_methods": ["bounding_box_check", "volume_check", "solid_validity"],
        "notes": "build123d compatibility with Python 3.14 under evaluation. Parametric specs always stored.",
    },
    "mobile_robotics": {
        "id": "mobile_robotics",
        "name": "Mobile Robotics",
        "description": "Wheeled robot kinematics, robot descriptions, navigation modeling",
        "status": "experimental",
        "capabilities": [
            "differential_drive_kinematics",
            "robot_description_generation",
            "sensor_architecture",
        ],
        "tools": ["numpy", "scipy"],
        "tool_versions": {"numpy": "2.5.1"},
        "accepted_inputs": ["robot_spec"],
        "output_formats": ["kinematics_report", "urdf_skeleton"],
        "verification_methods": ["kinematics_consistency_check"],
        "notes": "ROS2/Gazebo integration planned. Educational kinematics calculations implemented.",
    },
    "mechatronics": {
        "id": "mechatronics",
        "name": "Mechatronics & System Integration",
        "description": "System-level architecture, subsystem coordination, BOM",
        "status": "planned",
        "capabilities": ["system_architecture", "subsystem_compatibility", "system_bom"],
        "tools": [],
        "notes": "Coordinates other domains. Infrastructure in place.",
    },
    "aerial_robotics": {
        "id": "aerial_robotics",
        "name": "Civilian Aerial Robotics",
        "description": "Airframe modeling, power estimation, flight simulation (civilian/research only)",
        "status": "planned",
        "capabilities": ["airframe_concept", "power_endurance_estimate"],
        "tools": [],
        "notes": "Strictly civilian. PX4/ArduPilot integration planned.",
    },
    "robotic_arms": {
        "id": "robotic_arms",
        "name": "Robotic Arms & Manipulators",
        "description": "FK/IK, workspace analysis, trajectory simulation",
        "status": "experimental",
        "capabilities": ["forward_kinematics", "workspace_estimate", "joint_limit_validation"],
        "tools": ["numpy"],
        "notes": "Analytical FK implemented. MoveIt2/Pinocchio integration planned.",
    },
    "simulation": {
        "id": "simulation",
        "name": "Engineering Simulation (FEA/CFD)",
        "description": "FEA setup, mesh generation, solver execution",
        "status": "planned",
        "capabilities": ["simulation_setup", "boundary_conditions"],
        "tools": [],
        "notes": "CalculiX/Gmsh/OpenFOAM integration planned. No fabricated results.",
    },
    "manufacturing": {
        "id": "manufacturing",
        "name": "Product Prototyping & Manufacturing",
        "description": "DFM review, BOM, assembly instructions, fabrication files",
        "status": "planned",
        "capabilities": ["dfm_review", "bom_generation", "assembly_instructions"],
        "tools": [],
        "notes": "Manufacturing readiness checks planned. No false certification claims.",
    },
}


def get_domain(domain_id: str) -> dict | None:
    return DOMAIN_REGISTRY.get(domain_id)


def list_domains() -> list[dict]:
    return list(DOMAIN_REGISTRY.values())


def get_working_domains() -> list[str]:
    return [d["id"] for d in DOMAIN_REGISTRY.values() if d["status"] == "working"]
