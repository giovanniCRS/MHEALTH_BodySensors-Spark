"""
=============================================================================
3_dashboard.py  —  MHEALTH Body Sensor Monitor
=============================================================================
Avvio:  python -m streamlit run 3_dashboard.py   →   http://localhost:8501

Architettura modulare:
  - dashboard/styles.py       → CSS e visual styling
  - dashboard/data.py         → Data loading & preprocessing
  - dashboard/charts.py       → Grafici Plotly
  - dashboard/components.py   → UI components (KPI, banner, tabelle)
=============================================================================
"""

import os
import sys
import time
import warnings
warnings.filterwarnings("ignore")

import streamlit as st
import pandas as pd
from datetime import datetime

# Aggiungi directory corrente al path per gli import
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import configurazione
from config import (
    DASHBOARD_REFRESH_SECONDS,
    MAX_HISTORY_POINTS,
)

# Import moduli dashboard
from dashboard.styles import inject_styles
from dashboard.data import load_data, load_data_full, latest_per_subject
from dashboard.charts import (
    chart_acc, chart_gyro, chart_axes,
    chart_anomaly, chart_activity_bar,
    chart_radar, chart_symmetry
)
from dashboard.components import (
    render_sidebar, render_header,
    render_kpis, render_activity_banner,
    render_section_header, render_alerts,
    render_confronto
)


# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURAZIONE PAGINA
# ─────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="MHEALTH Monitor",
    page_icon="⬡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inietta CSS
inject_styles()


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

def main():
    """Main dashboard loop."""
    
    # Carica dati
    df_all = load_data()
    
    # Render sidebar e ottieni parametri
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
