import pathlib
import os
import streamlit as st
import subprocess
from modules.mesh_generator import build_mesh_command 

WORK_DIR = pathlib.Path("cfd_workspace").absolute()

def generate_mesh_and_config_params():
    """
    Generate mesh and build configuration parameters.
    Returns dict with mesh_filename, su2_params, and full_mesh_path.
    """
    # Build mesh parameters
    params = {
        "geometry_type": "Single Airfoil",
        "mesh_topology": "Unstructured (Circle/Box)",
        "use_bl": True,
        "mesh_airfoil_flag": "--naca",
        "airfoil_param": st.session_state.mesh_params["airfoil_param"],
        "log_mesh_type": "Circle",
        "farfield_radius": st.session_state.mesh_params["farfield_radius"],
        "box_length": None,
        "box_height": None,
        "wake_elements": None,
        "first_layer": st.session_state.mesh_params["first_layer_height"],
        "growth_ratio": 1.2,
        "num_layers": 35,
        "airfoil_mesh_size": 0.005,
        "ext_mesh_size": 0.2,
        "height_elements": None,
        "main_airfoil_path": None,
        "flap_path": None,
        "flap_angle": None
    }
    
    # Update session state
    st.session_state.mesh_params.update(params)
    
    # Build mesh filename
    safe_name = st.session_state.mesh_params["airfoil_param"].replace(" ", "_").lower()
    mesh_filename = f"mesh_airfoil_{safe_name}.su2"
    
    # Generate mesh
    with st.status("Generating mesh...", expanded=True) as status:
        status.write("⚙️ Running gmshairfoil2d...")
        
        mesh_cmd = build_mesh_command(mesh_filename, **params)
        st.write("Command:", mesh_cmd)
        
        try:
            mesh_result = subprocess.run(
                mesh_cmd, 
                capture_output=True, 
                text=True, 
                check=True, 
                cwd=WORK_DIR
            )
            status.write("✅ Mesh generated successfully.")
        except subprocess.CalledProcessError as e:
            status.write(f"❌ Mesh generation failed: {e.stderr}")
            st.error(f"Mesh generation error: {e.stderr}")
            return None
    
    full_mesh_path = os.path.join(WORK_DIR, mesh_filename)
    
    # Build SU2 config parameters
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
    
    return {
        "mesh_filename": mesh_filename,
        "su2_params": su2_params,
        "full_mesh_path": full_mesh_path
    }
