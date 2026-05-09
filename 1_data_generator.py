"""
=============================================================================
1_data_generator.py — Generatore sintetico di stream da dataset MHEALTH
=============================================================================
Legge mhealth_raw_data.csv, genera soggetti sintetici con rumore gaussiano
e invia tutto su socket TCP come stream JSON a 500+ campioni/s.

Avvio:  python 1_data_generator.py
=============================================================================
"""

import socket
import time
import threading
import pandas as pd
import numpy as np
import json
import sys
import os
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import (
    DATA_PATH, SOCKET_HOST, SOCKET_PORT,
    SENSOR_COLS, ALL_COLUMNS, ACTIVITY_MAP,
    STREAM_SPEED_HZ, PLAYBACK_SPEED,
)


# =============================================================================
# 1. Caricamento dataset
# =============================================================================

def load_dataset(path: str) -> pd.DataFrame:
    """
    Carica il CSV gestendo il separatore a virgola e pulendo i dati testuali.
    """
    print(f"[Generator] Caricamento: {path}")
    
    # MODIFICA: Forziamo il separatore a virgola
    df = pd.read_csv(path, sep=',', header=0, engine='python')

    # Normalizza i nomi colonna
    df.columns = [c.strip() for c in df.columns]

    # Verifica colonne mancanti (già presente nel tuo script)
    missing = [c for c in ALL_COLUMNS if c not in df.columns]
    if missing:
        col_map = {c.lower(): c for c in df.columns}
        rename = {}
        for c in missing:
            if c.lower() in col_map:
                rename[col_map[c.lower()]] = c
        if rename:
            df = df.rename(columns=rename)

    # --- NUOVA PARTE DI PULIZIA ---
    # Rimuove righe totalmente vuote
    df = df.dropna(subset=['Activity', 'subject']).copy()

    # Pulisce la colonna 'subject': trasforma "subject1" in "1"
    df['subject'] = df['subject'].astype(str).str.extract('(\d+)').fillna(0).astype(int)
    
    # Assicura che Activity sia numerico
    df['Activity'] = pd.to_numeric(df['Activity'], errors='coerce').fillna(0).astype(int)
    # ------------------------------

    # Mantieni solo le colonne necessarie
    df = df[ALL_COLUMNS].copy()

    n_subjects    = df["subject"].nunique()
    n_activities  = df["Activity"].nunique()
    print(f"[Generator] Caricati {len(df):,} campioni | "
          f"{n_subjects} soggetti reali | {n_activities} attività")
    return df


# =============================================================================
# 2. Generazione sintetica: nuovi soggetti dal dataset reale
# =============================================================================

def make_synthetic_subject(df: pd.DataFrame, new_subject_id: int,
                            base_subject_id: int = None,
                            noise_fraction: float = 0.05) -> pd.DataFrame:
    """
    Crea un soggetto sintetico partendo dai dati di un soggetto reale.

    Tecnica:
    - Rumore gaussiano proporzionale alla std del segnale
    - Fattore di scala casuale per simulare corporatura diversa
    - Offset casuale per simulare bias di montaggio sensore
    """
    rng = np.random.default_rng(seed=new_subject_id * 137)

    # Scegli il soggetto base (casuale se non specificato)
    if base_subject_id is None:
        base_subject_id = rng.choice(df["subject"].unique())

    base = df[df["subject"] == base_subject_id].copy()

    syn = base.copy()
    for col in SENSOR_COLS:
        std    = base[col].std()
        if std < 1e-9:
            continue
        scale  = rng.uniform(0.90, 1.10)          # ±10% variazione corporatura
        offset = rng.normal(0, std * 0.04)         # piccolo bias sensore
        noise  = rng.normal(0, std * noise_fraction, size=len(base))
        syn[col] = base[col] * scale + offset + noise

    syn["subject"] = new_subject_id
    return syn.reset_index(drop=True)


# =============================================================================
# 3. Server TCP streaming
# =============================================================================

