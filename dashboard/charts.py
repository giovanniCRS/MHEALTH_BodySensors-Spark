"""
charts.py — Plotly chart functions for MHEALTH Dashboard
"""

import plotly.graph_objects as go


# Palette grafici: ambra + varianti caldi, niente colori freddi
_PALETTE = ["#e8920a", "#d8d0bc", "#c0392b", "#6aaa5e", "#a86508", "#a09888"]


def _layout(height: int, title: str = "", y_title: str = "") -> dict:
    """Template layout Plotly industriale coerente."""
    return dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#141510",
        font=dict(family="IBM Plex Sans, sans-serif", color="#a09888", size=12),
        height=height,
        title=dict(
            text=title,
            font=dict(size=12, color="#d8d0bc",
                      family="IBM Plex Mono, monospace"),
            pad=dict(l=2), x=0, xanchor="left",
        ) if title else None,
        xaxis=dict(
            gridcolor="rgba(200,191,168,0.08)",
            zeroline=False, tickfont=dict(size=10, color="#6a6258"),
            showspikes=True, spikecolor="rgba(232,146,10,.4)",
            spikethickness=1, spikedash="dot",
        ),
        yaxis=dict(
            gridcolor="rgba(200,191,168,0.08)",
            zeroline=False, tickfont=dict(size=10, color="#6a6258"),
            title=dict(text=y_title, font=dict(size=11, color="#6a6258"))
            if y_title else None,
        ),
        margin=dict(l=52, r=16, t=36 if title else 20, b=36),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11, color="#a09888"),
        ),
        hovermode="x unified",
        hoverlabel=dict(
            bgcolor="#1c1d17",
            bordercolor="rgba(232,146,10,.45)",
            font=dict(family="IBM Plex Mono", size=12, color="#d8d0bc"),
        ),
    )


def chart_acc(df):
    """Grafico accelerazione RMS caviglia vs polso."""
    if df.empty or "ankle_acc_rms_mean" not in df.columns:
        return go.Figure(layout=_layout(230, "ACCELERAZIONE RMS", "m/s²"))
    fig = go.Figure(layout=_layout(230, "ACCELERAZIONE RMS", "m/s²"))
    defs = [("ankle_acc_rms_mean","#e8920a","Caviglia"),
            ("wrist_acc_rms_mean","#d8d0bc","Polso")]
    for col, color, name in defs:
        if col not in df.columns: continue
        fig.add_trace(go.Scatter(
            x=df["window_start"], y=df[col], name=name, mode="lines",
            line=dict(color=color, width=1.8),
            fill="tozeroy",
            fillcolor="rgba(232,146,10,.07)" if "ankle" in col else "rgba(200,191,168,.05)",
            hovertemplate=f"{name}: %{{y:.3f}} m/s²<extra></extra>",
        ))
    return fig


def chart_gyro(df):
    """Grafico giroscopio magnitudine caviglia vs polso."""
    if df.empty or "ankle_gyr_mag_mean" not in df.columns:
        return go.Figure(layout=_layout(210, "GIROSCOPIO — MAGNITUDINE", "deg/s"))
    fig = go.Figure(layout=_layout(210, "GIROSCOPIO — MAGNITUDINE", "deg/s"))
    defs = [("ankle_gyr_mag_mean","#e8920a","Caviglia"),
            ("wrist_gyr_mag_mean","#a09888","Polso")]
    for col, color, name in defs:
        if col not in df.columns: continue
        fig.add_trace(go.Scatter(
            x=df["window_start"], y=df[col], name=name, mode="lines",
            line=dict(color=color, width=1.6),
            hovertemplate=f"{name}: %{{y:.1f}} deg/s<extra></extra>",
        ))
    return fig


def chart_axes(df, sensor):
    """Grafico dettaglio assi X/Y/Z per accelerometro o giroscopio."""
    mapping = {
        "ankle_acc":(["alx","aly","alz"],"ACCELEROMETRO CAVIGLIA — X / Y / Z","m/s²"),
        "wrist_acc":(["arx","ary","arz"],"ACCELEROMETRO POLSO — X / Y / Z","m/s²"),
        "ankle_gyr":(["glx","gly","glz"],"GIROSCOPIO CAVIGLIA — X / Y / Z","deg/s"),
        "wrist_gyr":(["grx","gry","grz"],"GIROSCOPIO POLSO — X / Y / Z","deg/s"),
    }
    cols, title, unit = mapping.get(sensor, ([], "", ""))
    if df.empty or not cols:
        return go.Figure(layout=_layout(210, title, unit))
    colors = ["#e8920a","#d8d0bc","#a09888"]
    fig = go.Figure(layout=_layout(210, title, unit))
    for col, color in zip(cols, colors):
        mc = f"{col}_mean"
        if mc not in df.columns: continue
        fig.add_trace(go.Scatter(
            x=df["window_start"], y=df[mc], name=col.upper(), mode="lines",
            line=dict(color=color, width=1.4),
            hovertemplate=f"{col.upper()}: %{{y:.4f}}<extra></extra>",
        ))
    return fig


