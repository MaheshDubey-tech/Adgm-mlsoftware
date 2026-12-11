import plotly.graph_objects as go
import streamlit as st


def render_architecture_page() -> None:
    st.subheader("Conceptual System Visualization & Research Architecture")
    st.info(
        "Conceptual Engineering Scope: Illustrates ADGM Research Studio's computational research lifecycle "
        "(design, modeling, independent ML benchmarking, engineering verification, host feasibility, and V&V). "
        "Does not represent operational weapon systems, targeting, interception, or detonation logic."
    )

    view_mode = st.radio(
        "Visualization Mode",
        ["Interactive 3D Layered Research Stack", "2D Computational Pipeline Flow"],
        horizontal=True,
    )

    stages = [
        ("1. Research & Design", 0, 0, 0, "#A89F91", "Define objectives, governing equations & evidence criteria (Proposed)"),
        ("2. Computational Modelling", 1, 1.2, 1, "#8A8072", "Beam mechanics & 1D thermal PDE numerical solvers (Simulated)"),
        ("3. Independent ML Benchmarking", 2, 0.4, 2, "#57524A", "Benign UCI & calibration datasets with Sklearn/PyTorch (Measured)"),
        ("4. Engineering Verification", 3, 1.4, 3, "#3D3932", "Analytical vs numerical residuals, sensitivity & UQ (Simulated/Validated)"),
        ("5. Embedded Feasibility Assessment", 4, 0.2, 4, "#26231F", "Host CPU latency, P95, RSS memory & artifact footprint (Measured Host Proxy)"),
        ("6. Validation & Documentation", 5, 0.9, 5, "#111111", "SQLite audit trail, literature gap matrix, PDF & CSV exports"),
    ]

    if view_mode == "Interactive 3D Layered Research Stack":
        fig = go.Figure()

        # Connecting trajectory lines representing research workflow progression
        xs = [s[1] for s in stages]
        ys = [s[2] for s in stages]
        zs = [s[3] for s in stages]

        fig.add_trace(
            go.Scatter3d(
                x=xs,
                y=ys,
                z=zs,
                mode="lines+markers+text",
                text=[s[0] for s in stages],
                hovertext=[s[5] for s in stages],
                hoverinfo="text",
                textposition="top center",
                line=dict(color="#111111", width=4),
                marker=dict(
                    size=11,
                    color=[s[4] for s in stages],
                    line=dict(color="#FFFFFF", width=1.5),
                ),
                name="Research Lifecycle",
            )
        )

        # Add subtle horizontal reference planes for computational tiers
        for z_plane, plane_name in [(0, "Specification Tier"), (2.5, "Computation & Benchmarking Tier"), (5, "Validation & Reporting Tier")]:
            fig.add_trace(
                go.Surface(
                    x=[[0, 5], [0, 5]],
                    y=[[0, 2], [0, 2]],
                    z=[[z_plane, z_plane], [z_plane, z_plane]],
                    opacity=0.14,
                    showscale=False,
                    colorscale=[[0, "#EFECE4"], [1, "#D5CEC0"]],
                    name=plane_name,
                    hoverinfo="skip",
                )
            )

        fig.update_layout(
            title="ADGM Research Studio — 3D Conceptual Architecture Stack (Drag to Rotate)",
            template="plotly_white",
            paper_bgcolor="#FFFFFF",
            font=dict(color="#111111"),
            height=540,
            scene=dict(
                xaxis=dict(title="Stage Index", backgroundcolor="#FAF8F4", gridcolor="#DDD6C7"),
                yaxis=dict(title="Analytical <-> Empirical Axis", backgroundcolor="#FAF8F4", gridcolor="#DDD6C7"),
                zaxis=dict(title="Evidence Maturity Tier", backgroundcolor="#FAF8F4", gridcolor="#DDD6C7"),
            ),
            margin=dict(l=10, r=10, t=45, b=10),
        )
        st.plotly_chart(fig, width="stretch")
    else:
        fig2d = go.Figure()
        for name, x_pos, _, z_pos, color, desc in stages:
            fig2d.add_trace(
                go.Scatter(
                    x=[x_pos],
                    y=[z_pos % 2],
                    mode="markers+text",
                    text=[name],
                    hovertext=[desc],
                    textposition="top center",
                    marker=dict(size=22, color=color, line=dict(color="#111111", width=1.5)),
                    showlegend=False,
                )
            )
        fig2d.add_trace(
            go.Scatter(
                x=[s[1] for s in stages],
                y=[s[3] % 2 for s in stages],
                mode="lines",
                line=dict(color="#57524A", width=2, dash="dot"),
                showlegend=False,
            )
        )
        fig2d.update_layout(
            title="Modular Computational & Validation Pipeline",
            template="plotly_white",
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FAF8F4",
            font=dict(color="#111111"),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-0.6, 5.8]),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-0.6, 1.8]),
            height=380,
        )
        st.plotly_chart(fig2d, width="stretch")

    st.markdown("#### Architectural Pillars & Evidence Mapping")
    cols = st.columns(3)
    for idx, (name, _, _, _, color, desc) in enumerate(stages):
        with cols[idx % 3]:
            st.markdown(
                f'<div class="lab-card" style="border-left:4px solid #111111;">'
                f'<div style="font-weight:600;color:#111111;font-size:0.92rem;">{name}</div>'
                f'<div style="color:#4A463F;font-size:0.81rem;margin-top:4px;">{desc}</div>'
                f"</div>",
                unsafe_allow_html=True,
            )
