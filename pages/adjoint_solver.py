from asyncio import subprocess
from datetime import datetime
from unittest import result

import streamlit as st
import subprocess 
import pathlib
import os, shutil
from modules.mesh_generator import build_mesh_command, generate_mesh 
from modules.su2_config_generator import generate_su2_config, write_config_to_workspace
from modules.su2_runner import  run_su2_simulation

from copy import deepcopy

from modules.mesh_config_params import generate_mesh_and_config_params

#from modules.adjoint_optimization import to_float

WORK_DIR = pathlib.Path("cfd_workspace").absolute()
WORK_DIR.mkdir(exist_ok=True)
from pathlib import Path

SU2_CONFIG_PATH = pathlib.Path.joinpath(WORK_DIR, "config.cfg")

def create_run_directory(base_dir, run_name=None):
    """Create a timestamped run directory"""
    if run_name is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        run_name = f"run_{timestamp}"
    
    run_dir = Path(base_dir) / run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir

def save_su2_config(config: dict, path: Path = SU2_CONFIG_PATH):
    path.write_text(config_to_text(config))
# =========================================================
# Replace these with your modularized default parameter files
# =========================================================

DEFAULT_MESH_PARAMS = {
    "airfoil_param": "0012",
    "farfield_radius": 10.0,
    "first_layer_height": 3e-5,
    }

DEFAULT_SU2_CONFIG = {
    "common": {
        "MATH_PROBLEM": "DIRECT",
        "MACH_NUMBER": "0.8",
        "AOA": "2.0",
        "REYNOLDS_NUMBER": "6000000",
        "CFL_NUMBER": "5.0",
        "ITER": "2000",
        "CONV_RESIDUAL_MINVAL": "-8",
        "MESH_FILENAME": "mesh.su2",
    },
    
    "discrete": {
        "MATH_PROBLEM": "DISCRETE_ADJOINT",
        "OBJECTIVE_FUNCTION": "DRAG",
        "ITER": "500",
        "CONV_RESIDUAL_MINVAL": "-8",
        
    },

    "continuous": {
        "MATH_PROBLEM": "CONTINUOUS_ADJOINT",
        "OBJECTIVE_FUNCTION": "DRAG",
        "ITER": "500",
        "CONV_RESIDUAL_MINVAL": "-8",
        
    },

    "deform": {
        "DV_KIND": "HICKS_HENNE",
        "DV_MARKER": "airfoil",
        
    },
}

if "su2_config" not in st.session_state:
    st.session_state.su2_config = deepcopy(DEFAULT_SU2_CONFIG)
# =========================================================
# Helpers
# =========================================================

def parse_su2_config(text: str) -> dict:
    """
    Very simple SU2 .cfg parser.

    Handles lines like:

        MACH_NUMBER= 0.8

    Ignores blank lines and comments starting with % or #.
    """
    config = {}

    for line in text.splitlines():
        line = line.strip()

        if not line:
            continue

        if line.startswith("%") or line.startswith("#"):
            continue

        if "=" not in line:
            continue

        key, value = line.split("=", 1)

        # Remove inline comments if present
        value = value.split("%", 1)[0].strip()

        config[key.strip()] = value

    return config

def config_to_text(config: dict) -> str:
    """
    Convert an SU2 config dictionary back into .cfg-style text.
    """

    lines = []

    for key, value in config.items():

        # Optional: handle list/tuple values in a SU2-like way
        if isinstance(value, (list, tuple)):
            value = "( " + ", ".join(str(item) for item in value) + " )"

        lines.append(f"{key}= {value}")

    return "\n".join(lines)


# =========================================================
# Session state initialization
# =========================================================

st.session_state.setdefault(
    "mesh_params",
    deepcopy(DEFAULT_MESH_PARAMS)
)

st.session_state.setdefault(
    "su2_config",
    deepcopy(DEFAULT_SU2_CONFIG)
)

st.session_state.setdefault(
    "active_dialog",
    None
)

st.session_state.setdefault(
    "notification",
    None
)

# =========================================================
# Mesh parameter dialog
# =========================================================

