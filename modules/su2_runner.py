"""
su2_runner.py
Shared SU2 execution logic.
"""
import subprocess
from pathlib import Path
import psutil


def is_su2_running():
    """Check if any SU2 process is currently running."""
    for proc in psutil.process_iter(['name', 'cmdline']):
        try:
            if proc.info['name'] and 'SU2' in proc.info['name'].upper():
                return True
            if proc.info['cmdline'] and any('SU2_CFD' in arg for arg in proc.info['cmdline']):
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
    return False


def run_su2_simulation(su2_run, config_filename, workspace_dir, use_mpi=True, num_cores=4):
    """
    Runs SU2 simulation from the workspace directory.

    Args:
            config_file: Name of the config file (e.g., "primal_config.cfg")
            work_dir: Working directory where the config file is located
            use_mpi: Whether to use MPI (default: True)
            num_cores: Number of MPI processes (default: 4)

    Returns:
        dict: Result dictionary with status, log, and error info
    """
    
    if is_su2_running():
        raise Exception("Another SU2 simulation is already running")
        
    try: 
    # Full path to SU2_CFD
        su2_cfd = "/home/daher/su2_install/bin/"+su2_run
        
        # Build the command
        if use_mpi:
            cmd = ["mpirun", "-np", str(num_cores), su2_cfd, config_filename]
        else:
            cmd = [su2_cfd, config_filename]
        result = subprocess.run(
            cmd,
            cwd=workspace_dir,
            capture_output=True,
            text=True
        )
        

        # Write log file
        log_path = Path(workspace_dir) / f"{Path(config_filename).stem}.log"
        log_path.write_text(result.stdout + "\n" + result.stderr)

        if result.returncode == 0:
            return {
                "status": "success",
                "log_path": str(log_path),
            }
        else:
            return {
                "status": "failed",
                "log_path": str(log_path),
                "error": result.stderr[-500:] if result.stderr else "Unknown error",
            }

    except FileNotFoundError:
        return {
            "status": "failed",
            "error": "SU2_CFD not found. Check your SU2 installation.",
        }

    except Exception as e:
        return {
            "status": "failed",
            "error": str(e),
        }
