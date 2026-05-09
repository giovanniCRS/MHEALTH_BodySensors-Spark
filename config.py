# =============================================================================
# config.py — Configurazione centralizzata MHEALTH Streaming
# Colonne CSV: alx,aly,alz,glx,gly,glz,arx,ary,arz,grx,gry,grz,Activity,subject
# =============================================================================

# --- Percorsi ---
DATA_PATH       = "data/mhealth_raw_data.csv"
OUTPUT_PATH     = "output/streaming"
CHECKPOINT_PATH = "output/checkpoint"

# --- Socket TCP ---
SOCKET_HOST = "localhost"
SOCKET_PORT = 9999

# --- Velocità stream ---
STREAM_SPEED_HZ = 50      # Frequenza reale dataset (50 Hz)
PLAYBACK_SPEED  = 10      # Moltiplicatore velocità (10 = 500 campioni/s)

# --- Finestre Spark Structured Streaming ---
WINDOW_DURATION  = "4 seconds"
SLIDE_DURATION   = "2 seconds"
TRIGGER_INTERVAL = "2 seconds"

# --- Colonne sensore (esattamente come nel CSV, senza Activity e subject) ---
SENSOR_COLS = [
    "alx", "aly", "alz",   # Accelerometro caviglia sinistra  (m/s²)
    "glx", "gly", "glz",   # Giroscopio caviglia sinistra     (deg/s)
    "arx", "ary", "arz",   # Accelerometro polso destro       (m/s²)
    "grx", "gry", "grz",   # Giroscopio polso destro          (deg/s)
]

# Tutte le colonne (CSV header completo)
ALL_COLUMNS = SENSOR_COLS + ["Activity", "subject"]

# --- Soglie fisiologiche per anomaly detection ---
THRESHOLDS = {
    "ankle_acc_rms_max":      30.0,   # m/s²   — caduta/impatto caviglia
    "wrist_acc_rms_max":      25.0,   # m/s²   — impatto/tremore polso
    "ankle_gyr_mag_max":     400.0,   # deg/s  — rotazione eccessiva caviglia
    "wrist_gyr_mag_max":     350.0,   # deg/s  — rotazione eccessiva polso
    "asymmetry_ratio_max":     8.0,   # rapporto RMS caviglia/polso anomalo
    "zscore_threshold":        3.5,   # deviazioni standard dalla media
}

# --- Mappa label attività ---
ACTIVITY_MAP = {
    0:  "Null / Transizione",
    1:  "In piedi fermo",
    2:  "Seduto",
    3:  "Sdraiato",
    4:  "Camminata",
    5:  "Salita scale",
    6:  "Piegamento avanti",
    7:  "Elevazione braccia",
    8:  "Flessione ginocchia",
    9:  "Ciclismo",
    10: "Jogging",
    11: "Corsa",
    12: "Salti",
}

# --- Colori attività per dashboard ---
ACTIVITY_COLORS = {
    0:  "#6B7280", 1:  "#3B82F6", 2:  "#8B5CF6",
    3:  "#06B6D4", 4:  "#10B981", 5:  "#F59E0B",
    6:  "#EF4444", 7:  "#EC4899", 8:  "#F97316",
    9:  "#84CC16", 10: "#FBBF24", 11: "#DC2626", 12: "#7C3AED",
}

# --- Soglie intensità attività (basate su ankle_acc_rms) ---
INTENSITY_THRESHOLDS = [
    (1.5,  "Riposo"),
    (5.0,  "Leggera"),
    (12.0, "Moderata"),
    (999,  "Intensa"),
]

# --- Dashboard ---
DASHBOARD_REFRESH_SECONDS = 2
MAX_HISTORY_POINTS        = 300