#if "mesh_params" not in st.session_state:
#    st.session_state.mesh_params = {
#        "airfoil": "0012",
#        "farfield_radius": 10.0,
#        "aoa": 2.0,
#        "first_layer_height": 3e-5,
#    }
@st.dialog("Enter mesh parameters", width="large")
def mesh_parameters_dialog():
    """
    Modal dialog for editing meshing parameters.
    """

    # Get current values
    params = st.session_state.mesh_params

    with st.form("mesh_parameters_form"):

        airfoil = ["0012", "2412", "4412", "6412"]

        current_airfoil = params.get("airfoil", "0012")
        if current_airfoil not in airfoil:
            current_airfoil = "0012"

        airfoil_param = st.selectbox(
            "NACA airfoil",
            airfoil,
            index=airfoil.index(current_airfoil)
        )

        farfield_radius = st.number_input(
            "Farfield radius",
            value=float(params.get("farfield_radius", 10.0)),
            min_value=0.0,
            step=0.5,
            help="Distance to the farfield boundary."
        )
       
        first_layer_height = st.number_input(
            "Boundary-layer first layer height",
            min_value=1e-6,
            max_value=0.1,
            value=0.001,
            step=0.0001,
            format="%.6f"
        )

        st.divider()
        
        apply_col, cancel_col = st.columns(2)

        if apply_col.form_submit_button("Apply", type="primary"):
            st.session_state.mesh_params = {
                "airfoil_param": airfoil_param,
                "farfield_radius": farfield_radius,
                "first_layer_height": first_layer_height,
            }

            st.session_state.active_dialog = None
            st.session_state.notification = "Mesh parameters updated."
            #    st.rerun()

        if cancel_col.form_submit_button("Cancel"):
            st.session_state.active_dialog = None
            #    st.rerun()
# =========================================================
# SU2 configuration dialog
# =========================================================
    
