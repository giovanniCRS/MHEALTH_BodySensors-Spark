"""
=============================================================================
3_dashboard.py  —  MHEALTH Body Sensor Monitor
=============================================================================
Avvio:  streamlit run 3_dashboard.py   →   http://localhost:8501
=============================================================================
"""

import os, sys, time, glob, warnings
warnings.filterwarnings("ignore")

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import (
    OUTPUT_PATH, ACTIVITY_MAP, ACTIVITY_COLORS,
    DASHBOARD_REFRESH_SECONDS, MAX_HISTORY_POINTS,
)

# ─────────────────────────────────────────────────────────────────────────────
# PAGINA
# ─────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="MHEALTH Monitor",
    page_icon="⬡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@300;400;500;600;700&family=IBM+Plex+Sans:wght@300;400;500&family=IBM+Plex+Mono:wght@400;500&display=swap');

/* ── Variabili ── */
:root {
  --ink:       #0e0f0d;
  --panel:     #141510;
  --surface:   #1c1d17;
  --lift:      #242520;
  --amber:     #e8920a;
  --amber-dim: #b87318;
  --amber-lo:  #4a3210;
  --amber-glow:rgba(232,146,10,0.18);
  --sand:      #d8d0bc;
  --sand-mid:  #a09888;
  --sand-dim:  #6a6258;
  --white:     #ede8df;
  --red:       #c8402e;
  --red-lo:    rgba(200,64,46,.18);
  --green:     #7ab86c;
  --rule:      rgba(232,146,10,0.18);
  --rule-lo:   rgba(200,191,168,0.10);
}

/* ── Reset globale ── */
html, body,
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
  background: var(--ink) !important;
  color: var(--sand) !important;
  font-family: 'IBM Plex Sans', sans-serif !important;
  font-size: 14px;
}

