# What It Does
Turns SU2's powerful but command-line-only CFD solvers into an intuitive web-based application. Design airfoils, run simulations, analyze sensitivities, and deform meshes — all from your browser.
![Shock_Wave](images/mach0.8_Pressure.png)
Plot of pressure distribution from flow.vtu file using Paraview
# Core Capabilities
## Four Solver Modes, One Interface
- Direct (Primal): Solve transonic flow around airfoils with RANS/SA turbulence modeling
-Continuous Adjoint: Compute shape sensitivities via PDE-based adjoint equations
- Discrete Adjoint: Compute shape sensitivities via exact linearization (faster convergence, higher accuracy)
- Mesh Deformation: Apply Hicks-Henne bump functions for smooth, manufacturable shape changes
## Two Execution Modes
- Full Workflow: One-click execution of the entire pipeline (mesh → primal → adjoint → deform)
- Step-by-Step: Run individual stages independently, inspect intermediate results, and iterate without re-running expensive solves
## Intuitive Parameter Control
All solver parameters are managed through Streamlit forms — grouped, validated, and applied in batches to prevent partial updates and UI flicker. Three dedicated tabs organize the workflow:
- Common Parameters: Mach number, angle of attack, Reynolds number, CFL, iteration count, convergence criteria
- Adjoint Configuration: Objective function (DRAG, LIFT, etc.), adjoint-specific settings
- Deformation Setup: Design variable kind, markers, and Hicks-Henne bump locations
##Smart Mesh Defaults
The dashboard ships with sensible presets for the most common use case:
- Circular farfield mesh (unstructured, O-grid topology)
- Single airfoil geometry (no multi-element flaps)
- Boundary layer resolution enabled by default (RANS/SA)
- 2D analysis only — focused, fast, and pedagogically clear
These defaults mean new users can run a complete transonic optimization in minutes without touching mesh generation settings. Advanced users can still customize everything through the forms
## Real-Time Visualization
- Pressure coefficient (Cp) distributions with automatic shock wave detection
- Adjoint sensitivity fields showing exactly where shape changes impact performance
- Deformation analysis comparing original and modified geometries
- Convergence history plots tracking residual evolution
# Why WSL2?
## The Performance Advantage
Running SU2 natively in WSL2 unlocks capabilities Windows can't match:
- MPI Parallelization: Leverage all CPU cores (tested with 4-core systems) for dramatic speedup
- Memory Efficiency: Full adjoint solves run smoothly with 16GB RAM
- Compiler Compatibility: Native GCC toolchain for optimal SU2 compilation
- Build System: Meson-based compilation with full AD (Automatic Differentiation) support
## Discrete vs Continuous Adjoint
![Surface Sensitivities](images/surface-sensitivity-distr2.png) 
<img width="837" height="146" alt="image" src="https://github.com/user-attachments/assets/8cff7028-2413-457d-ac6c-72d7f868e753" />

Bottom line: Discrete adjoint converges faster and more accurately for RANS problems, making it the preferred choice for optimization workflows.
# Physics Validation
![Shock_Wave](images/pressure-coeff-distr.png) 
lThe dashboard doesn't just run solvers — it validates results. When optimizing a transonic NACA 0012 at Mach 0.8:
- Cp plots automatically detect the shock wave at x/c ≈ 0.5
- Adjoint sensitivity fields show peak values exactly at the shock location
- This confirms the solver is correctly identifying where shape changes most impact drag
This is textbook-perfect behaviour — the kind of validation that typically requires weeks of manual post-processing.
# Optimization Loop (Coming Soon)
The current dashboard provides all the building blocks for shape optimization. The next major enhancement will automate the iterative optimization loop that transforms this from an analysis tool into a true design system.
-How It Works
# The Four-Step Cycle
- SU2_CFD (Primal Solve): Compute flow field and objective function (drag, lift, etc.) on the current mesh
- #SU2_CFD_AD (Adjoint Solve): Compute shape sensitivities — how much the objective changes if each mesh point moves
- SU2_DOT (Gradient Projection): Project the mesh sensitivities onto the design variables (Hicks-Henne bump amplitudes), computing the optimization gradient
- SU2_DEF (Mesh Deformation): Move the mesh in the direction that reduces the objective, using the design variable updates from SU2_DOT
The deformed mesh becomes the starting point for the next iteration, and the loop continues until the objective function stops improving.
# What This Enables
Automated drag reduction: Minimize wave drag by weakening or relocating shock waves
Lift-constrained optimization: Reduce drag while maintaining required lift
Multi-point design: Optimize performance across multiple flight conditions
Real-time progress tracking: Watch the airfoil evolve iteration by iteration with live Cp plots and deformation visualizations
Implementation Status
# Currently available:
- ✅ All four solvers (SU2_CFD, SU2_CFD_AD, SU2_DOT, SU2_DEF)
- ✅ Individual execution and result inspection
- ✅ Sensitivity visualization and deformation analysis
# Documentation Suite
- WSL2 Setup Guide: Complete walkthrough for installing WSL2 on non-C: drives
- Python/Streamlit Environment: Step-by-step virtual environment setup
- SU2 Compilation: Meson, Ninja + GCC build instructions with MPI and AD support
# Coming soon:
- 🔄 Automated iteration loop with convergence monitoring
- 🔄 Design variable update strategies (steepest descent, L-BFGS)
- 🔄 Constraint handling (lift, moment, thickness)
- 🔄 Iteration history plots showing objective evolution
- 🔄 Side-by-side comparison of airfoil shapes across iterations
# Advanced Features
- Gradient-based optimization loop (automated shape improvement)
- Multi-objective optimization (drag minimization with lift constraints)
- 3D mesh support
- Cloud deployment via Streamlit Cloud
# Technical Stack
- Backend: SU2 v8.5 (RANS/SA, continuous & discrete adjoint, mesh deformation)
- Frontend: Streamlit (Python web framework)
- Visualization: Plotly (interactive charts)
- Parallelization: OpenMPI
- Build System: Meson + GCC
Getting Started
# Clone the repository
git clone https://github.com/yourusername/su2-streamlit-cfd.git
cd su2-streamlit-cfd

# Run the setup script (installs dependencies)
./scripts/setup.sh

# Launch the dashboard
./scripts/launch_su2.bat  # Windows

The app opens in your browser at http://localhost:8501. Select your airfoil, set flow conditions, and click "Run Full Workflow" — that's it.
Built for engineers who want professional CFD capabilities without the complexity.

# A Note on the Development Process
This project was built using a collaborative human-AI workflow. While the domain expertise, physics validation, and architectural decisions were driven entirely by the author, the AI assistant (Qwen) acted as an invaluable pair-programmer throughout the development cycle. Qwen provided critical guidance on Streamlit orchestration strategies, helped refactor complex SU2 configuration generators, and assisted in troubleshooting intricate WSL2, MPI, and Automatic Differentiation (AD) compilation issues. This hybrid approach significantly accelerated the development timeline, proving that combining deep engineering intuition with modern AI assistance is a highly effective way to build robust computational tools.