@st.dialog("Enter SU2 Configuration", width="large")
def su2_config_dialog():
    """
    Modal dialog for editing SU2 configuration parameters.
    """
    cfg = st.session_state.su2_config

    tab_common, tab_discrete, tab_continuous, tab_deform = st.tabs(
        [
            "Common parameters",
            "Discrete adjoint",
            "Continuous adjoint",
            "Deformation",
        ]
    )

    with tab_common:
        with st.form("common_params_form"):

            mach = st.number_input(
                "Mach",
                value=float(cfg.get("MACH_NUMBER", 0.8)),
                step=0.01,
                format="%.4f"
            )

            aoa = st.number_input(
                "Angle of attack",
                value=float(cfg.get("AOA", 2.0)),
                step=0.5
            )

            reynolds = st.number_input(
                "Reynolds number",
                value=int(cfg.get("REYNOLDS_NUMBER", 1000000)),
                step=10000,
                min_value=100
            )

            cfl = st.number_input(
                            "CFL number",
                            value=int(cfg.get("CFL_NUMBER", 5)),
                            step=1,
                            min_value=1
                        )
            

            num_iter = st.number_input(
                "Primal iterations",
                value=int(cfg.get("ITER", 1000)),
                min_value=1,
                step=50
            )

            conv_residual = st.number_input(
                "Convergence residual (log)",
                value=float(cfg.get("CONV_RESIDUAL_MINVAL", -8)),
                step=1.0
            )

            if st.form_submit_button("Apply common parameters", type="primary"):
                cfg.update(
                    {
                        "MACH_NUMBER": str(mach),
                        "AOA": str(aoa),
                        "REYNOLDS_NUMBER": str(reynolds),
                        "CFL_NUMBER": str(cfl),
                        "ITER": str(num_iter),
                        "CONV_RESIDUAL_MINVAL": str(conv_residual),
                    }
                )
                st.session_state.su2_config["common"].update(
                    {
                        "MACH_NUMBER": str(mach),
                        "AOA": str(aoa),
                        "REYNOLDS_NUMBER": str(reynolds),
                        "CFL_NUMBER": str(cfl),
                        "ITER": str(num_iter),
                        "CONV_RESIDUAL_MINVAL": str(conv_residual),
                    }
                )
                #    st.rerun()

    with tab_discrete:
        with st.form("discrete_params_form"):

            disc_iter= st.number_input(
                "Discrete adjoint iterations",
                value=int(cfg.get("DISC_ITER", 500)),
                min_value=1,
                step=50
            )

            objective = st.selectbox(
                "Objective function",
                ["DRAG", "LIFT", "MOMENT_Z"],
                index=["DRAG", "LIFT", "MOMENT_Z"].index(
                    cfg.get("OBJECTIVE_FUNCTION", "DRAG")
                )
            )

            if st.form_submit_button("Apply discrete parameters", type="primary"):
                cfg.update(
                    {
                        "ITER": str(disc_iter),
                        "OBJECTIVE_FUNCTION": objective,
                    }
                )
                st.session_state.su2_config["discrete"].update(
                    {
                        "ITER": str(disc_iter),
                        "OBJECTIVE_FUNCTION": objective,
                    }
                )
                #    st.rerun()
                

    with tab_continuous:
        with st.form("continuous_params_form"):

            cont_iter = st.number_input(
                "Continuous adjoint iterations",
                value=int(cfg.get("CONT_ITER", 500)),
                min_value=1,
                step=50
            )

            cont_objective = st.selectbox(
                "Objective function",
                ["DRAG", "LIFT", "MOMENT_Z"],
                index=["DRAG", "LIFT", "MOMENT_Z"].index(
                    cfg.get("OBJECTIVE_FUNCTION", "DRAG")
                )
            )

            if st.form_submit_button("Apply continuous parameters", type="primary"):
                cfg.update(
                    {
                        "CONT_ITER": str(cont_iter),
                        "OBJECTIVE_FUNCTION": cont_objective,
                    }
                )
                st.session_state.su2_config["continuous"].update(
                    {
                        "CONT_ITER": str(cont_iter),
                        "OBJECTIVE_FUNCTION": cont_objective,
                    }
                )
                st.session_state.su2_config["continuous"].update(
                    {
                        "ITER": str(cont_iter),
                        "OBJECTIVE_FUNCTION": cont_objective,
                    }
                )
                #    st.rerun()

    with tab_deform:
        with st.form("deform_params_form"):

            dv_kind = st.selectbox(
                "Design variable kind",
                ["HICKS_HENNE", "FFD_SETTING", "NACA_4DIGITS"],
                index=0
            )

            dv_marker = st.text_input(
                "Design variable marker",
                value=cfg.get("DV_MARKER", "airfoil")
            )

            if st.form_submit_button("Apply deform parameters", type="primary"):
                cfg.update(
                    {
                        "DV_KIND": dv_kind,
                        "DV_MARKER": dv_marker,
                    }
                )
            #    st.rerun()
    st.session_state.active_dialog = None
    st.session_state.notification = "su2 parameters updated."
    

# =========================================================
# Main page
# =========================================================

st.title("Adjoint Solver — Circle/NACA/BL template")

st.write(
    "Configure the mesh and SU2 simulation parameters using the popup dialogs. "
    "The sidebar is reserved for the adjoint simulation controls."
)

# Show temporary notification
if st.session_state.notification:
    st.success(st.session_state.notification)
    st.session_state.notification = None

# Buttons to open dialogs
button_col_1, button_col_2 = st.columns(2)

with button_col_1:
    if st.button(
        "Enter mesh parameters",
        width='content',
        type="secondary"
    ):
        st.session_state.active_dialog = "mesh"

with button_col_2:
    if st.button(
        "Enter SU2 config parameters",
        width='content',
        type="secondary"
    ):
        st.session_state.active_dialog = "su2"

st.divider()

# Current parameter summary
summary_col_1, summary_col_2 = st.columns(2)

with summary_col_1:
    st.subheader("Current mesh parameters")
    st.json(st.session_state.mesh_params)

with summary_col_2:
    st.subheader("Current SU2 configuration")
    st.json(st.session_state.su2_config)

# Render the active dialog
if st.session_state.active_dialog == "mesh":
    mesh_parameters_dialog()

