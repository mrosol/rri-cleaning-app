"""Plotly figure builders for the RR-interval analysis app."""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from rri_processing import AMP_COL, ECG_COL, RPEAKS_COL, TIME_COL, rri_series


def _x_values(df, x_mode):
    return df.index.to_numpy() if x_mode == "Samples" else df[TIME_COL].to_numpy()


def build_signals_figure(df, x_mode, height_per_row: int = 280):
    """Amplitude / ECG (+R-peaks) / RR-interval time series, sharing one x-axis."""
    x = _x_values(df, x_mode)
    x_title = "Sample" if x_mode == "Samples" else "Time [s]"

    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.06)

    fig.add_trace(
        go.Scatter(x=x, y=df[AMP_COL], mode="lines", name="IP amplitude (filtered)", line=dict(color="orange")),
        row=1, col=1,
    )
    fig.update_yaxes(title_text="IP amplitude", row=1, col=1)

    fig.add_trace(
        go.Scatter(x=x, y=df[ECG_COL], mode="lines", name="ECG (filtered)", line=dict(color="red")),
        row=2, col=1,
    )
    peak_mask = df[RPEAKS_COL] == 1
    fig.add_trace(
        go.Scatter(
            x=x[peak_mask.to_numpy()], y=df.loc[peak_mask, ECG_COL],
            mode="markers", name="R-peaks", marker=dict(color="black", size=7),
        ),
        row=2, col=1,
    )
    fig.update_yaxes(title_text="ECG [mV]", row=2, col=1)

    rri_idx, rri_vals, rri_outlier = rri_series(df)
    if len(rri_idx):
        rri_x = x[rri_idx] if x_mode == "Samples" else df.loc[rri_idx, TIME_COL].to_numpy()
        normal = ~rri_outlier
        fig.add_trace(
            go.Scatter(
                x=rri_x, y=rri_vals, mode="lines", name="RR-interval",
                line=dict(color="royalblue"),
            ),
            row=3, col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=rri_x[normal], y=rri_vals[normal], mode="markers", name="RRi",
                marker=dict(color="royalblue", size=6), showlegend=False,
            ),
            row=3, col=1,
        )
        if rri_outlier.any():
            fig.add_trace(
                go.Scatter(
                    x=rri_x[rri_outlier], y=rri_vals[rri_outlier], mode="markers", name="RRi outlier",
                    marker=dict(color="crimson", size=9, symbol="x"),
                ),
                row=3, col=1,
            )
    fig.update_yaxes(title_text="RR-interval [s]", row=3, col=1)
    fig.update_xaxes(title_text=x_title, row=3, col=1)

    fig.update_layout(
        height=height_per_row * 3,
        margin=dict(l=50, r=50, t=30, b=50),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def build_poincare_figure(df, height: int = 500):
    """RRi(t) vs RRi(t+1). A pair is marked as an outlier point if either of
    the two RR-intervals forming it was flagged.
    """
    _, rri_vals, rri_outlier = rri_series(df)
    fig = go.Figure()
    if len(rri_vals) < 2:
        fig.update_layout(
            height=height,
            annotations=[dict(text="Not enough RR-intervals for a Poincare plot", showarrow=False)],
        )
        return fig

    x = rri_vals[:-1]
    y = rri_vals[1:]
    pair_outlier = rri_outlier[:-1] | rri_outlier[1:]
    normal = ~pair_outlier

    fig.add_trace(
        go.Scatter(x=x[normal], y=y[normal], mode="markers", name="RRi pairs", marker=dict(color="royalblue", size=7)),
    )
    if pair_outlier.any():
        fig.add_trace(
            go.Scatter(
                x=x[pair_outlier], y=y[pair_outlier], mode="markers", name="involves an outlier",
                marker=dict(color="crimson", size=9, symbol="x"),
            ),
        )

    lo = float(np.nanmin(rri_vals))
    hi = float(np.nanmax(rri_vals))
    pad = (hi - lo) * 0.05 or 0.05
    fig.add_trace(
        go.Scatter(
            x=[lo - pad, hi + pad], y=[lo - pad, hi + pad], mode="lines", name="identity",
            line=dict(color="gray", dash="dash"), showlegend=False,
        ),
    )

    fig.update_xaxes(title_text="RRi(t) [s]", range=[lo - pad, hi + pad])
    fig.update_yaxes(title_text="RRi(t+1) [s]", range=[lo - pad, hi + pad], scaleanchor="x", scaleratio=1)
    fig.update_layout(height=height, margin=dict(l=50, r=50, t=30, b=50))
    return fig
