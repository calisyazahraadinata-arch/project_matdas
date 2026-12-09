import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BLUE = "#2563EB"
RED = "#E11D48"
GREEN = "#059669"


def _apply_clean_style(fig, title, uirevision):
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color="#0F172A"), x=0.01),
        template="plotly_white",
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#0F172A", bordercolor="#1E293B", font=dict(color="#F8FAFC", size=12)),
        font=dict(family="Plus Jakarta Sans, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif", color="#475569", size=12),
        margin=dict(l=16, r=16, t=52, b=18),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        uirevision=uirevision,
    )
    fig.update_xaxes(showgrid=True, gridcolor="#F1F5F9", zeroline=False, showline=True, linecolor="#E2E8F0")
    fig.update_yaxes(showgrid=True, gridcolor="#F1F5F9", zeroline=False, showline=False)


def _padded_range(series, min_pad=1.0):
    valid = series.dropna()
    if valid.empty:
        return None
    low = float(valid.min())
    high = float(valid.max())
    pad = max((high - low) * 0.12, min_pad)
    return [low - pad, high + pad]


def _resolve_x_range(df, full_df=None, x_range=None):
    if x_range is not None:
        return x_range
    if full_df is not None and not full_df.empty:
        return [float(full_df["Waktu"].min()), float(full_df["Waktu"].max())]
    return None


def _add_cursor(fig, x_val, y_val, color, secondary_y=None):
    if pd.isna(x_val) or pd.isna(y_val):
        return
    trace = go.Scatter(
        x=[x_val],
        y=[y_val],
        mode="markers",
        marker=dict(size=10, color=color, line=dict(color="white", width=2)),
        showlegend=False,
        hoverinfo="skip",
    )
    if secondary_y is None:
        fig.add_trace(trace)
    else:
        fig.add_trace(trace, secondary_y=secondary_y)


def heart_rate_chart(df, full_df=None, x_range=None, show_cursor=False):
    ref = full_df if full_df is not None else df
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["Waktu"], y=df["BPM"], mode="lines",
        name="Detak jantung", line=dict(color=RED, width=2.2),
        hovertemplate="Waktu: %{x:.2f} detik<br>HR: %{y:.2f} BPM<extra></extra>"
    ))
    resolved_x = _resolve_x_range(df, full_df=full_df, x_range=x_range)
    y_range = _padded_range(ref["BPM"], min_pad=1.0) if (full_df is not None or x_range is not None) else None

    if show_cursor and not df.empty:
        last = df.iloc[-1]
        _add_cursor(fig, last["Waktu"], last["BPM"], RED)
        fig.add_vline(x=float(last["Waktu"]), line_width=1, line_dash="dot", line_color="#94A3B8")

    _apply_clean_style(fig, "Detak Jantung terhadap Waktu", "hr_chart")
    fig.update_layout(xaxis_title="Waktu (detik)", yaxis_title="Detak jantung (BPM)")
    if resolved_x is not None:
        fig.update_xaxes(range=resolved_x)
    if y_range is not None:
        fig.update_yaxes(range=y_range)
    return fig


def derivative_chart(df, full_df=None, x_range=None, show_cursor=False):
    ref = full_df if full_df is not None else df
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["Waktu"], y=df["Turunan"], mode="lines",
        name="Turunan pertama", line=dict(color=BLUE, width=2.2),
        hovertemplate="Waktu: %{x:.2f} detik<br>Turunan: %{y:.4f} BPM/detik<extra></extra>"
    ))
    fig.add_hline(y=0, line_dash="dash", line_color="#64748B")
    resolved_x = _resolve_x_range(df, full_df=full_df, x_range=x_range)
    y_range = _padded_range(ref["Turunan"], min_pad=0.1) if (full_df is not None or x_range is not None) else None

    if show_cursor and not df.empty:
        last = df.iloc[-1]
        _add_cursor(fig, last["Waktu"], last["Turunan"], BLUE)
        fig.add_vline(x=float(last["Waktu"]), line_width=1, line_dash="dot", line_color="#94A3B8")

    _apply_clean_style(fig, "Turunan Pertama Detak Jantung", "deriv_chart")
    fig.update_layout(xaxis_title="Waktu (detik)", yaxis_title="Laju perubahan (BPM/detik)")
    if resolved_x is not None:
        fig.update_xaxes(range=resolved_x)
    if y_range is not None:
        fig.update_yaxes(range=y_range)
    return fig


def comparison_chart(df, full_df=None, x_range=None, show_cursor=False):
    ref = full_df if full_df is not None else df
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Scatter(
        x=df["Waktu"], y=df["BPM"], name="HR (BPM)",
        line=dict(color=RED, width=2.2)
    ), secondary_y=False)
    fig.add_trace(go.Scatter(
        x=df["Waktu"], y=df["Turunan"], name="Turunan (BPM/detik)",
        line=dict(color=BLUE, width=2, dash="dot")
    ), secondary_y=True)

    resolved_x = _resolve_x_range(df, full_df=full_df, x_range=x_range)
    y1_range = _padded_range(ref["BPM"], min_pad=1.0) if (full_df is not None or x_range is not None) else None
    y2_range = _padded_range(ref["Turunan"], min_pad=0.1) if (full_df is not None or x_range is not None) else None

    if show_cursor and not df.empty:
        last = df.iloc[-1]
        _add_cursor(fig, last["Waktu"], last["BPM"], RED, secondary_y=False)
        _add_cursor(fig, last["Waktu"], last["Turunan"], BLUE, secondary_y=True)
        fig.add_vline(x=float(last["Waktu"]), line_width=1, line_dash="dot", line_color="#94A3B8")

    _apply_clean_style(fig, "Perbandingan Detak Jantung dan Laju Perubahannya", "comp_chart")
    fig.update_layout(
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(title_text="Waktu (detik)", range=resolved_x)
    fig.update_yaxes(title_text="Detak jantung (BPM)", secondary_y=False, range=y1_range)
    fig.update_yaxes(title_text="Turunan (BPM/detik)", secondary_y=True, range=y2_range)
    return fig
