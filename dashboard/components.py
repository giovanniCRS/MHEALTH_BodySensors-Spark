"""
components.py — UI components for MHEALTH Dashboard
"""

import streamlit as st
import pandas as pd
from config import ACTIVITY_MAP, WINDOW_DURATION


def render_sidebar(df):
    """Render sidebar with parameters."""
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


def render_header():
    """Render page header with title."""
    st.markdown(
        '<div class="hdr">'
        '  <div class="hdr-title">MHEALTH</div>'
        '  <div class="hdr-sub">Real-Time Body Sensor Network Monitor</div>'
        '  <div class="hdr-meta">'
        '    <span class="live-dot"></span>LIVE · Spark Structured Streaming'
        '  </div>'
        '</div>',
        unsafe_allow_html=True
    )


def render_kpis(latest, df_s):
    """Render KPI row with 6 metrics."""
    ankle = float(latest.get("ankle_acc_rms_mean", 0) or 0)
    wrist = float(latest.get("wrist_acc_rms_mean", 0) or 0)
    a_gyr = float(latest.get("ankle_gyr_mag_mean", 0) or 0)
    w_gyr = float(latest.get("wrist_gyr_mag_mean", 0) or 0)
    alert = str(latest.get("alert_level", "OK") or "OK")
    intns = str(latest.get("activity_intensity", "—") or "—")
    n_smp = int(latest.get("sample_count", 0) or 0)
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
    """Render current activity banner."""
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


def render_section_header(title):
    """Render section header with decorative line."""
    st.markdown(f'<div class="sec-head">{title}</div>', unsafe_allow_html=True)


def render_alerts(df_s):
    """Render alerts table with last 15 anomalies."""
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


def render_confronto(latest_all: pd.DataFrame):
    """Render comparison table across all subjects."""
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