/* ── Header ── */
.hdr {
  padding: 28px 0 22px;
  border-bottom: 1px solid var(--rule);
  margin-bottom: 24px;
}
.hdr-title {
  font-family: 'Barlow Condensed', sans-serif;
  font-size: 3.35rem;
  font-weight: 600;
  letter-spacing: .22em;
  text-transform: uppercase;
  background: linear-gradient(90deg, var(--amber) 0%, #f5b942 55%, var(--amber-dim) 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin: 0 0 6px;
  display: inline-block;
}
.hdr-sub {
  font-family: 'IBM Plex Mono', monospace;
  font-size: .78rem;
  color: var(--sand-mid);
  letter-spacing: .05em;
}
.hdr-meta {
  font-family: 'IBM Plex Mono', monospace;
  font-size: .75rem;
  color: var(--sand-dim);
  letter-spacing: .05em;
  text-align: right;
  margin-top: 4px;
}
.live-dot {
  display: inline-block;
  width: 7px; height: 7px;
  border-radius: 50%;
  background: var(--amber);
  box-shadow: 0 0 6px var(--amber);
  margin-right: 8px;
  vertical-align: middle;
  animation: blink-slow 3s ease-in-out infinite;
}
@keyframes blink-slow { 0%,100%{opacity:1} 50%{opacity:.25} }

/* ── KPI cruscotto ── */
.kpi-row {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 1px;
  background: var(--rule);
  border: 1px solid var(--rule);
  border-radius: 4px;
  overflow: hidden;
  margin-bottom: 1px;
}
.kpi-cell {
  background: var(--panel);
  padding: 18px 16px 16px;
  position: relative;
  overflow: hidden;
}
/* striscia superiore: 3px, più visibile */
.kpi-cell::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 3px;
  background: var(--amber-lo);
}
.kpi-cell.active::before {
  background: linear-gradient(90deg, var(--amber-dim), var(--amber), #f5b942);
}
.kpi-cell.active {
  background: linear-gradient(180deg, rgba(232,146,10,.07) 0%, var(--panel) 60%);
}
.kpi-cell.warn::before {
  background: linear-gradient(90deg, #8a2010, var(--red), #e06050);
}
.kpi-cell.warn {
  background: linear-gradient(180deg, var(--red-lo) 0%, var(--panel) 60%);
}
.kpi-cell.ok::before {
  background: linear-gradient(90deg, #3a7230, var(--green), #9ad88a);
}
.kpi-lbl {
  font-family: 'IBM Plex Mono', monospace;
  font-size: .73rem;
  color: var(--sand-mid);
  text-transform: uppercase;
  letter-spacing: .1em;
  margin-bottom: 10px;
}
.kpi-val {
  font-family: 'Barlow Condensed', sans-serif;
  font-size: 3rem;
  font-weight: 700;
  line-height: 1;
  color: var(--white);
  letter-spacing: -.01em;
}
.kpi-val.amber {
  background: linear-gradient(135deg, var(--amber) 30%, #f5c060 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
.kpi-val.red   { color: var(--red); }
.kpi-val.green { color: var(--green); }
.kpi-val.dim   { color: var(--sand-mid); }
.kpi-unit {
  font-family: 'IBM Plex Mono', monospace;
  font-size: .72rem;
  color: var(--sand-dim);
  margin-top: 4px;
  letter-spacing: .04em;
}

/* ── Activity banner ── */
.act-strip {
  background: linear-gradient(90deg, rgba(232,146,10,.12) 0%, var(--surface) 55%);
  border-left: 3px solid var(--amber);
  padding: 12px 20px;
  margin: 16px 0 0;
  display: flex;
  align-items: center;
  gap: 16px;
}
.act-icon  { font-size: 1.4rem; line-height: 1; }
.act-meta  { font-family: 'IBM Plex Mono', monospace; font-size: .72rem;
             color: var(--sand-mid); text-transform: uppercase; letter-spacing: .1em; }
.act-name  { font-family: 'Barlow Condensed', sans-serif; font-size: 1.4rem;
             font-weight: 600; letter-spacing: .08em; text-transform: uppercase;
             color: var(--white); margin-top: 2px; }

/* ── Titoli sezione ── */
.sec-head {
  font-family: 'IBM Plex Mono', monospace;
  font-size: .73rem;
  color: var(--sand-mid);
  text-transform: uppercase;
  letter-spacing: .14em;
  border-bottom: 1px solid var(--rule-lo);
  padding-bottom: 7px;
  margin: 26px 0 14px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.sec-head::before {
  content: '';
  display: inline-block;
  width: 14px; height: 2px;
  background: linear-gradient(90deg, var(--amber), transparent);
  flex-shrink: 0;
}

/* ── Alert strip ── */
.alert-row {
  display: flex; align-items: center;
  gap: 14px;
  padding: 11px 16px;
  border-bottom: 1px solid var(--rule-lo);
  font-size: .85rem;
  transition: background .15s;
}
.alert-row:hover { background: var(--surface); }
.alert-row:last-child { border-bottom: none; }
.alert-time {
  font-family: 'IBM Plex Mono', monospace;
  font-size: .75rem; color: var(--sand-mid);
  min-width: 58px;
}
.alert-badge {
  font-family: 'IBM Plex Mono', monospace;
  font-size: .68rem; text-transform: uppercase;
  letter-spacing: .08em; padding: 3px 9px;
  border-radius: 2px; white-space: nowrap;
}
.badge-basso   { background: var(--surface); color: var(--sand-mid);
                 border: 1px solid var(--rule-lo); }
.badge-medio   { background: var(--amber-lo); color: var(--amber);
                 border: 1px solid var(--amber-dim); }
.badge-alto    { background: var(--red-lo); color: #e07060;
                 border: 1px solid rgba(200,64,46,.5); }
.badge-critico { background: rgba(200,64,46,.28); color: var(--red);
                 border: 1px solid var(--red);
                 animation: blink-slow 1s infinite; }
.alert-msg  { color: var(--sand); flex: 1; font-size: .84rem; }
.alert-act  { color: var(--sand-mid); font-size: .78rem; }
.score-bar  { width: 64px; height: 4px; background: var(--surface);
              border-radius: 2px; overflow: hidden; }
.score-fill { height: 100%; border-radius: 2px; }
.no-alert {
  font-family: 'IBM Plex Mono', monospace;
  font-size: .78rem; color: var(--green);
  padding: 12px 0; letter-spacing: .05em;
}

/* ── Alert container ── */
.alert-box {
  background: var(--panel);
  border: 1px solid var(--rule-lo);
  border-radius: 2px;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
  background: var(--panel) !important;
  border-right: 1px solid var(--rule-lo) !important;
}

/* Bottone riapertura sidebar quando è chiusa */
[data-testid="collapsedControl"] {
  position: fixed !important;
  left: 0 !important;
  top: 50% !important;
  transform: translateY(-50%) !important;
  z-index: 1000 !important;
  background: var(--amber) !important;
  color: var(--ink) !important;
  border: none !important;
  border-radius: 0 8px 8px 0 !important;
  padding: 24px 8px !important;
  box-shadow: 2px 0 12px rgba(0,0,0,0.3) !important;
  cursor: pointer !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
}
[data-testid="collapsedControl"]:hover {
  background: var(--amber-dim) !important;
  padding-right: 12px !important;
  transition: all 0.2s ease !important;
}
[data-testid="collapsedControl"] svg {
  fill: var(--ink) !important;
  width: 20px !important;
  height: 20px !important;
}

/* Assicura che il bottone sia visibile anche se Streamlit lo nasconde */
section[data-testid="stSidebar"][aria-expanded="false"] + div [data-testid="collapsedControl"],
[data-testid="collapsedControl"] {
  opacity: 1 !important;
  visibility: visible !important;
  display: flex !important;
}
[data-testid="stSidebar"] .sidebar-hd {
  font-family: 'IBM Plex Mono', monospace;
  font-size: .73rem; color: var(--amber);
  text-transform: uppercase; letter-spacing: .12em;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--rule);
  margin-bottom: 16px;
}

/* ── Streamlit overrides ── */
.stSelectbox > label,
.stSlider > label,
.stCheckbox > label {
  color: var(--sand-mid) !important;
  font-size: .8rem !important;
  font-family: 'IBM Plex Sans', sans-serif !important;
}
div[data-testid="stCheckbox"] p {
  font-family: 'IBM Plex Sans', sans-serif !important;
  font-size: .85rem !important;
  color: var(--sand) !important;
}

/* Selectbox — contenitore e testo selezionato */
div[data-testid="stSelectbox"] > div > div,
div[data-testid="stSelectbox"] > div > div > div {
  background: var(--surface) !important;
  border-color: var(--rule-lo) !important;
  color: var(--sand) !important;
  font-family: 'IBM Plex Sans', sans-serif !important;
  font-size: .85rem !important;
  cursor: default !important;
}
div[data-testid="stSelectbox"] svg { color: var(--sand-mid) !important; }
/* Cursore freccia su tutta la sidebar tranne bottoni cliccabili */
[data-testid="stSidebar"] * { cursor: default !important; }
[data-testid="stSidebar"] button { cursor: pointer !important; }
[data-baseweb="select"] > div { cursor: pointer !important; }

/* Dropdown aperto (lista opzioni) */
[data-baseweb="popover"],
[data-baseweb="popover"] ul,
[data-baseweb="menu"] {
  background: var(--lift) !important;
  border: 1px solid var(--rule-lo) !important;
  border-radius: 3px !important;
}
[data-baseweb="menu"] li,
[data-baseweb="option"] {
  background: var(--lift) !important;
  color: var(--sand) !important;
  font-family: 'IBM Plex Sans', sans-serif !important;
  font-size: .85rem !important;
}
[data-baseweb="option"]:hover,
[data-baseweb="menu"] li:hover {
  background: var(--surface) !important;
  color: var(--white) !important;
}
[aria-selected="true"][data-baseweb="option"] {
  background: var(--amber-lo) !important;
  color: var(--amber) !important;
}

/* Expander */
[data-testid="stExpander"] {
  background: var(--panel) !important;
  border: 1px solid var(--rule-lo) !important;
  border-radius: 3px !important;
}
[data-testid="stExpander"] summary {
  color: var(--sand-mid) !important;
  font-family: 'IBM Plex Sans', sans-serif !important;
  font-size: .85rem !important;
}
[data-testid="stExpander"] summary:hover {
  color: var(--sand) !important;
}
[data-testid="stExpander"] svg {
  color: var(--sand-dim) !important;
}

/* Divider */
hr[data-testid="stDivider"] {
  border-color: var(--rule-lo) !important;
}

[data-testid="stDataFrame"] {
  background: var(--panel) !important;
}
/* Nascondi solo il footer "Made with Streamlit", lascia menu e deploy visibili */
footer { visibility: hidden !important; }
/* Forza visibilità menu hamburger e deploy button */
#MainMenu, [data-testid="stToolbar"], button[kind="header"] {
  visibility: visible !important;
  opacity: 1 !important;
  z-index: 1000 !important;
}
::-webkit-scrollbar { width: 4px; }
::-webkit-scrollbar-track { background: var(--ink); }
::-webkit-scrollbar-thumb { background: var(--sand-dim); border-radius: 2px; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# PLOTLY — layout industriale coerente
# ─────────────────────────────────────────────────────────────────────────────

def _layout(height: int, title: str = "", y_title: str = "") -> dict:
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

# Palette grafici: ambra + varianti caldi, niente colori freddi
_PALETTE = ["#e8920a", "#d8d0bc", "#c0392b", "#6aaa5e", "#a86508", "#a09888"]


# ─────────────────────────────────────────────────────────────────────────────
# DATA
# ─────────────────────────────────────────────────────────────────────────────

# Ignora Parquet più vecchi di questo numero di ore — evita di mostrare
# dati di sessioni precedenti quando si riavvia l'applicazione.
MAX_DATA_AGE_HOURS = 2

@st.cache_data(ttl=DASHBOARD_REFRESH_SECONDS)
def load_data() -> pd.DataFrame:
    files = glob.glob(os.path.join(OUTPUT_PATH, "**", "*.parquet"), recursive=True)
    if not files:
        return pd.DataFrame()
    dfs = []
    for f in sorted(files)[-80:]:
        try:
            dfs.append(pd.read_parquet(f))
        except Exception:
            pass
    if not dfs:
        return pd.DataFrame()
    df = pd.concat(dfs, ignore_index=True)
    if "window_start" in df.columns and "subject_id" in df.columns:
        df = df.drop_duplicates(subset=["window_start", "subject_id"], keep="last")
    df = df.sort_values("window_start").reset_index(drop=True)

    # Converti window_start all'ora locale italiana.
    # Spark può scrivere timestamp naive-UTC o tz-aware a seconda della JVM/OS.
    # Usiamo un approccio difensivo: confrontiamo il timestamp più recente
    # con l'ora corrente per capire l'offset reale e applicarlo.
    if not df.empty and "window_start" in df.columns:
        ws = pd.to_datetime(df["window_start"])
        # Rimuovi eventuale tz-info (Parquet Spark di solito è naive)
        if ws.dt.tz is not None:
            ws = ws.dt.tz_localize(None)
        # Calcola offset reale: differenza tra ora sistema e ultimo timestamp
        now_local  = pd.Timestamp.now()
        last_ts    = ws.max()
        diff_hours = round((now_local - last_ts).total_seconds() / 3600)
        # Se la differenza è tra 1h e 3h, è quasi certamente l'offset di fuso.
        # Altrimenti non correggere (dati troppo vecchi o già corretti).
        if 1 <= diff_hours <= 3:
            ws = ws + pd.Timedelta(hours=diff_hours)
        df["window_start"] = ws

    # Scarta dati di sessioni precedenti: tiene solo le ultime MAX_DATA_AGE_HOURS ore
    if not df.empty and "window_start" in df.columns:
        cutoff = pd.Timestamp.now() - pd.Timedelta(hours=MAX_DATA_AGE_HOURS)
        df = df[df["window_start"] >= cutoff].reset_index(drop=True)

    df["activity_label"]     = df["activity_label"].fillna(0).astype(int)
    df["alert_level"]        = df["alert_level"].fillna("OK")
    df["activity_intensity"] = df["activity_intensity"].fillna("?")
    return df


def latest_per_subject(df):
    if df.empty:
        return df
    return df.sort_values("window_start").groupby("subject_id").last().reset_index()


@st.cache_data(ttl=DASHBOARD_REFRESH_SECONDS)
def load_data_full() -> pd.DataFrame:
    """Carica tutti i Parquet senza filtro eta -- usato per il confronto soggetti."""
    files = glob.glob(os.path.join(OUTPUT_PATH, "**", "*.parquet"), recursive=True)
    if not files:
        return pd.DataFrame()
    dfs = []
    for f in sorted(files)[-80:]:
        try:
            dfs.append(pd.read_parquet(f))
        except Exception:
            pass
    if not dfs:
        return pd.DataFrame()
    df = pd.concat(dfs, ignore_index=True)
    if "window_start" in df.columns and "subject_id" in df.columns:
        df = df.drop_duplicates(subset=["window_start", "subject_id"], keep="last")
    df = df.sort_values("window_start").reset_index(drop=True)
    if not df.empty and "window_start" in df.columns:
        ws = pd.to_datetime(df["window_start"])
        if ws.dt.tz is not None:
            ws = ws.dt.tz_localize(None)
        now_local  = pd.Timestamp.now()
        last_ts    = ws.max()
        diff_hours = round((now_local - last_ts).total_seconds() / 3600)
        if 1 <= diff_hours <= 3:
            ws = ws + pd.Timedelta(hours=diff_hours)
        df["window_start"] = ws
    df["activity_label"]     = df["activity_label"].fillna(0).astype(int)
    df["alert_level"]        = df["alert_level"].fillna("OK")
    df["activity_intensity"] = df["activity_intensity"].fillna("?")
    return df


# ─────────────────────────────────────────────────────────────────────────────
# GRAFICI
# ─────────────────────────────────────────────────────────────────────────────

def chart_acc(df):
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


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────

def render_sidebar(df):
    with st.sidebar:
        st.markdown('<div class="sidebar-hd">Parametri</div>',
                    unsafe_allow_html=True)

        subjects  = sorted(df["subject_id"].unique()) if not df.empty else [0]
        max_real  = max((s for s in subjects if s <= 10), default=10)
        def subj_label(s):
            icon = "👤" if s <= max_real else "🤖"
            kind = "reale" if s <= max_real else "sintetico"
            return f"{icon}  Soggetto {s}  ({kind})"
        selected = st.selectbox("Soggetto monitorato",
                                options=subjects, format_func=subj_label)

        st.divider()
        time_win = st.slider("Finestra (s)", 10, 300, 60, 10)

        st.divider()
        # Tutti i grafici sempre visibili per evitare bug di rendering
        show_acc   = True
        show_gyro  = True
        show_axes  = True
        show_sym   = True
        show_radar = True

        st.divider()
        auto_ref = st.checkbox("Auto-refresh  (2 s)", value=True)

        st.divider()
        st.markdown(
            '<p style="font-family:\'IBM Plex Mono\',monospace;font-size:.62rem;'
            'color:#6a6258;line-height:1.8">'
            'MHEALTH Monitor v2.3<br>'
            'Spark Structured Streaming<br>'
            'UCI MHEALTH Dataset · 50 Hz</p>',
            unsafe_allow_html=True)

    return selected, time_win, show_acc, show_gyro, show_axes, show_sym, show_radar, auto_ref


# ─────────────────────────────────────────────────────────────────────────────
# KPI ROW
# ─────────────────────────────────────────────────────────────────────────────

def render_kpis(latest, df_s):
    ankle = float(latest.get("ankle_acc_rms_mean", 0) or 0)
    wrist = float(latest.get("wrist_acc_rms_mean", 0) or 0)
    a_gyr = float(latest.get("ankle_gyr_mag_mean", 0) or 0)
    w_gyr = float(latest.get("wrist_gyr_mag_mean", 0) or 0)
    alert = str(latest.get("alert_level", "OK") or "OK")
    intns = str(latest.get("activity_intensity", "—") or "—")
    n_smp = int(latest.get("sample_count", 0) or 0)
    from config import WINDOW_DURATION
    hz    = n_smp / max(int(WINDOW_DURATION.split()[0]), 1)

    # colore/classe per ogni cella
    def alert_cls(a):
        return {"OK":"ok","BASSO":"","MEDIO":"active","ALTO":"warn","CRITICO":"warn"}.get(a,"")
    def int_cls(i):
        return {"Riposo":"","Leggera":"","Moderata":"active","Intensa":"warn"}.get(i,"")
    def val_cls(a):
        return {"OK":"green","BASSO":"","MEDIO":"amber","ALTO":"red","CRITICO":"red"}.get(a,"dim")

    cells = [
        ("ACC. CAVIGLIA", f"{ankle:.2f}", "m/s²", "active", "amber"),
        ("ACC. POLSO",    f"{wrist:.2f}", "m/s²", "",        ""),
        ("GYRO CAVIGLIA", f"{a_gyr:.0f}", "deg/s","",        "amber"),
        ("GYRO POLSO",    f"{w_gyr:.0f}", "deg/s","",        ""),
        ("INTENSITÀ",     intns,          "",      int_cls(intns), "amber" if intns in ("Moderata","Intensa") else ""),
        ("ALERT",         alert,          f"~{hz:.0f} Hz", alert_cls(alert), val_cls(alert)),
    ]

    html = '<div class="kpi-row">'
    for lbl, val, unit, cell_cls, val_cls_str in cells:
        html += (
            f'<div class="kpi-cell {cell_cls}">'
            f'  <div class="kpi-lbl">{lbl}</div>'
            f'  <div class="kpi-val {val_cls_str}">{val}</div>'
            f'  <div class="kpi-unit">{unit}</div>'
            f'</div>'
        )
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)


def render_activity_banner(latest):
    act_id = int(latest.get("activity_label", 0) or 0)
    act_nm = ACTIVITY_MAP.get(act_id, "—").upper()
    icons  = {0:"—",1:"🧍",2:"🪑",3:"🛌",4:"🚶",5:"🪜",
              6:"🤸",7:"🙆",8:"🏋️",9:"🚴",10:"🏃",11:"🏃‍♂️",12:"⬆️"}
    icon   = icons.get(act_id, "—")
    st.markdown(
        f'<div class="act-strip">'
        f'  <span class="act-icon">{icon}</span>'
        f'  <div>'
        f'    <div class="act-meta">Attività corrente</div>'
        f'    <div class="act-name">{act_nm}</div>'
        f'  </div>'
        f'</div>',
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
# TABELLA CONFRONTO SOGGETTI
# ─────────────────────────────────────────────────────────────────────────────

def render_confronto(latest_all: pd.DataFrame):
    show_cols = ["subject_id","activity_name","alert_level","anomaly_score",
                 "activity_intensity","ankle_acc_rms_mean","wrist_acc_rms_mean",
                 "ankle_gyr_mag_mean","wrist_gyr_mag_mean"]
    avail = [c for c in show_cols if c in latest_all.columns]
    if not avail:
        st.markdown('<div class="no-alert">Nessun dato disponibile</div>',
                    unsafe_allow_html=True)
        return

    df = latest_all[avail].copy()

    headers = {
        "subject_id":          "Soggetto",
        "activity_name":       "Attività",
        "alert_level":         "Alert",
        "anomaly_score":       "Score",
        "activity_intensity":  "Intensità",
        "ankle_acc_rms_mean":  "Acc cav.",
        "wrist_acc_rms_mean":  "Acc pol.",
        "ankle_gyr_mag_mean":  "Gyro cav.",
        "wrist_gyr_mag_mean":  "Gyro pol.",
    }

    alert_badge = {
        "OK":      ('<span style="color:#7ab86c;font-family:IBM Plex Mono,monospace;'
                    'font-size:.72rem">OK</span>'),
        "BASSO":   ('<span style="color:#a09888;font-family:IBM Plex Mono,monospace;'
                    'font-size:.72rem">BASSO</span>'),
        "MEDIO":   ('<span style="color:#e8920a;font-family:IBM Plex Mono,monospace;'
                    'font-size:.72rem;background:rgba(232,146,10,.12);padding:1px 7px;'
                    'border-radius:2px">MEDIO</span>'),
        "ALTO":    ('<span style="color:#e07060;font-family:IBM Plex Mono,monospace;'
                    'font-size:.72rem;background:rgba(200,64,46,.15);padding:1px 7px;'
                    'border-radius:2px">ALTO</span>'),
        "CRITICO": ('<span style="color:#c8402e;font-family:IBM Plex Mono,monospace;'
                    'font-size:.72rem;background:rgba(200,64,46,.25);padding:1px 7px;'
                    'border-radius:2px;border:1px solid #c8402e">CRITICO</span>'),
    }
    int_color = {"Riposo":"#a09888","Leggera":"#d8d0bc",
                 "Moderata":"#e8920a","Intensa":"#c8402e"}
    score_color = lambda s: "#7ab86c" if s < 10 else "#e8920a" if s < 25 else "#c8402e"

    # Header
    th_style = ("padding:8px 14px;text-align:left;font-family:'IBM Plex Mono',monospace;"
                "font-size:.68rem;color:#6a6258;text-transform:uppercase;"
                "letter-spacing:.1em;border-bottom:1px solid rgba(232,146,10,.18);"
                "white-space:nowrap;background:#141510")
    head_html = "".join(
        f'<th style="{th_style}">{headers.get(c, c)}</th>'
        for c in avail
    )

    # Righe
    td_base = ("padding:9px 14px;border-bottom:1px solid rgba(200,191,168,.07);"
               "font-size:.84rem;white-space:nowrap;")
    rows_html = ""
    for i, (_, row) in enumerate(df.iterrows()):
        row_bg = "background:#1c1d17" if i % 2 == 0 else "background:#141510"
        cells = ""
        for c in avail:
            val = row[c]
            if c == "subject_id":
                label = f"👤 {int(val)}" if int(val) <= 10 else f"🤖 {int(val)}"
                cells += (f'<td style="{td_base}font-family:IBM Plex Mono,monospace;'
                          f'color:#d8d0bc;{row_bg}">{label}</td>')
            elif c == "alert_level":
                badge = alert_badge.get(str(val), str(val))
                cells += f'<td style="{td_base}{row_bg}">{badge}</td>'
            elif c == "anomaly_score":
                sc = int(val or 0)
                sc_c = score_color(sc)
                cells += (
                    f'<td style="{td_base}{row_bg}">'
                    f'<div style="display:flex;align-items:center;gap:8px">'
                    f'<div style="width:52px;height:4px;background:#242520;'
                    f'border-radius:2px;overflow:hidden">'
                    f'<div style="width:{sc}%;height:100%;background:{sc_c};'
                    f'border-radius:2px"></div></div>'
                    f'<span style="font-family:IBM Plex Mono,monospace;'
                    f'color:{sc_c};font-size:.78rem">{sc}</span>'
                    f'</div></td>'
                )
            elif c == "activity_intensity":
                col = int_color.get(str(val), "#a09888")
                cells += (f'<td style="{td_base}color:{col};{row_bg}">{val}</td>')
            elif c == "activity_name":
                cells += (f'<td style="{td_base}color:#d8d0bc;{row_bg}">{val}</td>')
            elif isinstance(val, float):
                cells += (f'<td style="{td_base}font-family:IBM Plex Mono,monospace;'
                           f'color:#a09888;{row_bg}">{val:.2f}</td>')
            else:
                cells += f'<td style="{td_base}color:#a09888;{row_bg}">{val}</td>'
        rows_html += (
            f'<tr style="transition:background .12s" '
            f'onmouseover="this.style.background=&quot;#242520&quot;" '
            f'onmouseout="this.style.background=&quot;&quot;">'
            f'{cells}</tr>'
        )

    html = (
        f'<div style="overflow-x:auto;border:1px solid rgba(200,191,168,.10);'
        f'border-radius:3px;margin-top:4px">'
        f'<table style="width:100%;border-collapse:collapse">'
        f'<thead><tr>{head_html}</tr></thead>'
        f'<tbody>{rows_html}</tbody>'
        f'</table></div>'
    )
    st.markdown(html, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# TABELLA ALERT
# ─────────────────────────────────────────────────────────────────────────────

def render_alerts(df_s):
    alerts = df_s[df_s["alert_level"] != "OK"].tail(15).copy()
    if alerts.empty:
        st.markdown('<div class="no-alert">— nessuna anomalia rilevata</div>',
                    unsafe_allow_html=True)
        return

    badge_cls = {"BASSO":"badge-basso","MEDIO":"badge-medio",
                 "ALTO":"badge-alto","CRITICO":"badge-critico"}
    score_color = lambda s: (
        "#6aaa5e" if s < 10 else "#e8920a" if s < 25 else "#c0392b"
    )

    rows = ""
    for _, r in alerts.iterrows():
        ts    = pd.to_datetime(r["window_start"]).strftime("%H:%M:%S")
        lvl   = r["alert_level"]
        sc    = int(r.get("anomaly_score", 0) or 0)
        sc_c  = score_color(sc)
        bclass = badge_cls.get(lvl, "badge-basso")
        rows += (
            f'<div class="alert-row">'
            f'  <span class="alert-time">{ts}</span>'
            f'  <span class="alert-badge {bclass}">{lvl}</span>'
            f'  <span class="alert-msg">{r.get("alert_message","—")}</span>'
            f'  <span class="alert-act">{r.get("activity_name","—")}</span>'
            f'  <div class="score-bar">'
            f'    <div class="score-fill" style="width:{sc}%;background:{sc_c}"></div>'
            f'  </div>'
            f'</div>'
        )
    st.markdown(f'<div class="alert-box">{rows}</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

def main():
    df_all = load_data()
    (selected, time_win, show_acc, show_gyro,
     show_axes, show_sym, show_radar, auto_ref) = render_sidebar(df_all)

    # ── Fix duplicazione Streamlit: rileva cambi checkbox e forza rerun ───
    # Streamlit ha un bug con re-rendering di contenuto condizionale complesso.
    # Quando le checkbox cambiano, forziamo un rerun completo della pagina
    # per pulire il DOM e prevenire duplicazioni di sezioni.
    _prev_state = st.session_state.get('_prev_checks', {})
    _curr_state = {
        'acc': show_acc, 'gyro': show_gyro, 'axes': show_axes,
        'sym': show_sym, 'radar': show_radar
    }
    if _prev_state != _curr_state and _prev_state:  # solo dopo il primo render
        st.session_state['_prev_checks'] = _curr_state
        st.rerun()
    st.session_state['_prev_checks'] = _curr_state

    # ── Header ──────────────────────────────────────────────────────────
    now    = datetime.now().strftime("%H:%M:%S")
    live   = not df_all.empty
    dot    = '<span class="live-dot"></span>' if live else ""
    status = "LIVE" if live else "STANDBY"
    st.markdown(
        f'<div class="hdr">'
        f'  <div class="hdr-title">{dot}MHEALTH Body Sensor Monitor</div>'
        f'  <div style="display:flex;justify-content:space-between;align-items:flex-end">'
        f'    <div class="hdr-sub">'
        f'      Spark Structured Streaming  ·  Body Sensor Network  ·  Anomaly Detection'
        f'    </div>'
        f'    <div class="hdr-meta">{status}  ·  {now}  ·  {len(df_all):,} finestre</div>'
        f'  </div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # ── Attesa dati ──────────────────────────────────────────────────────
    if df_all.empty:
        st.markdown(
            '<div style="padding:80px 0;text-align:center">'
            '<div style="font-family:\'IBM Plex Mono\',monospace;color:#6a6258;'
            'font-size:.85rem;letter-spacing:.08em">'
            'IN ATTESA DATI STREAM<br>'
            '<span style="font-size:.72rem;margin-top:8px;display:block">'
            'avviare 1_data_generator.py  →  2_spark_processor.py</span>'
            '</div></div>',
            unsafe_allow_html=True,
        )
        if auto_ref:
            time.sleep(DASHBOARD_REFRESH_SECONDS)
            st.rerun()
        return

    # ── Filtro soggetto + finestra ────────────────────────────────────────
    df_s = df_all[df_all["subject_id"] == selected].copy()
    if not df_s.empty:
        cutoff = df_s["window_start"].max() - pd.Timedelta(seconds=time_win)
        df_s   = df_s[df_s["window_start"] >= cutoff]
    # latest_all usa tutti i dati su disco (senza filtro eta)
    # cosi la tabella confronto mostra TUTTI i soggetti visti nella sessione
    df_full    = load_data_full()
    latest_all = latest_per_subject(df_full if not df_full.empty else df_all)
    ldf        = latest_all[latest_all["subject_id"] == selected]
    latest     = ldf.iloc[0] if not ldf.empty else pd.Series()
    tail       = df_s.tail(MAX_HISTORY_POINTS)

    # ── KPI + attività ────────────────────────────────────────────────────
    if not latest.empty:
        render_kpis(latest, df_s)
        render_activity_banner(latest)

    st.divider()

    # ── Grafici principali — tutto verticale, niente st.columns ─────────────
    # st.columns causa duplicazione/ghost quando le colonne si svuotano
    # per via delle checkbox. Tutto in sequenza verticale è stabile.
    # Radar + Distribuzione attività vengono affiancati via CSS (non Streamlit).

    _has_acc  = not tail.empty and "ankle_acc_rms_mean" in tail.columns
    _has_gyro = not tail.empty and "ankle_gyr_mag_mean" in tail.columns
    _has_axes = not tail.empty and "alx_mean" in tail.columns
    _has_sym  = not tail.empty and "movement_symmetry_mean" in tail.columns

    if show_acc and _has_acc:
        st.markdown('<div class="sec-head">Accelerometro RMS</div>',
                    unsafe_allow_html=True)
        st.plotly_chart(chart_acc(tail), use_container_width=True)

    if show_gyro and _has_gyro:
        st.markdown('<div class="sec-head">Giroscopio</div>',
                    unsafe_allow_html=True)
        st.plotly_chart(chart_gyro(tail), use_container_width=True)

    if show_axes and _has_axes:
        st.markdown('<div class="sec-head">Dettaglio assi sensori</div>',
                    unsafe_allow_html=True)
        ax = st.selectbox(
            "Sensore",
            ["ankle_acc","wrist_acc","ankle_gyr","wrist_gyr"],
            format_func=lambda x: {
                "ankle_acc":"Accelerometro caviglia  (alx / aly / alz)",
                "wrist_acc":"Accelerometro polso     (arx / ary / arz)",
                "ankle_gyr":"Giroscopio caviglia     (glx / gly / glz)",
                "wrist_gyr":"Giroscopio polso        (grx / gry / grz)",
            }[x], label_visibility="collapsed",
        )
        st.plotly_chart(chart_axes(tail, ax), use_container_width=True)

    if show_sym and _has_sym:
        st.markdown('<div class="sec-head">Simmetria movimento</div>',
                    unsafe_allow_html=True)
        st.plotly_chart(chart_symmetry(tail), use_container_width=True)

    # ── Radar — opzionale ───────────────────────────────────────────────
    if show_radar and not latest.empty:
        st.markdown('<div class="sec-head">Radar intensità</div>',
                    unsafe_allow_html=True)
        st.plotly_chart(chart_radar(latest), use_container_width=True)

    # ── Distribuzione attività — sempre visibile ─────────────────────────
    st.markdown('<div class="sec-head">Distribuzione attività</div>',
                unsafe_allow_html=True)
    st.plotly_chart(chart_activity_bar(df_s), use_container_width=True)

    st.divider()

    # ── Timeline anomalie ─────────────────────────────────────────────────
    st.markdown('<div class="sec-head">Anomaly Score — Timeline</div>',
                unsafe_allow_html=True)
    st.plotly_chart(chart_anomaly(tail), use_container_width=True)

    # ── Tabella alert ─────────────────────────────────────────────────────
    st.markdown('<div class="sec-head">Alert rilevati</div>',
                unsafe_allow_html=True)
    render_alerts(df_s)

    # ── Confronto soggetti ────────────────────────────────────────────────
    with st.expander("Confronto tutti i soggetti", expanded=False):
        render_confronto(latest_all)

    # ── Refresh ───────────────────────────────────────────────────────────
    if auto_ref:
        time.sleep(DASHBOARD_REFRESH_SECONDS)
        st.rerun()


if __name__ == "__main__":
    main()
