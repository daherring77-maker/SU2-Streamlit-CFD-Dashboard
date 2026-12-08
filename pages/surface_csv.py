import streamlit as st
import pandas as pd
import plotly.graph_objects as go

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
    st.info("💡 **Shock Wave Detected**: The sharp discontinuity at x/c ≈ 0.5 on the upper surface is the shock wave where the flow transitions from supersonic to subsonic. This is characteristic of transonic flow at Mach 0.8!")
    #df_cont = pd.read_csv("/home/daher/streamlit_su2/su2_code/cfd_workspace/surface_continuous_adjoint.csv")
    ##df_disc = pd.read_csv("/home/daher/streamlit_su2/su2_code/cfd_workspace/surface_discrete_adjoint.csv")
except FileNotFoundError:
    st.error(f"File not found: {surface_file}")
except Exception as e:
    st.error(f"Error processing file: {e}")
surface_file = "/home/daher/streamlit_su2/su2_code/cfd_workspace/surface_discrete_adjoint.csv"

try:
    df = pd.read_csv(surface_file, comment='#')
    df.columns = df.columns.str.strip('"').str.strip()
    
    # Identify singular points (SU2 outputs these separately)
    # Trailing edge: x ≈ 1.0
    # Leading edge corner points: very close to x=0 but not exactly 0
    singular_mask = (df['x'] > 0.99) | ((df['x'] < 0.1) & (df['x'] > 0.01))
    singular_points = df[singular_mask]
    regular_points = df[~singular_mask]
    
    st.write(f"📊 Found {len(singular_points)} singular points (leading/trailing edge)")
    st.write(f"📊 Found {len(regular_points)} regular surface points")
    
    # Calculate sensitivity magnitude
    #if 'Sensitivity_x' in df.columns and 'Sensitivity_y' in df.columns:
    #    df['Sensitivity_Magnitude'] = (df['Sensitivity_x']**2 + df['Sensitivity_y']**2)**0.5
    #    sens_col = 'Sensitivity_Magnitude'
    #    sens_label = 'Sensitivity Magnitude'
    if 'Surface_Sensitivity' in df.columns:
        sens_col = 'Surface_Sensitivity'
        sens_label = 'Surface Sensitivity'
    else:
        st.error("Could not find sensitivity data in file")
        st.stop()
    
    # Separate upper and lower surfaces (excluding singular points for clean plot)
    df_upper = regular_points[regular_points['y'] >= -1e-6].sort_values('x')
    df_lower = regular_points[regular_points['y'] < -1e-6].sort_values('x')
    
    # Create the plot
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=df_upper['x'], 
        y=df_upper[sens_col], 
        mode='lines+markers',
        name='Upper Surface',
        line=dict(color='blue', width=2),
        marker=dict(size=4)
    ))
    
    fig.add_trace(go.Scatter(
        x=df_lower['x'], 
        y=df_lower[sens_col], 
        mode='lines+markers',
        name='Lower Surface',
        line=dict(color='red', width=2),
        marker=dict(size=4)
    ))
    
    # Optionally show singular points as special markers
    if len(singular_points) > 0:
        fig.add_trace(go.Scatter(
            x=singular_points['x'],
            y=singular_points[sens_col],
            mode='markers',
            name='Singular Points (LE/TE)',
            marker=dict(color='black', size=10, symbol='star'),
            showlegend=True
        ))
    
    fig.update_layout(
        title="Surface Sensitivity Distribution (Discrete Adjoint)",
        xaxis_title="x/c",
        yaxis_title=sens_label,
        height=500,
        showlegend=True,
        hovermode='x unified'
    )
    
    st.plotly_chart(fig, width='content')

    # Show the singular points in a table
    if len(singular_points) > 0:
        st.write("**Singular Points (Leading Edge / Trailing Edge):**")
        st.dataframe(singular_points[['x', 'y', sens_col]].sort_values('x'))
except FileNotFoundError:
    st.error(f"File not found: {surface_file}")
except Exception as e:
    st.error(f"Error processing file: {e}")

try:    
    df_cont = pd.read_csv("/home/daher/streamlit_su2/su2_code/cfd_workspace/surface_continuous_adjoint.csv")
    df_disc = pd.read_csv("/home/daher/streamlit_su2/su2_code/cfd_workspace/surface_discrete_adjoint.csv")
    
    singular_mask_cont = (df_cont['x'] > 0.99) | ((df_cont['x'] < 0.1) & (df_cont['x'] > 0.01))
    df_cont_reg = df_cont[~singular_mask_cont]
    singular_mask_disc = (df_disc['x'] > 0.99) | ((df_disc['x'] < 0.1) & (df_disc['x'] > 0.01))
    df_disk_reg = df_disc[~singular_mask_disc]
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df_cont['x'], y=df_cont['Surface_Sensitivity'], name='Continuous', line=dict(color='red', dash='dash')))
    fig.add_trace(go.Scatter(x=df_disk_reg['x'], y=df_disk_reg['Surface_Sensitivity'], name='Discrete', line=dict(color='blue')))
    #st.plotly_chart(fig, width='content')

    fig.update_layout(
        title="Surface Sensitivity Distributions (Continuous vs Discrete Adjoint)",
        xaxis_title="x/c",
        yaxis_title="Surface Sensitivity",
        height=500,
        showlegend=True,
        hovermode='x unified'
    )
    st.plotly_chart(fig, width='content')

except FileNotFoundError:
    st.error(f"File not found: {surface_file}")
except Exception as e:
    st.error(f"Error processing file: {e}")