"""
data.py — Data loading and preprocessing for MHEALTH Dashboard
"""

import os
import glob
import pandas as pd
import streamlit as st

from config import OUTPUT_PATH, DASHBOARD_REFRESH_SECONDS


# Ignora Parquet più vecchi di questo numero di ore — evita di mostrare
# dati di sessioni precedenti quando si riavvia l'applicazione.
MAX_DATA_AGE_HOURS = 2


@st.cache_data(ttl=DASHBOARD_REFRESH_SECONDS)
def load_data() -> pd.DataFrame:
    """
    Carica gli ultimi 80 file Parquet e filtra per MAX_DATA_AGE_HOURS.
    Applica timezone correction automatica.
    """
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
    """Restituisce l'ultima finestra per ogni soggetto."""
    if df.empty:
        return df
    return df.sort_values("window_start").groupby("subject_id").last().reset_index()


@st.cache_data(ttl=DASHBOARD_REFRESH_SECONDS)
def load_data_full() -> pd.DataFrame:
    """
    Carica tutti i Parquet senza filtro eta -- usato per il confronto soggetti.
    """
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
