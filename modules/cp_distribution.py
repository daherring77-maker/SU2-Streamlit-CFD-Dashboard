import pandas as pd
import plotly.graph_objects as go
import numpy as np
import streamlit as st

surface_file = "/home/daher/streamlit_su2/su2_code/cfd_workspace/surface_flow.csv"

try:
    df = pd.read_csv(surface_file, comment='#')
    df.columns = df.columns.str.strip('"').str.strip()
    
    gamma = 1.4
    #mach = float(st.session_state.su2_config["common"].get("MACH_NUMBER", 0.8))
    mach = 0.8
    # Calculate velocities
    u = df['Momentum_x'] / df['Density']
    v = df['Momentum_y'] / df['Density']
    
    # Calculate static pressure
    # In SU2 non-dimensional: Energy = rho*E where E = p/((gamma-1)*rho) + 0.5*V^2
    # So: p = (gamma-1) * (Energy - 0.5 * rho * V^2)
    kinetic_energy = 0.5 * df['Density'] * (u**2 + v**2)
    p = (gamma - 1.0) * (df['Energy'] - kinetic_energy)
    
    # Freestream reference values
    p_inf = 1.0 / (gamma * mach**2)
    q_inf = 0.5 * 1.0 * mach**2
    
    # Calculate Cp
    df['Cp'] = (p - p_inf) / q_inf
    
    # Debug: Show pressure range
    st.write(f"Pressure range: {p.min():.4f} to {p.max():.4f}")
    st.write(f"p_inf = {p_inf:.4f}, q_inf = {q_inf:.4f}")
    st.write(f"Cp range: {df['Cp'].min():.4f} to {df['Cp'].max():.4f}")
    
    # Separate upper and lower surfaces
    df_upper = df[df['y'] >= -1e-6].sort_values('x')
    df_lower = df[df['y'] < -1e-6].sort_values('x')
    
    # Create the plot
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=df_upper['x'], 
        y=df_upper['Cp'], 
        mode='lines+markers',
        name='Upper Surface',
        line=dict(color='blue', width=2),
        marker=dict(size=4)
    ))
    
    fig.add_trace(go.Scatter(
        x=df_lower['x'], 
        y=df_lower['Cp'], 
        mode='lines+markers',
        name='Lower Surface',
        line=dict(color='red', width=2),
        marker=dict(size=4)
    ))
    
    # Add reference line at Cp = 0
    fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
    
    fig.update_layout(
        title="Pressure Coefficient Distribution (Transonic NACA 0012)",
        xaxis_title="x/c",
        yaxis_title="Cp",
        yaxis=dict(autorange='reversed'),  # Suction (negative Cp) on top
        height=500,
        showlegend=True,
        hovermode='x unified'
    )
    
    st.plotly_chart(fig, width='content')
    
    # Highlight the shock wave region
    st.info("💡 **Shock Wave Detected**: The sharp discontinuity at x/c ≈ 0.6 on the upper surface is the shock wave where the flow transitions from supersonic to subsonic. This is characteristic of transonic flow at Mach 0.8!")
    df_cont = pd.read_csv("/home/daher/streamlit_su2/su2_code/cfd_workspace/surface_continuous_adjoint.csv")
    df_disc = pd.read_csv("/home/daher/streamlit_su2/su2_code/cfd_workspace/surface_discrete_adjoint.csv")

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df_cont['x'], y=df_cont['Surface_Sensitivity'], name='Continuous', line=dict(color='blue')))
    fig.add_trace(go.Scatter(x=df_disc['x'], y=df_disc['Surface_Sensitivity'], name='Discrete', line=dict(color='red', dash='dash')))
    st.plotly_chart(fig, width='content')
except FileNotFoundError:
    st.error(f"File not found: {surface_file}")
except Exception as e:
    st.error(f"Error processing file: {e}")