import streamlit as st

# ----------------------------
# Main App
# ----------------------------
pages = {
        "SU2 Code - Using gmshairfoil2d": [
           st.Page("pages/adjoint_solver.py", title="Adjoint Solver", icon="📊"),
           st.Page("pages/surface_csv.py", title="Pressure Coefficient Distribution", icon="📊"),
           st.Page("pages/deform_analysis.py", title="Mesh Deformation Analysis", icon="📊")
           
        ],
        
        }
       
pg = st.navigation(pages)
pg.run()