class MHealthStreamServer:

    def __init__(self, df: pd.DataFrame, n_extra_synthetic: int = 2):
        self.base_df = df
        self.delay   = 1.0 / (STREAM_SPEED_HZ * PLAYBACK_SPEED)
        self._build_pool(n_extra_synthetic)

    def _build_pool(self, n_extra: int):
        """
        Pool soggetti:
        - Tutti i soggetti reali presenti nel CSV
        - N soggetti sintetici aggiuntivi (ID > max reale)
        """
        real_subjects = sorted(self.base_df["subject"].unique())
        max_id        = max(real_subjects)

        pool = []
        for sid in real_subjects:
            chunk = self.base_df[self.base_df["subject"] == sid].copy()
            pool.append(chunk)

        for i in range(1, n_extra + 1):
            new_id     = max_id + i
            noise_lvl  = 0.04 + i * 0.02
            syn        = make_synthetic_subject(
                self.base_df, new_id, noise_fraction=noise_lvl
            )
            pool.append(syn)
            print(f"[Generator] Soggetto sintetico {new_id} creato "
                  f"({len(syn):,} campioni, noise={noise_lvl:.0%})")

        self.pool = pool
        total = sum(len(s) for s in pool)
        print(f"[Generator] Pool totale: {len(pool)} soggetti, {total:,} campioni")

    def _make_record(self, row: pd.Series) -> str:
        """Converte una riga DataFrame in stringa JSON."""
        activity_id = int(row["Activity"])
        record = {
            "timestamp":      datetime.utcnow().isoformat(),
            "subject_id":     int(row["subject"]),
            "activity_label": activity_id,
            "activity_name":  ACTIVITY_MAP.get(activity_id, "?"),
        }
        for col in SENSOR_COLS:
            record[col] = round(float(row[col]), 6)
        return json.dumps(record) + "\n"

    def _stream_interleaved(self, conn: socket.socket):
        """
        Invia campioni in modo interleaved tra tutti i soggetti:
        un campione per soggetto a turno, in loop continuo.
        """
        iterators = [df.iterrows() for df in self.pool]
        active    = list(range(len(iterators)))
        sent      = 0

        print(f"[Generator] Streaming {len(active)} soggetti in parallelo...")

        while True:
            exhausted = []
            for i in active:
                try:
                    _, row = next(iterators[i])
                    line   = self._make_record(row)
                    conn.sendall(line.encode("utf-8"))
                    sent  += 1
                    time.sleep(max(0.002, self.delay / len(active)))

                    if sent % 10_000 == 0:
                        print(f"[Generator] {sent:,} campioni inviati")

                except StopIteration:
                    exhausted.append(i)
                except (BrokenPipeError, ConnectionResetError, OSError) as e:
                    print(f"[Generator] Connessione persa: {e}")
                    print("[Generator] In attesa di nuova connessione...")
                    return  # Torna a run() che riaccetta connessioni

            # Riavvia i soggetti esauriti (loop infinito per demo)
            for i in exhausted:
                active.remove(i)
            if not active:
                print("[Generator] Ciclo completato, ripartenza...")
                iterators = [df.iterrows() for df in self.pool]
                active    = list(range(len(iterators)))

    def run(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind((SOCKET_HOST, SOCKET_PORT))
            srv.listen(1)

            print(f"\n{'='*60}")
            print(f"  MHEALTH Stream Generator")
            print(f"{'='*60}")
            print(f"  Socket  : {SOCKET_HOST}:{SOCKET_PORT}")
            print(f"  Velocità: {STREAM_SPEED_HZ * PLAYBACK_SPEED} campioni/s")
            print(f"  Soggetti: {len(self.pool)}")
            print(f"{'='*60}")
            print(f"\n  Aspettando connessione Spark...\n")

            while True:
                conn, addr = srv.accept()
                print(f"[Generator] Spark connesso da {addr}")
                t = threading.Thread(
                    target=self._stream_interleaved,
                    args=(conn,),
                    daemon=True,
                )
                t.start()


# =============================================================================
# Entry point
# =============================================================================

if __name__ == "__main__":
    if not os.path.exists(DATA_PATH):
        print(f"\n[ERRORE] File non trovato: '{DATA_PATH}'")
        print(f"  Percorso assoluto atteso: {os.path.abspath(DATA_PATH)}")
        print(f"  Assicurati che il CSV sia in: {os.path.abspath('data/')}\n")
        sys.exit(1)

    df  = load_dataset(DATA_PATH)
    srv = MHealthStreamServer(df, n_extra_synthetic=2)
    srv.run()
