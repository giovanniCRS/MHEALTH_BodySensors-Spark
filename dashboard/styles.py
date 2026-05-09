"""
styles.py — CSS and visual styling for MHEALTH Dashboard
"""

import streamlit as st


def inject_styles():
    """Inject all CSS styles into Streamlit app."""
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
  background: #141510 !important;
  border-right: 1px solid rgba(200,191,168,0.10) !important;
}

/* Bottone riapertura sidebar quando è chiusa */
[data-testid="collapsedControl"] {
  position: fixed !important;
  left: 0 !important;
  top: 50% !important;
  transform: translateY(-50%) !important;
  z-index: 1000 !important;
  background: #e8920a !important;
  color: #0e0f0d !important;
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
  background: #b87318 !important;
  padding-right: 12px !important;
  transition: all 0.2s ease !important;
}
[data-testid="collapsedControl"] svg {
  fill: #0e0f0d !important;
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
  color: #a09888 !important;
  font-size: .8rem !important;
  font-family: 'IBM Plex Sans', sans-serif !important;
}
div[data-testid="stCheckbox"] p {
  font-family: 'IBM Plex Sans', sans-serif !important;
  font-size: .85rem !important;
  color: #d8d0bc !important;
}

/* Selectbox — contenitore e testo selezionato */
div[data-testid="stSelectbox"] > div > div,
div[data-testid="stSelectbox"] > div > div > div {
  background: #1c1d17 !important;
  border-color: rgba(200,191,168,0.10) !important;
  color: #d8d0bc !important;
  font-family: 'IBM Plex Sans', sans-serif !important;
  font-size: .85rem !important;
  cursor: default !important;
}
div[data-testid="stSelectbox"] svg { color: #a09888 !important; }
/* Cursore freccia su tutta la sidebar tranne bottoni cliccabili */
[data-testid="stSidebar"] * { cursor: default !important; }
[data-testid="stSidebar"] button { cursor: pointer !important; }
[data-baseweb="select"] > div { cursor: pointer !important; }

/* Dropdown aperto (lista opzioni) */
[data-baseweb="popover"],
[data-baseweb="popover"] ul,
[data-baseweb="menu"] {
  background: #242520 !important;
  border: 1px solid rgba(200,191,168,0.10) !important;
  border-radius: 3px !important;
}
[data-baseweb="menu"] li,
[data-baseweb="option"] {
  background: #242520 !important;
  color: #d8d0bc !important;
  font-family: 'IBM Plex Sans', sans-serif !important;
  font-size: .85rem !important;
}
[data-baseweb="option"]:hover,
[data-baseweb="menu"] li:hover {
  background: #1c1d17 !important;
  color: #ede8df !important;
}
[aria-selected="true"][data-baseweb="option"] {
  background: #4a3210 !important;
  color: #e8920a !important;
}

/* Expander */
[data-testid="stExpander"] {
  background: #141510 !important;
  border: 1px solid rgba(200,191,168,0.10) !important;
  border-radius: 3px !important;
}
[data-testid="stExpander"] summary {
  color: #a09888 !important;
  font-family: 'IBM Plex Sans', sans-serif !important;
  font-size: .85rem !important;
}
[data-testid="stExpander"] summary:hover {
  color: #d8d0bc !important;
}
[data-testid="stExpander"] svg {
  color: #6a6258 !important;
}

/* Divider */
hr[data-testid="stDivider"] {
  border-color: rgba(200,191,168,0.10) !important;
}

[data-testid="stDataFrame"] {
  background: #141510 !important;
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
::-webkit-scrollbar-track { background: #0e0f0d; }
::-webkit-scrollbar-thumb { background: #6a6258; border-radius: 2px; }
</style>
""", unsafe_allow_html=True)
