import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np

st.subheader("Mesh Deformation Analysis")

original_file = "/home/daher/streamlit_su2/su2_code/cfd_workspace/surface_flow.csv"
deformed_file = "/home/daher/streamlit_su2/su2_code/cfd_workspace/surface_deformed.csv"

# Hicks-Henne DV locations, split by surface
# Surface 0 = upper, Surface 1 = lower (from DEFINITION_DV)
dv_upper = [0.05, 0.10, 0.15, 0.20]  # Add any others you have on surface 0
dv_lower = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95]

try:
    # Load both files
    df_orig = pd.read_csv(original_file, comment='#')
    df_orig.columns = df_orig.columns.str.strip('"').str.strip()
    
    df_def = pd.read_csv(deformed_file, comment='#')
    df_def.columns = df_def.columns.str.strip('"').str.strip()
    
    # Match points by PointID
    df_merged = df_orig.merge(df_def, on='PointID', suffixes=('_orig', '_def'))
    
    # Calculate deformation components
    df_merged['dx'] = df_merged['x_def'] - df_merged['x_orig']
    df_merged['dy'] = df_merged['y_def'] - df_merged['y_orig']
    df_merged['deform_mag'] = np.sqrt(df_merged['dx']**2 + df_merged['dy']**2)
    
    # Separate upper and lower surfaces (using original y coordinate)
    df_upper = df_merged[df_merged['y_orig'] >= -1e-6].sort_values('x_orig')
    df_lower = df_merged[df_merged['y_orig'] < -1e-6].sort_values('x_orig')
    
    # Filter out singular points (trailing edge, leading edge corners)
    df_upper = df_upper[(df_upper['x_orig'] < 0.99) & (df_upper['x_orig'] > 0.01)]
    df_lower = df_lower[(df_lower['x_orig'] < 0.99) & (df_lower['x_orig'] > 0.01)]
    
    # === PLOT 1: Shape Overlay ===
    st.write("**Original vs Deformed Airfoil Shape**")
    
    fig_shape = go.Figure()
    
    # Original shape (closed loop: upper forward, then lower backward)
    x_orig_loop = pd.concat([df_upper['x_orig'], df_lower.iloc[::-1]['x_orig']])
    y_orig_loop = pd.concat([df_upper['y_orig'], df_lower.iloc[::-1]['y_orig']])
    fig_shape.add_trace(go.Scatter(
        x=x_orig_loop, y=y_orig_loop,
        mode='lines', name='Original',
        line=dict(color='blue', width=2),
        fill='tonexty', fillcolor='rgba(0, 0, 255, 0.05)'
    ))
    
    # Deformed shape
    x_def_loop = pd.concat([df_upper['x_def'], df_lower.iloc[::-1]['x_def']])
    y_def_loop = pd.concat([df_upper['y_def'], df_lower.iloc[::-1]['y_def']])
    fig_shape.add_trace(go.Scatter(
        x=x_def_loop, y=y_def_loop,
        mode='lines', name='Deformed',
        line=dict(color='red', width=2, dash='dash')
    ))
    
    # Annotate upper-surface DVs (green)
    for i, loc in enumerate(dv_upper):
        fig_shape.add_vline(x=loc, line_dash="dot", line_color="green",
                           opacity=0.6, annotation_text=f"U{i+1}",
                           annotation_position="top")
    
    # Annotate lower-surface DVs (orange)
    for i, loc in enumerate(dv_lower):
        fig_shape.add_vline(x=loc, line_dash="dot", line_color="orange",
                           opacity=0.6, annotation_text=f"L{i+1}",
                           annotation_position="bottom")
    
    fig_shape.update_layout(
        title="Airfoil Shape: Original (blue) vs Deformed (red dashed)",
        xaxis_title="x/c",
        yaxis_title="y/c",
        height=500,
        showlegend=True,
        yaxis=dict(scaleanchor="x", scaleratio=1),  # Equal aspect ratio
        hovermode='x unified'
    )
    
    st.plotly_chart(fig_shape, width='content')
    
    # === PLOT 2: Deformation Components ===
    st.write("**Deformation Components vs x/c**")
    
    fig_def = make_subplots(rows=2, cols=1,
                           subplot_titles=("Normal Deformation (dy)", "Tangential Deformation (dx)"),
                           shared_xaxes=True, vertical_spacing=0.1)
    
    # Upper surface dy
    fig_def.add_trace(go.Scatter(
        x=df_upper['x_orig'], y=df_upper['dy'],
        mode='lines+markers', name='Upper dy',
        line=dict(color='red', width=2), marker=dict(size=3)
    ), row=1, col=1)
    
    # Lower surface dy
    fig_def.add_trace(go.Scatter(
        x=df_lower['x_orig'], y=df_lower['dy'],
        mode='lines+markers', name='Lower dy',
        line=dict(color='blue', width=2), marker=dict(size=3)
    ), row=1, col=1)
    
    # Upper surface dx
    fig_def.add_trace(go.Scatter(
        x=df_upper['x_orig'], y=df_upper['dx'],
        mode='lines+markers', name='Upper dx',
        line=dict(color='red', width=2), marker=dict(size=3), showlegend=False
    ), row=2, col=1)
    
    # Lower surface dx
    fig_def.add_trace(go.Scatter(
        x=df_lower['x_orig'], y=df_lower['dx'],
        mode='lines+markers', name='Lower dx',
        line=dict(color='blue', width=2), marker=dict(size=3), showlegend=False
    ), row=2, col=1)
    
    # Mark DV locations on both subplots
    for loc in dv_upper:
        fig_def.add_vline(x=loc, line_dash="dot", line_color="green", opacity=0.5, row=1, col=1)
        fig_def.add_vline(x=loc, line_dash="dot", line_color="green", opacity=0.5, row=2, col=1)
    for loc in dv_lower:
        fig_def.add_vline(x=loc, line_dash="dot", line_color="orange", opacity=0.5, row=1, col=1)
        fig_def.add_vline(x=loc, line_dash="dot", line_color="orange", opacity=0.5, row=2, col=1)
    
    fig_def.update_layout(height=600, showlegend=True, hovermode='x unified')
    fig_def.update_xaxes(title_text="x/c", row=2, col=1)
    fig_def.update_yaxes(title_text="dy (normal deformation)", row=1, col=1)
    fig_def.update_yaxes(title_text="dx (tangential deformation)", row=2, col=1)
    
    st.plotly_chart(fig_def, width='content')
    
    # === Statistics ===
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Max |dy|", f"{df_merged['dy'].abs().max():.2e}")
    with col2:
        st.metric("Max |dx|", f"{df_merged['dx'].abs().max():.2e}")
    with col3:
        st.metric("Max Deformation", f"{df_merged['deform_mag'].max():.2e}")
    with col4:
        st.metric("Mean Deformation", f"{df_merged['deform_mag'].mean():.2e}")
    
    # Summary of DVs
    st.write("**Design Variables (Hicks-Henne Bumps):**")
    dv_col1, dv_col2 = st.columns(2)
    with dv_col1:
        st.write(f"🟢 **Upper surface ({len(dv_upper)} DVs):**")
        for loc in dv_upper:
            st.write(f"  - x/c = {loc:.2f}")
    with dv_col2:
        st.write(f"🟠 **Lower surface ({len(dv_lower)} DVs):**")
        for loc in dv_lower:
            st.write(f"  - x/c = {loc:.2f}")
    
    st.info("💡 **Green dotted lines** = upper-surface Hicks-Henne DVs (U1, U2, ...). "
            "**Orange dotted lines** = lower-surface DVs (L1, L2, ...). "
            "Each DV creates a localized bump in the deformation at that x/c location.")
    
except FileNotFoundError as e:
    st.error(f"File not found: {e}")
    st.info("Make sure you've run both the primal (for surface_flow.csv) and the deformation (for surface_deformed.csv)")
except Exception as e:
    st.error(f"Error processing files: {e}")
    import traceback
    st.code(traceback.format_exc())