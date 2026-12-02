import numpy as np
import plotly.graph_objects as go

from .metrics import nearest_edges, occupancy

PALETTE = {"A": "#65e6a4", "B": "#74b4ff", "Unknown": "#eec36a"}


def spatial(rows, bounds, unit, heat=False, frame=None):
    fig = go.Figure()
    if heat:
        grid = occupancy(rows, bounds)
        fig.add_heatmap(
            z=grid,
            x=(np.arange(grid.shape[1]) + 0.5) * bounds[0] / grid.shape[1],
            y=(np.arange(grid.shape[0]) + 0.5) * bounds[1] / grid.shape[0],
            colorscale="Viridis",
            colorbar_title="Share",
            hovertemplate="x %{x:.2f} · y %{y:.2f}<br>Share %{z:.1%}<extra></extra>",
        )
    elif frame is not None:
        visible = rows[rows.frame_id.eq(frame)]
        xs, ys = [], []
        for a, b in nearest_edges(visible):
            xs.extend([a[0], b[0], None])
            ys.extend([a[1], b[1], None])
        if xs:
            fig.add_scatter(
                x=xs,
                y=ys,
                mode="lines",
                name="Nearest displayed person",
                line=dict(color="#9cb6ab", width=1, dash="dot"),
            )
        for team, g in visible.groupby("team_id"):
            fig.add_scatter(
                x=g.x,
                y=g.y,
                text=g.track_id,
                mode="markers+text",
                textposition="top center",
                name=team,
                marker=dict(size=11, color=PALETTE[team]),
            )
            if team != "Unknown":
                fig.add_scatter(
                    x=[g.x.mean()],
                    y=[g.y.mean()],
                    mode="markers",
                    name=team + " centroid",
                    marker=dict(symbol="x", size=14, color=PALETTE[team]),
                )
    else:
        for (seg, tid), g in rows.groupby(["segment_id", "track_id"]):
            x = []
            y = []
            for _, run in g.groupby("run", sort=False):
                x.extend([*run.x, None])
                y.extend([*run.y, None])
            fig.add_scatter(
                x=x, y=y, mode="lines+markers", marker_size=3, name=f"S{seg} · #{tid}"
            )
    fig.update_layout(
        height=400,
        margin=dict(l=15, r=15, t=18, b=10),
        paper_bgcolor="#101d1c",
        plot_bgcolor="#102d27",
        legend=dict(orientation="h"),
        xaxis=dict(
            title=f"Longitudinal ({unit})" if unit != "px" else "Image x (px)",
            range=[0, bounds[0]],
        ),
        yaxis=dict(
            title=f"Lateral ({unit})" if unit != "px" else "Image y (px)",
            range=[bounds[1], 0],
        ),
    )
    return fig
