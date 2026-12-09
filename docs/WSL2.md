
```markdown
# SU2 CFD Dashboard — Installation Guide

## 1. Introduction
   - Why WSL2 over Windows/MSVC
   - What this guide covers

## 2. Setting up the WSL2 Environment
   - Installing on a non-C: drive
   - Fixing the default user
   - Verifying the installation

## 3. Python and Streamlit Setup
   - Installing Python 3.10+
   - Creating a virtual environment
   - Installing Streamlit and dependencies
   - Testing with `streamlit hello`
   - VS Code integration (`code .` and `explorer.exe .`)

## 4. Compiling SU2 from Source
   - Installing build dependencies (meson, ninja, gcc, g++)
   - Installing MPI (OpenMPI)
   - Installing SWIG and other SU2 prerequisites
   - Cloning the SU2 repository
   - Configuring the build with meson
   - Enabling AD support
   - Compiling and installing
   - Verifying with `SU2_CFD --version`

## 5. Testing the Installation
   - Running the NACA 0012 tutorial case
   - Verifying MPI works (`mpirun -np 4 SU2_CFD ...`)
   - Verifying AD works (discrete adjoint test case)

## 6. Installing the Dashboard
   - Cloning the repository
   - Setting up the workspace directory
   - Running the launch script
   - First run walkthrough

## 7. Troubleshooting
   - Common errors and fixes
   - WSL2 memory limits (.wslconfig)
   - MPI errors
   - Permission issues

## 4 Compiling SU2 from Source

4.1 Prerequisites
First, update your system and install the core build tools:

sudo apt update
sudo apt upgrade -y

# Essential build tools
sudo apt install -y build-essential gcc g++ gfortran make cmake

# Version control
sudo apt install -y git

# Math libraries
sudo apt install -y libblas-dev liblapack-dev

4.2 Python Environment for Build Tools
SU2 uses Meson as its build system, which requires Python packages:

# Ensure you have Python 3.10+ (Ubuntu 22.04+ has this by default)
python3 --version

# Install pip if not present
sudo apt install -y python3-pip python3-venv

# Install Meson and Ninja (build system)
pip3 install --user meson ninja

# Add to PATH (add this to ~/.bashrc)
echo 'export PATH=$HOME/.local/bin:$PATH' >> ~/.bashrc
source ~/.bashrc

# Verify installation
meson --version
ninja --version