def chart_anomaly(df):
    """Grafico anomaly score con fasce colorate e soglie."""
    if df.empty or "anomaly_score" not in df.columns:
        return go.Figure(layout=_layout(190, "ANOMALY SCORE"))
    cmap = {"OK":"#6aaa5e","BASSO":"#d8d0bc","MEDIO":"#e8920a",
            "ALTO":"#c0392b","CRITICO":"#c0392b"}
    mc = df["alert_level"].map(cmap).fillna("#6aaa5e").tolist()
    lay = _layout(200, "ANOMALY SCORE — TIMELINE")
    lay["yaxis"]["range"] = [-5, 105]
    # fasce di sfondo
    fig = go.Figure(layout=lay)
    for y0, y1, col in [(0,10,"rgba(106,170,94,.04)"),(10,25,"rgba(232,146,10,.05)"),
                        (25,40,"rgba(192,57,43,.06)"),(40,105,"rgba(192,57,43,.09)")]:
        fig.add_hrect(y0=y0, y1=y1, fillcolor=col, line_width=0)
    for score, color, lbl in [(10,"#a86508","MEDIO"),(25,"#c0392b","ALTO"),(40,"#c0392b","CRITICO")]:
        fig.add_hline(y=score, line_dash="dot", line_color=color, line_width=1,
                      annotation_text=lbl,
                      annotation_font=dict(size=8, color=color,
                                           family="IBM Plex Mono"),
                      annotation_position="right")
    fig.add_trace(go.Scatter(
        x=df["window_start"], y=df["anomaly_score"],
        mode="lines+markers",
        line=dict(color="#a86508", width=1.6),
        marker=dict(color=mc, size=7, line=dict(width=1.2, color="#0e0f0d")),
        hovertemplate="%{x|%H:%M:%S}  score: <b>%{y}</b>  (%{text})<extra></extra>",
        text=df["alert_level"], name="score",
    ))
    return fig


def chart_activity_bar(df):
    """Grafico a barre orizzontali distribuzione attività."""
    if df.empty or "activity_name" not in df.columns:
        return go.Figure(layout=_layout(260, "DISTRIBUZIONE ATTIVITÀ"))
    counts = df["activity_name"].value_counts().reset_index()
    counts.columns = ["activity","count"]
    counts = counts.sort_values("count", ascending=True)
    # colori: ambra per la più frequente, grigio per le altre
    n = len(counts)
    colors = ["#a09888"] * n
    colors[-1] = "#e8920a"   # la barra più alta in ambra
    lay = _layout(max(220, n * 28), "DISTRIBUZIONE ATTIVITÀ")
    lay["margin"]["l"] = 150
    lay["xaxis"]["title"] = dict(text="finestre", font=dict(size=11, color="#6a6258"))
    fig = go.Figure(layout=lay)
    fig.add_trace(go.Bar(
        x=counts["count"], y=counts["activity"], orientation="h",
        marker=dict(color=colors, line=dict(width=0)),
        hovertemplate="<b>%{y}</b>: %{x} finestre<extra></extra>",
        showlegend=False,
    ))
    return fig


def chart_radar(latest):
    """Grafico radar polarizzato intensità sensori normalizzata."""
    categories = ["Acc Caviglia","Acc Polso","Gyro Caviglia","Gyro Polso"]
    raw  = [float(latest.get(c, 0) or 0) for c in
            ["ankle_acc_rms_mean","wrist_acc_rms_mean",
             "ankle_gyr_mag_mean","wrist_gyr_mag_mean"]]
    maxv = [30.0, 25.0, 400.0, 350.0]
    norm = [min(v/m, 1.0) for v, m in zip(raw, maxv)]
    nc = norm + [norm[0]]
    cc = categories + [categories[0]]
    ht = [f"{categories[i]}: {raw[i]:.2f}  ({norm[i]*100:.0f}% max)"
          for i in range(4)] + [""]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=nc, theta=cc, fill="toself",
        fillcolor="rgba(232,146,10,.10)",
        line=dict(color="#e8920a", width=1.8),
        marker=dict(color="#e8920a", size=6),
        hovertemplate="%{text}<extra></extra>", text=ht,
        name="intensità",
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="IBM Plex Sans", color="#a09888", size=12),
        height=300,
        title=dict(text="RADAR INTENSITÀ  (0 – 1 normalizzato)",
                   font=dict(size=12, color="#d8d0bc",
                             family="IBM Plex Mono"), x=0, xanchor="left"),
        margin=dict(l=20, r=20, t=44, b=56),
        polar=dict(
            bgcolor="#141510",
            radialaxis=dict(
                gridcolor="rgba(200,191,168,.09)",
                tickfont=dict(size=9, color="#6a6258"),
                linecolor="rgba(200,191,168,.14)",
                range=[0,1], tickformat=".0%",
            ),
            angularaxis=dict(
                gridcolor="rgba(200,191,168,.09)",
                tickfont=dict(size=11, color="#d8d0bc"),
            ),
        ),
        hoverlabel=dict(bgcolor="#1c1d17",
                        bordercolor="rgba(232,146,10,.4)",
                        font=dict(family="IBM Plex Mono", size=11, color="#d8d0bc")),
    )
    return fig


def chart_symmetry(df):
    """Grafico simmetria movimento caviglia/polso."""
    if "movement_symmetry_mean" not in df.columns:
        return go.Figure(layout=_layout(175, "SIMMETRIA"))
    fig = go.Figure(layout=_layout(175, "SIMMETRIA CAVIGLIA / POLSO  (ideale = 1.0)", "ratio"))
    fig.add_hrect(y0=0.5, y1=2.0, fillcolor="rgba(106,170,94,.04)", line_width=0)
    fig.add_trace(go.Scatter(
        x=df["window_start"], y=df["movement_symmetry_mean"],
        mode="lines", line=dict(color="#e8920a", width=1.6),
        fill="tozeroy", fillcolor="rgba(232,146,10,.06)",
        hovertemplate="ratio: <b>%{y:.2f}</b><extra></extra>",
    ))
    fig.add_hline(y=1.0, line_dash="dot",
                  line_color="rgba(106,170,94,.5)", line_width=1.2)
    return fig
