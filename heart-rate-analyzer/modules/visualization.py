import json
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BLUE = "#2563EB"
RED = "#E11D48"
GREEN = "#059669"


def _apply_clean_style(fig, title, uirevision):
    fig.update_layout(
        title=dict(text=title, font=dict(size=15), x=0.01),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#0F172A", bordercolor="#334155", font=dict(color="#F8FAFC", size=12)),
        font=dict(family="Plus Jakarta Sans, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif", size=12),
        margin=dict(l=16, r=16, t=52, b=18),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        uirevision=uirevision,
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(148, 163, 184, 0.16)", zeroline=False, showline=True, linecolor="rgba(148, 163, 184, 0.25)")
    fig.update_yaxes(showgrid=True, gridcolor="rgba(148, 163, 184, 0.16)", zeroline=False, showline=False)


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


def animated_telemetry_html(df, show_comparison=True, is_dark=False):
    """Komponen HTML5 Canvas 60fps untuk animasi grafik tanpa kedipan/flicker."""
    payload = {
        "t": [float(v) for v in df["Waktu"]],
        "bpm": [float(v) for v in df["BPM"]],
        "deriv": [None if pd.isna(v) else float(v) for v in df["Turunan"]],
        "cond": [str(v) for v in df["Kondisi"]],
        "showComparison": bool(show_comparison),
        "isDark": is_dark,
    }
    data_json = json.dumps(payload)

    return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: transparent;
    color: var(--ink);
    overflow: hidden;
    user-select: none;
  }}
  :root {{
    --card-bg: #ffffff;
    --border: #e2e8f0;
    --ink: #0f172a;
    --muted: #64748b;
    --grid: rgba(148, 163, 184, 0.22);
    --btn-bg: #f1f5f9;
    --btn-hover: #e2e8f0;
    --accent: #e11d48;
    --accent-soft: rgba(225, 29, 72, 0.14);
    --blue: #2563eb;
    --bar-bg: #0f172a;
    --bar-text: #f8fafc;
    --bar-muted: #94a3b8;
  }}
  body.dark {{
    --card-bg: #151922;
    --border: rgba(248, 250, 252, 0.13);
    --ink: #f1f5f9;
    --muted: #94a3b8;
    --grid: rgba(148, 163, 184, 0.14);
    --btn-bg: #1e2430;
    --btn-hover: #293142;
    --accent: #f43f5e;
    --accent-soft: rgba(244, 63, 94, 0.18);
    --blue: #3b82f6;
    --bar-bg: #0b101b;
    --bar-text: #f8fafc;
    --bar-muted: #94a3b8;
  }}
  .toolbar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;
  }}
  .btn {{
    border: 1px solid var(--border);
    background: var(--btn-bg);
    color: var(--ink);
    padding: 6px 12px;
    border-radius: 8px;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.15s ease, border-color 0.15s ease;
  }}
  .btn:hover {{ background: var(--btn-hover); }}
  .btn.primary {{
    background: #e11d48;
    border-color: #e11d48;
    color: #ffffff;
  }}
  .btn.primary:hover {{ background: #be123c; }}
  .seg {{
    display: inline-flex;
    background: var(--btn-bg);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 2px;
    gap: 2px;
  }}
  .seg button {{
    border: none;
    background: transparent;
    color: var(--muted);
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
  }}
  .seg button.active {{
    background: var(--card-bg);
    color: var(--ink);
    box-shadow: 0 1px 2px rgba(0,0,0,0.12);
  }}
  .loop-wrap {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 12.5px;
    font-weight: 600;
    color: var(--ink);
    margin-left: auto;
    cursor: pointer;
  }}
  .telemetry {{
    background: var(--bar-bg);
    color: var(--bar-text);
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: 10px;
    padding: 9px 14px;
    margin-bottom: 10px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
  }}
  .live-tag {{
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    display: inline-flex;
    align-items: center;
    gap: 7px;
  }}
  .dot {{
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #f43f5e;
    box-shadow: 0 0 8px rgba(244, 63, 94, 0.9);
  }}
  .dot.paused {{ background: #64748b; box-shadow: none; }}
  .stats {{
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 16px;
    font-size: 12.5px;
    color: var(--bar-muted);
  }}
  .stats b {{
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-variant-numeric: tabular-nums;
    color: #ffffff;
  }}
  .pill {{
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    padding: 2px 9px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 700;
  }}
  .pill.up {{ background: rgba(244,63,94,0.2); color: #fda4af; border: 1px solid rgba(244,63,94,0.35); }}
  .pill.down {{ background: rgba(59,130,246,0.2); color: #93c5fd; border: 1px solid rgba(59,130,246,0.35); }}
  .pill.flat {{ background: rgba(16,185,129,0.2); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.35); }}
  .scrubber {{
    width: 100%;
    accent-color: #e11d48;
    height: 4px;
    margin-bottom: 10px;
    cursor: pointer;
  }}
  .chart-card {{
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 10px 12px 6px;
    margin-bottom: 10px;
    position: relative;
  }}
  .chart-head {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 4px;
  }}
  .chart-title {{
    font-size: 13.5px;
    font-weight: 700;
    color: var(--ink);
  }}
  .chart-legend {{
    display: inline-flex;
    gap: 12px;
    font-size: 11px;
    color: var(--muted);
  }}
  .legend-item {{ display: inline-flex; align-items: center; gap: 5px; }}
  .swatch {{ width: 12px; height: 3px; border-radius: 2px; }}
  canvas {{
    width: 100%;
    height: 220px;
    display: block;
    cursor: crosshair;
  }}
  .tooltip {{
    position: fixed;
    pointer-events: none;
    background: #0f172a;
    color: #f8fafc;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 7px 10px;
    font-size: 11.5px;
    line-height: 1.45;
    box-shadow: 0 8px 20px rgba(0,0,0,0.25);
    display: none;
    z-index: 50;
  }}
</style>
</head>
<body>
  <div class="toolbar">
    <button class="btn primary" id="btnPlay">Jeda</button>
    <button class="btn" id="btnReset">Ulangi</button>
    <div class="seg" id="modeSeg">
      <button data-mode="progressive" class="active">Gambar Bertahap</button>
      <button data-mode="window">Monitor Berjalan</button>
      <button data-mode="static">Statis</button>
    </div>
    <div class="seg" id="speedSeg">
      <button data-speed="1">1x</button>
      <button data-speed="2" class="active">2x</button>
      <button data-speed="5">5x</button>
      <button data-speed="10">10x</button>
    </div>
    <label class="loop-wrap"><input type="checkbox" id="chkLoop" checked /> Loop</label>
  </div>

  <div class="telemetry">
    <div class="live-tag"><span class="dot" id="liveDot"></span> <span id="liveLabel">LIVE TELEMETRY</span></div>
    <div class="stats">
      <span>Waktu: <b id="valT">0.00 detik</b></span>
      <span>HR: <b id="valBpm">0.00 BPM</b></span>
      <span>Turunan: <b id="valDeriv">—</b></span>
      <span class="pill flat" id="valCond">Relatif Stabil</span>
    </div>
  </div>

  <input type="range" class="scrubber" id="scrubber" min="0" max="1000" value="0" />

  <div class="chart-card">
    <div class="chart-head">
      <div class="chart-title">Detak Jantung terhadap Waktu</div>
      <div class="chart-legend"><span class="legend-item"><span class="swatch" style="background:#e11d48"></span>HR (BPM)</span></div>
    </div>
    <canvas id="cvHr"></canvas>
  </div>

  <div class="chart-card">
    <div class="chart-head">
      <div class="chart-title">Turunan Pertama Detak Jantung</div>
      <div class="chart-legend"><span class="legend-item"><span class="swatch" style="background:#2563eb"></span>f′(t) (BPM/detik)</span></div>
    </div>
    <canvas id="cvDeriv"></canvas>
  </div>

  <div class="chart-card" id="compCard" style="display:none">
    <div class="chart-head">
      <div class="chart-title">Perbandingan Detak Jantung &amp; Laju Perubahannya</div>
      <div class="chart-legend">
        <span class="legend-item"><span class="swatch" style="background:#e11d48"></span>HR (BPM)</span>
        <span class="legend-item"><span class="swatch" style="background:#2563eb"></span>Turunan (BPM/detik)</span>
      </div>
    </div>
    <canvas id="cvComp"></canvas>
  </div>

  <div class="tooltip" id="tooltip"></div>

<script>
(() => {{
  const DATA = {data_json};
  const N = DATA.t.length;
  if (DATA.isDark === true || (DATA.isDark === null && window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches)) {{
    document.body.classList.add('dark');
  }}
  if (DATA.showComparison) {{
    document.getElementById('compCard').style.display = 'block';
  }}

  function bounds(arr, minPad) {{
    let mn = Infinity, mx = -Infinity;
    for (const v of arr) {{
      if (v !== null && Number.isFinite(v)) {{
        if (v < mn) mn = v;
        if (v > mx) mx = v;
      }}
    }}
    if (!Number.isFinite(mn)) return [-1, 1];
    const pad = Math.max((mx - mn) * 0.14, minPad);
    return [mn - pad, mx + pad];
  }}

  const hrBounds = bounds(DATA.bpm, 1.0);
  const derivBounds = bounds(DATA.deriv, 0.15);
  const tMinAll = DATA.t[0];
  const tMaxAll = DATA.t[N - 1];

  let playing = true;
  let mode = 'progressive';
  let speed = 2;
  let loop = true;
  let pos = Math.min(1, N - 1);
  let lastTs = null;
  let hoverXRatio = null;

  const btnPlay = document.getElementById('btnPlay');
  const btnReset = document.getElementById('btnReset');
  const chkLoop = document.getElementById('chkLoop');
  const scrubber = document.getElementById('scrubber');
  const liveDot = document.getElementById('liveDot');
  const liveLabel = document.getElementById('liveLabel');
  const valT = document.getElementById('valT');
  const valBpm = document.getElementById('valBpm');
  const valDeriv = document.getElementById('valDeriv');
  const valCond = document.getElementById('valCond');
  const tooltip = document.getElementById('tooltip');

  scrubber.max = String(Math.max(1, (N - 1) * 20));

  function updateControlsUI() {{
    btnPlay.textContent = playing ? 'Jeda' : 'Putar';
    liveDot.className = playing && mode !== 'static' ? 'dot' : 'dot paused';
    liveLabel.textContent = mode === 'static' ? 'STATIS (' + N + ' titik)' : (playing ? 'LIVE TELEMETRY' : 'DIJEDA');
  }}

  btnPlay.onclick = () => {{
    if (mode === 'static') return;
    if (!playing && pos >= N - 1) pos = 0;
    playing = !playing;
    lastTs = null;
    updateControlsUI();
  }};

  btnReset.onclick = () => {{
    if (mode === 'static') return;
    pos = 0;
    playing = true;
    lastTs = null;
    updateControlsUI();
  }};

  chkLoop.onchange = () => {{ loop = chkLoop.checked; }};

  scrubber.oninput = () => {{
    if (mode === 'static') return;
    pos = Number(scrubber.value) / 20;
    playing = false;
    updateControlsUI();
    renderAll();
  }};

  document.querySelectorAll('#modeSeg button').forEach(b => {{
    b.onclick = () => {{
      document.querySelectorAll('#modeSeg button').forEach(x => x.classList.remove('active'));
      b.classList.add('active');
      mode = b.dataset.mode;
      if (mode === 'static') {{
        pos = N - 1;
        playing = false;
      }} else if (pos >= N - 1) {{
        pos = 0;
        playing = true;
      }} else {{
        playing = true;
      }}
      lastTs = null;
      updateControlsUI();
      renderAll();
    }};
  }});

  document.querySelectorAll('#speedSeg button').forEach(b => {{
    b.onclick = () => {{
      document.querySelectorAll('#speedSeg button').forEach(x => x.classList.remove('active'));
      b.classList.add('active');
      speed = Number(b.dataset.speed);
    }};
  }});

  function cssVar(name) {{
    return getComputedStyle(document.body).getPropertyValue(name).trim();
  }}

  function lerp(a, b, f) {{
    return a + (b - a) * f;
  }}

  function getInterp(fPos) {{
    const idx = Math.min(N - 1, Math.max(0, Math.floor(fPos)));
    const next = Math.min(N - 1, idx + 1);
    const frac = fPos - idx;
    const tVal = lerp(DATA.t[idx], DATA.t[next], frac);
    const bpmVal = lerp(DATA.bpm[idx], DATA.bpm[next], frac);
    let dVal = DATA.deriv[idx];
    if (DATA.deriv[idx] !== null && DATA.deriv[next] !== null) {{
      dVal = lerp(DATA.deriv[idx], DATA.deriv[next], frac);
    }}
    return {{ idx, tVal, bpmVal, dVal, cond: DATA.cond[idx] }};
  }}

  function getWindowRange(tCurrent) {{
    if (mode !== 'window') return [tMinAll, tMaxAll];
    const span = Math.min(60, Math.max(10, tMaxAll - tMinAll));
    if (tCurrent - tMinAll <= span) return [tMinAll, Math.min(tMaxAll, tMinAll + span)];
    return [tCurrent - span, tCurrent];
  }}

  function setupCanvas(cv) {{
    const dpr = window.devicePixelRatio || 1;
    const rect = cv.getBoundingClientRect();
    const w = Math.max(200, Math.floor(rect.width));
    const h = Math.max(160, Math.floor(rect.height));
    if (cv.width !== Math.floor(w * dpr) || cv.height !== Math.floor(h * dpr)) {{
      cv.width = Math.floor(w * dpr);
      cv.height = Math.floor(h * dpr);
    }}
    const ctx = cv.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    return {{ ctx, w, h }};
  }}

  function drawGrid(ctx, pad, plotW, plotH, xRange, yRange, rightRange) {{
    const gridCol = cssVar('--grid');
    const muted = cssVar('--muted');
    ctx.strokeStyle = gridCol;
    ctx.fillStyle = muted;
    ctx.lineWidth = 1;
    ctx.font = '11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';

    const yTicks = 4;
    for (let i = 0; i <= yTicks; i++) {{
      const frac = i / yTicks;
      const y = pad.top + plotH * (1 - frac);
      ctx.beginPath();
      ctx.moveTo(pad.left, y);
      ctx.lineTo(pad.left + plotW, y);
      ctx.stroke();

      const yVal = yRange[0] + (yRange[1] - yRange[0]) * frac;
      ctx.textAlign = 'right';
      ctx.textBaseline = 'middle';
      ctx.fillText(Math.abs(yVal) >= 10 ? yVal.toFixed(1) : yVal.toFixed(2), pad.left - 8, y);

      if (rightRange) {{
        const rVal = rightRange[0] + (rightRange[1] - rightRange[0]) * frac;
        ctx.textAlign = 'left';
        ctx.fillText(rVal.toFixed(2), pad.left + plotW + 8, y);
      }}
    }}

    const xTicks = 5;
    for (let i = 0; i <= xTicks; i++) {{
      const frac = i / xTicks;
      const x = pad.left + plotW * frac;
      ctx.beginPath();
      ctx.moveTo(x, pad.top);
      ctx.lineTo(x, pad.top + plotH);
      ctx.stroke();
      const xVal = xRange[0] + (xRange[1] - xRange[0]) * frac;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'top';
      ctx.fillText(xVal.toFixed(0) + 's', x, pad.top + plotH + 6);
    }}
  }}

  function toX(val, xRange, pad, plotW) {{
    const span = xRange[1] - xRange[0] || 1;
    return pad.left + ((val - xRange[0]) / span) * plotW;
  }}

  function toY(val, yRange, pad, plotH) {{
    const span = yRange[1] - yRange[0] || 1;
    return pad.top + plotH * (1 - (val - yRange[0]) / span);
  }}

  function drawSeries(ctx, series, fPos, xRange, yRange, pad, plotW, plotH, color, opts = {{}}) {{
    const maxIdx = Math.min(N - 1, Math.floor(fPos));
    const nextIdx = Math.min(N - 1, maxIdx + 1);
    const frac = fPos - maxIdx;

    ctx.save();
    ctx.beginPath();
    ctx.rect(pad.left, pad.top - 4, plotW, plotH + 8);
    ctx.clip();

    // Subtle ghost reference in progressive mode
    if (opts.ghost) {{
      ctx.beginPath();
      let started = false;
      for (let i = 0; i < N; i++) {{
        const yv = series[i];
        if (yv === null) {{ started = false; continue; }}
        const x = toX(DATA.t[i], xRange, pad, plotW);
        const y = toY(yv, yRange, pad, plotH);
        if (!started) {{ ctx.moveTo(x, y); started = true; }} else ctx.lineTo(x, y);
      }}
      ctx.strokeStyle = opts.ghost;
      ctx.lineWidth = 1.2;
      ctx.stroke();
    }}

    // Active smooth path up to fractional fPos
    ctx.beginPath();
    let started = false;
    let firstX = null, lastX = null, lastY = null;
    for (let i = 0; i <= maxIdx; i++) {{
      const yv = series[i];
      if (yv === null) {{ started = false; continue; }}
      const x = toX(DATA.t[i], xRange, pad, plotW);
      const y = toY(yv, yRange, pad, plotH);
      if (!started) {{ ctx.moveTo(x, y); started = true; if (firstX === null) firstX = x; }} else ctx.lineTo(x, y);
      lastX = x; lastY = y;
    }}
    if (frac > 0 && nextIdx > maxIdx && series[maxIdx] !== null && series[nextIdx] !== null) {{
      const tx = lerp(DATA.t[maxIdx], DATA.t[nextIdx], frac);
      const ty = lerp(series[maxIdx], series[nextIdx], frac);
      lastX = toX(tx, xRange, pad, plotW);
      lastY = toY(ty, yRange, pad, plotH);
      ctx.lineTo(lastX, lastY);
    }}

    if (opts.dashed) ctx.setLineDash([5, 4]);
    ctx.strokeStyle = color;
    ctx.lineWidth = 2.2;
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    ctx.stroke();
    ctx.setLineDash([]);

    // Soft gradient fill under primary curve
    if (opts.fill && started && firstX !== null && lastX !== null) {{
      ctx.lineTo(lastX, pad.top + plotH);
      ctx.lineTo(firstX, pad.top + plotH);
      ctx.closePath();
      const grad = ctx.createLinearGradient(0, pad.top, 0, pad.top + plotH);
      grad.addColorStop(0, opts.fill);
      grad.addColorStop(1, 'rgba(225, 29, 72, 0)');
      ctx.fillStyle = grad;
      ctx.fill();
    }}

    // Active cursor guide + glowing tip dot
    if (lastX !== null && lastY !== null) {{
      ctx.beginPath();
      ctx.setLineDash([3, 3]);
      ctx.moveTo(lastX, pad.top);
      ctx.lineTo(lastX, pad.top + plotH);
      ctx.strokeStyle = 'rgba(148, 163, 184, 0.55)';
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.setLineDash([]);

      ctx.beginPath();
      ctx.arc(lastX, lastY, 4.8, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = '#ffffff';
      ctx.stroke();
    }}

    // Mouse hover vertical guide
    if (hoverXRatio !== null) {{
      const hx = pad.left + hoverXRatio * plotW;
      ctx.beginPath();
      ctx.moveTo(hx, pad.top);
      ctx.lineTo(hx, pad.top + plotH);
      ctx.strokeStyle = 'rgba(148, 163, 184, 0.75)';
      ctx.lineWidth = 1;
      ctx.stroke();
    }}
    ctx.restore();
  }}

  function drawZeroLine(ctx, yRange, pad, plotW, plotH) {{
    if (yRange[0] > 0 || yRange[1] < 0) return;
    const zy = toY(0, yRange, pad, plotH);
    ctx.save();
    ctx.beginPath();
    ctx.setLineDash([5, 4]);
    ctx.moveTo(pad.left, zy);
    ctx.lineTo(pad.left + plotW, zy);
    ctx.strokeStyle = 'rgba(100, 116, 139, 0.65)';
    ctx.lineWidth = 1.1;
    ctx.stroke();
    ctx.restore();
  }}

  function renderAll() {{
    const cur = getInterp(pos);
    const xRange = getWindowRange(cur.tVal);

    valT.textContent = cur.tVal.toFixed(2) + ' detik';
    valBpm.textContent = cur.bpmVal.toFixed(2) + ' BPM';
    valDeriv.textContent = cur.dVal === null ? '—' : (cur.dVal >= 0 ? '+' : '') + cur.dVal.toFixed(4) + ' BPM/detik';
    valCond.textContent = cur.cond;
    valCond.className = 'pill ' + (cur.cond === 'Meningkat' ? 'up' : (cur.cond === 'Menurun' ? 'down' : 'flat'));
    scrubber.value = String(Math.round(pos * 20));

    const pad = {{ top: 10, right: 16, bottom: 26, left: 52 }};

    // 1. HR chart
    {{
      const {{ ctx, w, h }} = setupCanvas(document.getElementById('cvHr'));
      const plotW = w - pad.left - pad.right;
      const plotH = h - pad.top - pad.bottom;
      drawGrid(ctx, pad, plotW, plotH, xRange, hrBounds, null);
      drawSeries(ctx, DATA.bpm, pos, xRange, hrBounds, pad, plotW, plotH, '#e11d48', {{
        ghost: mode === 'progressive' ? 'rgba(225, 29, 72, 0.14)' : null,
        fill: 'rgba(225, 29, 72, 0.14)',
      }});
    }}

    // 2. Derivative chart
    {{
      const {{ ctx, w, h }} = setupCanvas(document.getElementById('cvDeriv'));
      const plotW = w - pad.left - pad.right;
      const plotH = h - pad.top - pad.bottom;
      drawGrid(ctx, pad, plotW, plotH, xRange, derivBounds, null);
      drawZeroLine(ctx, derivBounds, pad, plotW, plotH);
      drawSeries(ctx, DATA.deriv, pos, xRange, derivBounds, pad, plotW, plotH, '#2563eb', {{
        ghost: mode === 'progressive' ? 'rgba(37, 99, 235, 0.14)' : null,
      }});
    }}

    // 3. Comparison chart
    if (DATA.showComparison) {{
      const padC = {{ top: 10, right: 54, bottom: 26, left: 52 }};
      const {{ ctx, w, h }} = setupCanvas(document.getElementById('cvComp'));
      const plotW = w - padC.left - padC.right;
      const plotH = h - padC.top - padC.bottom;
      drawGrid(ctx, padC, plotW, plotH, xRange, hrBounds, derivBounds);
      drawSeries(ctx, DATA.bpm, pos, xRange, hrBounds, padC, plotW, plotH, '#e11d48', {{}});
      drawSeries(ctx, DATA.deriv, pos, xRange, derivBounds, padC, plotW, plotH, '#2563eb', {{ dashed: true }});
    }}
  }}

  function bindHover(canvasId, padLeft, padRight) {{
    const cv = document.getElementById(canvasId);
    cv.addEventListener('mousemove', (e) => {{
      const rect = cv.getBoundingClientRect();
      const plotW = rect.width - padLeft - padRight;
      const x = e.clientX - rect.left - padLeft;
      if (x < 0 || x > plotW) {{
        hoverXRatio = null;
        tooltip.style.display = 'none';
        return;
      }}
      hoverXRatio = x / plotW;
      const cur = getInterp(pos);
      const xRange = getWindowRange(cur.tVal);
      const tHover = xRange[0] + hoverXRatio * (xRange[1] - xRange[0]);

      let best = 0, bestDist = Infinity;
      for (let i = 0; i < N; i++) {{
        const d = Math.abs(DATA.t[i] - tHover);
        if (d < bestDist) {{ bestDist = d; best = i; }}
      }}
      const dStr = DATA.deriv[best] === null ? '—' : (DATA.deriv[best] >= 0 ? '+' : '') + DATA.deriv[best].toFixed(4) + ' BPM/s';
      tooltip.innerHTML =
        '<b>t = ' + DATA.t[best].toFixed(2) + ' detik</b><br>' +
        'HR: ' + DATA.bpm[best].toFixed(2) + ' BPM<br>' +
        'Turunan: ' + dStr + '<br>' +
        'Kondisi: ' + DATA.cond[best];
      tooltip.style.display = 'block';
      tooltip.style.left = Math.min(window.innerWidth - 185, e.clientX + 14) + 'px';
      tooltip.style.top = Math.max(8, e.clientY - 70) + 'px';
      if (!playing) renderAll();
    }});
    cv.addEventListener('mouseleave', () => {{
      hoverXRatio = null;
      tooltip.style.display = 'none';
      if (!playing) renderAll();
    }});
  }}

  bindHover('cvHr', 52, 16);
  bindHover('cvDeriv', 52, 16);
  if (DATA.showComparison) bindHover('cvComp', 52, 54);

  function tick(ts) {{
    if (playing && mode !== 'static') {{
      if (lastTs === null) lastTs = ts;
      const dt = Math.min(0.05, (ts - lastTs) / 1000);
      lastTs = ts;
      const baseRate = Math.max(4, (N - 1) / 28);
      pos += baseRate * speed * dt;
      if (pos >= N - 1) {{
        if (loop) {{
          pos = 0;
        }} else {{
          pos = N - 1;
          playing = false;
          updateControlsUI();
        }}
      }}
      renderAll();
    }}
    requestAnimationFrame(tick);
  }}

  new ResizeObserver(() => renderAll()).observe(document.body);
  updateControlsUI();
  renderAll();
  requestAnimationFrame(tick);
}})();
</script>
</body>
</html>"""