elif st.session_state.active_dialog == "su2":
    su2_config_dialog()


# =========================================================
# Sidebar: adjoint simulation controls
# =========================================================
import subprocess
import time

with st.sidebar:

    st.header("Solver workflow")

    # -------------------------------------------------------
    # Step tracking
    # -------------------------------------------------------

    if "workflow_status" not in st.session_state:
        st.session_state.workflow_status = {
            "mesh": "not started",
            "primal": "not started",
            "adjoint": "not started",
            "deform": "not started",
        }

    status = st.session_state.workflow_status

    # -------------------------------------------------------
    # Display current status
    # -------------------------------------------------------

    st.subheader("Status")

    for stage, state in status.items():
        if state == "success":
            st.success(f"{stage}: {state}")
        elif state == "running":
            st.info(f"{stage}: {state}")
        elif state == "failed":
            st.error(f"{stage}: {state}")
        else:
            st.write(f"{stage}: {state}")

    st.divider()

    # -------------------------------------------------------
    # Adjoint method selection
    # -------------------------------------------------------

    adjoint_method = st.radio(
        "Adjoint method",
        ["Discrete", "Continuous"],
        index=0
    )

    st.divider()

    # -------------------------------------------------------
    # Run controls
    # -------------------------------------------------------

    run_mode = st.radio(
        "Run mode",
        ["Full workflow", "Step by step"],
        index=0
    )
    if st.button("Run full CFD pipeline", width='stretch', key="btn_full_pipeline"):   # Generate mesh and get parameters
        result = generate_mesh_and_config_params()
        
        if result is None:
            st.stop()
    
        mesh_filename = result["mesh_filename"]
        su2_params = result["su2_params"]
        if run_mode == "Full workflow":

            # Step 1: generate all configs
            # CORRECT: write the config text to a file, then pass the FILENAME
            config_text = generate_su2_config(mode="direct", **su2_params)

            config_path = Path(WORK_DIR) / "primal_config.cfg"
            config_path.write_text(config_text)

            # Pass the filename, not the content
            write_config_to_workspace(config_text, WORK_DIR, filename="primal_config.cfg")
            
            # Now add solver-specific parameters based on adjoint method
            if adjoint_method == "Discrete":
                # Merge discrete parameters into su2_params
                su2_params.update(st.session_state.su2_config["discrete"])
                
                discrete_cfg = generate_su2_config(mode="discrete_adjoint", **su2_params)
                write_config_to_workspace(discrete_cfg, WORK_DIR, filename="discrete_adjoint_config.cfg")

            elif adjoint_method == "Continuous":

                # Merge continuous parameters into su2_params
                su2_params.update(st.session_state.su2_config["continuous"])

                continuous_cfg_text = generate_su2_config(mode="continuous_adjoint", **su2_params)
                cont_config_path = Path(WORK_DIR) / "continuous_adjoint_config.cfg"
                cont_config_path.write_text(continuous_cfg_text)
                write_config_to_workspace(continuous_cfg_text, WORK_DIR, filename="continuous_adjoint_config.cfg")

            su2_params.update(st.session_state.su2_config["deform"])
            deform_cfg = generate_su2_config(mode="deform", **su2_params)
                                    
            write_config_to_workspace(deform_cfg, WORK_DIR, filename="deform_config.cfg")
            
            # Dictionary - tracks state across the workflow
            workflow_status = st.session_state.workflow_status

            # 1. Set status to running
            workflow_status["primal"] = "running"

            # 2. Run the solver (one progress indicator)
            with st.status("Step 1: Primal solver", expanded=True) as primal_status:
                primal_status.write("Starting SU2_CFD...")
                result = run_su2_simulation("SU2_CFD", "primal_config.cfg", WORK_DIR)

                if result["status"] == "success":
                    primal_status.write("✅ Complete.")
                    primal_status.update(label="Primal complete", state="complete")
                else:
                    primal_status.write(f"❌ {result.get('error', 'Failed')}")
                    primal_status.update(label="Primal failed", state="error")

            # 3. Update dictionary ALWAYS (outside the status block)
            workflow_status["primal"] = result["status"]

            # 4. Stop if failed (after dictionary is updated)
            if result["status"] != "success":
                st.stop()

            # Step 2: Rename restart file for adjoint
            restart_file = Path(WORK_DIR) / "restart_flow.dat"
            solution_file = Path(WORK_DIR) / "solution_flow.dat"

            if restart_file.exists():
                shutil.copy2(str(restart_file), str(solution_file))
            else:
                st.error("Primal did not produce restart_flow.dat.")
                st.stop()

            # Step 3: run adjoint
            workflow_status["adjoint"] = "running"

            # Use 'adjoint_status' for the Streamlit status widget
            with st.status("Step 2: Adjoint solver", expanded=True) as adjoint_status:
                if adjoint_method == "Continuous":
                    adjoint_status.write("Starting SU2_CFD...")
                    result = run_su2_simulation("SU2_CFD", "continuous_adjoint_config.cfg", WORK_DIR)
                elif adjoint_method == "Discrete":
                    adjoint_status.write("Starting SU2_CFD_AD...")
                    result = run_su2_simulation("SU2_CFD_AD", "discrete_adjoint_config.cfg", WORK_DIR)

                if result["status"] == "success":
                    adjoint_status.write("✅ Complete.")
                    adjoint_status.update(label="Adjoint complete", state="complete")
                else:
                    adjoint_status.write(f"❌ {result.get('error', 'Failed')}")
                    adjoint_status.update(label="Adjoint failed", state="error")

            workflow_status["adjoint"] = result["status"]
            if result["status"] != "success":
                    st.stop()
            
            # Step 4: run deformation (optional)
            workflow_status["deform"] = "running"

            with st.status("Step 3: Deform solver", expanded=True) as deform_status:
                deform_status.write("Starting SU2_DEF...")
                result = run_su2_simulation("SU2_DEF", "deform_config.cfg", WORK_DIR)

                if result["status"] == "success":
                    deform_status.write("✅ Complete.")
                    deform_status.update(label="Deform complete", state="complete")
                else:
                    deform_status.write(f"❌ {result.get('error', 'Failed')}")
                    deform_status.update(label="Deform failed", state="error")

                workflow_status["deform"] = result["status"]
                if result["status"] != "success":
                    st.stop()
                else:
                    st.success("Full workflow complete.")

    
    else:
        
        # Step by step mode
        st.subheader("Step by step workflow")
        result = generate_mesh_and_config_params()
                
        if result is None:
            st.stop()
    
        mesh_filename = result["mesh_filename"]
        su2_params = result["su2_params"]
        
        # Add a selector for which step to run
        step_choice = st.selectbox(
            "Select step to execute:",
            ["Generate all configs", "Run primal", "Run continuous adjoint", "Run discrete adjoint", "Run deformation"]
        )
        
        if step_choice == "Generate all configs":
            if st.button("Generate all configuration files", width='stretch', key="btn_generate_configs"):
                su2_config = st.session_state.su2_config
                su2_params = {
                    "mesh_filename": mesh_filename,
                    "use_bl": st.session_state.mesh_params["use_bl"],
                    "MATH_PROBLEM": st.session_state.su2_config["common"]["MATH_PROBLEM"],
                    "MACH_NUMBER": st.session_state.su2_config["common"]["MACH_NUMBER"],
                    "AOA": st.session_state.su2_config["common"]["AOA"],
                    "REYNOLDS_NUMBER": st.session_state.su2_config["common"]["REYNOLDS_NUMBER"],
                    "CONV_RESIDUAL_MINVAL": st.session_state.su2_config["common"]["CONV_RESIDUAL_MINVAL"],
                    "mesh_topology": st.session_state.mesh_params["mesh_topology"],
                    "geometry_type": st.session_state.mesh_params["geometry_type"],
                    "log_mesh_type": st.session_state.mesh_params["log_mesh_type"],
                    "CFL_NUMBER": st.session_state.su2_config["common"]["CFL_NUMBER"],
                    "ITER": st.session_state.su2_config["common"]["ITER"],
                    "OBJECTIVE_FUNCTION": st.session_state.su2_config["discrete"]["OBJECTIVE_FUNCTION"],
                    "DV_KIND": st.session_state.su2_config["deform"]["DV_KIND"],
                    "DV_MARKER": st.session_state.su2_config["deform"]["DV_MARKER"]
                }
                
                # Generate primal config
                config_text = generate_su2_config(mode="direct", **su2_params)
                config_path = Path(WORK_DIR) / "primal_config.cfg"
                config_path.write_text(config_text)
                st.success(f"✅ Generated: {config_path.name}")
                
                # Generate discrete adjoint config
                su2_params_discrete = su2_params.copy()
                su2_params_discrete.update(st.session_state.su2_config["discrete"])
                discrete_cfg = generate_su2_config(mode="discrete_adjoint", **su2_params_discrete)
                write_config_to_workspace(discrete_cfg, WORK_DIR, filename="discrete_adjoint_config.cfg")
                st.success(f"✅ Generated: discrete_adjoint_config.cfg")
                
                # Generate continuous adjoint config
                su2_params_continuous = su2_params.copy()
                su2_params_continuous.update(st.session_state.su2_config["continuous"])
                continuous_cfg_text = generate_su2_config(mode="continuous_adjoint", **su2_params_continuous)
                write_config_to_workspace(continuous_cfg_text, WORK_DIR, filename="continuous_adjoint_config.cfg")
                st.success(f"✅ Generated: continuous_adjoint_config.cfg")
                
                # Generate deform config
                deform_cfg = generate_su2_config(mode="deform", **su2_params)
                   
                write_config_to_workspace(deform_cfg, WORK_DIR, filename="deform_config.cfg")
                st.success(f"✅ Generated: deform_config.cfg")
                
                st.success("🎉 All config files generated successfully!")
        
        elif step_choice == "Run primal":
            if st.button("Run primal solver", width='stretch', key="btn_run_primal"):
                primal_cfg = WORK_DIR / "primal_config.cfg"
                
                if not primal_cfg.exists():
                    st.error("❌ primal_config.cfg not found. Generate configs first.")
                else:
                    with st.spinner("Running primal solver..."):
                        result = run_su2_simulation("SU2_CFD", "primal_config.cfg", WORK_DIR)
                    
                    if result["status"] == "success":
                        st.success("✅ Primal solve completed successfully!")
                        
                        # Rename restart file for adjoint
                        restart_file = Path(WORK_DIR) / "restart_flow.dat"
                        solution_file = Path(WORK_DIR) / "solution_flow.dat"
            
                        if restart_file.exists():
                            shutil.copy2(str(restart_file), str(solution_file))
                        else:
                            st.error("Primal did not produce restart_flow.dat.")
                            st.stop()
                        
        elif step_choice == "Run continuous adjoint":
            if st.button("Run continuous adjoint solver", width='stretch', key="btn_run_continuous_adjoint"):
                adjoint_cfg = WORK_DIR / "continuous_adjoint_config.cfg"
                solution_file = WORK_DIR / "solution_flow.dat"
                
                # Check prerequisites
                if not adjoint_cfg.exists():
                    st.error("❌ continuous_adjoint_config.cfg not found. Generate configs first.")
                elif not solution_file.exists():
                    st.error("❌ solution_flow.dat not found. Run primal solver first.")
                else:
                    with st.spinner("Running continuous adjoint solver..."):
                        result = run_su2_simulation("SU2_CFD", "continuous_adjoint_config.cfg", WORK_DIR)
                    
                    if result["status"] == "success":
                        st.success("✅ Continuous adjoint solve completed successfully!")
                        # Check for adjoint output files
                        adj_solution = WORK_DIR / "solution_adj.dat"
                        surface_adj = WORK_DIR / "surface_adjoint.dat"
                        if adj_solution.exists():
                            st.info(f"💾 Adjoint solution saved: {adj_solution.name}")
                        if surface_adj.exists():
                            st.info(f"💾 Surface sensitivities saved: {surface_adj.name}")
                    else:
                        st.error(f"❌ Continuous adjoint solve failed: {result.get('error', 'Unknown error')}")
        
        elif step_choice == "Run discrete adjoint":
            if st.button("Run discrete adjoint solver", width='stretch', key="btn_run_discrete_adjoint"):
                adjoint_cfg = WORK_DIR / "discrete_adjoint_config.cfg"
                solution_file = WORK_DIR / "solution_flow.dat"
                
                # Check prerequisites
                if not adjoint_cfg.exists():
                    st.error("❌ discrete_adjoint_config.cfg not found. Generate configs first.")
                elif not solution_file.exists():
                    st.error("❌ solution_flow.dat not found. Run primal solver first.")
                else:
                    with st.spinner("Running discrete adjoint solver..."):
                        result = run_su2_simulation("SU2_CFD_AD", "discrete_adjoint_config.cfg", WORK_DIR)
                    
                    if result["status"] == "success":
                        st.success("✅ Discrete adjoint solve completed successfully!")
                        # Check for adjoint output files
                        adj_solution = WORK_DIR / "solution_adj.dat"
                        surface_adj = WORK_DIR / "surface_adjoint.dat"
                        if adj_solution.exists():
                            st.info(f"💾 Adjoint solution saved: {adj_solution.name}")
                        if surface_adj.exists():
                            st.info(f"💾 Surface sensitivities saved: {surface_adj.name}")
                    else:
                        st.error(f"❌ Discrete adjoint solve failed: {result.get('error', 'Unknown error')}")
        
        elif step_choice == "Run deformation":
            if st.button("Run mesh deformation", use_container_width=True, key="btn_run_deformation"):
                deform_cfg = WORK_DIR / "deform_config.cfg"
                sensitivity_file = WORK_DIR / "surface_discrete_adjoint.csv"
                
                # Check prerequisites
                if not deform_cfg.exists():
                    st.error("❌ deform_config.cfg not found. Generate configs first.")
                elif not sensitivity_file.exists():
                    st.error("❌ surface_discrete_adjoint.csv not found. Run adjoint solver first.")
                else:
                    with st.spinner("Running mesh deformation..."):
                        result = run_su2_simulation("SU2_DEF", "deform_config.cfg", WORK_DIR)
                    
                    if result["status"] == "success":
                        st.success("✅ Mesh deformation completed successfully!")
                        # Check for deformed mesh
                        deformed_mesh = WORK_DIR / "mesh_deformed.su2"
                        if deformed_mesh.exists():
                            st.info(f"💾 Deformed mesh saved: {deformed_mesh.name}")
                    else:
                        st.error(f"❌ Mesh deformation failed: {result.get('error', 'Unknown error')}")
        
        # Show current workspace status
        st.subheader("Workspace Status")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.write("**Config Files:**")
            for cfg in ["primal_config.cfg", "continuous_adjoint_config.cfg", 
                        "discrete_adjoint_config.cfg", "deform_config.cfg"]:
                exists = (WORK_DIR / cfg).exists()
                st.write(f"{'✅' if exists else '❌'} {cfg}")
        
        with col2:
            st.write("**Input Files:**")
            mesh_exists = (WORK_DIR / mesh_filename).exists()
            solution_exists = (WORK_DIR / "solution_flow.dat").exists()
            st.write(f"{'✅' if mesh_exists else '❌'} {mesh_filename}")
            st.write(f"{'✅' if solution_exists else '❌'} solution_flow.dat")
        
        with col3:
            st.write("**Output Files:**")
            adj_solution_exists = (WORK_DIR / "surface_continuous_adjoint.csv").exists()
            surface_adj_exists = (WORK_DIR / "surface_discrete_adjoint.csv").exists()
            deformed_exists = (WORK_DIR / "surface_deformed.csv").exists()
            st.write(f"{'✅' if adj_solution_exists else '❌'} surface_continuous_adjoint.csv")
            st.write(f"{'✅' if surface_adj_exists else '❌'} surface_discrete_adjoint.csv")
            st.write(f"{'✅' if deformed_exists else '❌'} surface_deformed.csv")

                            