"""
=============================================================================
2_spark_processor.py — Pipeline Spark Structured Streaming MHEALTH
=============================================================================
Legge lo stream JSON dal socket TCP, applica feature engineering,
calcola statistiche a finestra scorrevole e rileva anomalie.
Scrive i risultati in Parquet per la dashboard.

Avvio (dopo 1_data_generator.py):
    python 2_spark_processor.py

Spark UI: http://localhost:4040
=============================================================================
"""

import os
import sys
import glob
import threading

# configura hadoop
os.environ["HADOOP_HOME"] = "C:\\hadoop"
os.environ["hadoop.home.dir"] = "C:\\hadoop"
# Aggiunge il percorso alla variabile d'ambiente PATH per la sessione corrente
os.environ["PATH"] += os.pathsep + "C:\\hadoop\\bin"

# --- Configura Python per PySpark prima di qualsiasi import Spark ---
os.environ.setdefault("PYSPARK_PYTHON",        sys.executable)
os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)

# Su Windows: evita errori di permesso sui file temporanei
_tmp = os.path.join(os.getcwd(), "tmp", "spark")
os.makedirs(_tmp, exist_ok=True)
os.environ.setdefault("SPARK_LOCAL_DIRS", _tmp)

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import (
    StructType, StructField,
    StringType, IntegerType, DoubleType,
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import (
    SOCKET_HOST, SOCKET_PORT,
    OUTPUT_PATH, CHECKPOINT_PATH,
    SENSOR_COLS, THRESHOLDS,
    WINDOW_DURATION, SLIDE_DURATION, TRIGGER_INTERVAL,
)


# =============================================================================
# 1. Schema JSON in ingresso
# =============================================================================

def build_schema() -> StructType:
    """
    Schema dei messaggi JSON emessi dal generatore.
    Campi fissi: timestamp, subject_id, activity_label, activity_name
    Campi sensore: alx,aly,alz,glx,gly,glz,arx,ary,arz,grx,gry,grz
    """
    fields = [
        StructField("timestamp",      StringType(),  True),
        StructField("subject_id",     IntegerType(), True),
        StructField("activity_label", IntegerType(), True),
        StructField("activity_name",  StringType(),  True),
    ]
    for col in SENSOR_COLS:
        fields.append(StructField(col, DoubleType(), True))
    return StructType(fields)


# =============================================================================
# 2. Feature engineering
# =============================================================================

def add_features(df):
    """
    Aggiunge metriche derivate dai segnali grezzi.

    - RMS accelerazione caviglia  → intensità movimento gamba
    - RMS accelerazione polso     → intensità movimento braccio
    - Magnitudine giroscopio      → velocità angolare totale
    - Differenza RMS              → asimmetria caviglia/polso
    - Jerk approssimato           → variazione brusca (rilevatore caduta)
    """

    # --- Accelerazione RMS ---
    df = df.withColumn(
        "ankle_acc_rms",
        F.sqrt(F.pow("alx", 2) + F.pow("aly", 2) + F.pow("alz", 2))
    )
    df = df.withColumn(
        "wrist_acc_rms",
        F.sqrt(F.pow("arx", 2) + F.pow("ary", 2) + F.pow("arz", 2))
    )

    # --- Magnitudine giroscopio ---
    df = df.withColumn(
        "ankle_gyr_mag",
        F.sqrt(F.pow("glx", 2) + F.pow("gly", 2) + F.pow("glz", 2))
    )
    df = df.withColumn(
        "wrist_gyr_mag",
        F.sqrt(F.pow("grx", 2) + F.pow("gry", 2) + F.pow("grz", 2))
    )

    # --- Indice di simmetria movimento (caviglia vs polso) ---
    # Utile per rilevare movimenti anomali su un solo arto
    df = df.withColumn(
        "movement_symmetry",
        F.when(
            F.col("wrist_acc_rms") > 0.01,
            F.col("ankle_acc_rms") / F.col("wrist_acc_rms")
        ).otherwise(F.lit(1.0))
    )

    return df


# =============================================================================
# 3. Aggregazioni a finestra scorrevole
# =============================================================================

def build_stats(df):
    """
    Calcola statistiche per ogni soggetto in ogni finestra temporale.
    Finestra: 4s, slide: 2s → overlap del 50%.
    """

    # Colonne derivate: servono _mean, _std, _min, _max per anomaly detection
    full_stats_cols = [
        "ankle_acc_rms", "wrist_acc_rms",
        "ankle_gyr_mag", "wrist_gyr_mag",
        "movement_symmetry",
    ]
    # Assi grezzi: serve solo _mean per i grafici di dettaglio
    # Calcolare _std/_min/_max su 12 assi * 3 statistiche = 36 aggregazioni
    # inutili che gonfiano memoria e Parquet
    mean_only_cols = [
        "alx", "aly", "alz",
        "arx", "ary", "arz",
        "glx", "gly", "glz",
        "grx", "gry", "grz",
    ]

    agg = []
    for col in full_stats_cols:
        agg += [
            F.avg(col).alias(f"{col}_mean"),
            F.stddev(col).alias(f"{col}_std"),
            F.min(col).alias(f"{col}_min"),
            F.max(col).alias(f"{col}_max"),
        ]
    for col in mean_only_cols:
        agg.append(F.avg(col).alias(f"{col}_mean"))

    agg += [
        F.count("*").alias("sample_count"),
        F.first("activity_label").alias("activity_label"),
        F.first("activity_name").alias("activity_name"),
    ]

    # Il watermark e' gia' stato dichiarato su event_time nel blocco parse (run()),
    # prima di add_features(). Non va ridichiarato qui: Spark propaga il watermark
    # automaticamente attraverso la pipeline, e ridichiararlo su un DataFrame
    # gia' aggregato causerebbe un errore o lo sovrascriverebbe con un valore
    # meno conservativo (6s < 10s), annullando la protezione dalla memoria.
    stats = (
        df
        .groupBy(
            F.window("event_time", WINDOW_DURATION, SLIDE_DURATION),
            F.col("subject_id"),
        )
        .agg(*agg)
        .withColumn("window_start", F.col("window.start"))
        .withColumn("window_end",   F.col("window.end"))
        .drop("window")
    )

    return stats


# =============================================================================
# 4. Anomaly Detection
# =============================================================================

def detect_anomalies(df):
    """
    Regole fisiologiche e statistiche per identificare anomalie.

    Livelli:
      CRITICO  (score >= 40) : rischio infortunio / caduta
      ALTO     (score >= 25) : movimento anomalo
      MEDIO    (score >= 10) : instabilità segnale
      BASSO    (score  >  0) : attenzione
      OK       (score == 0)  : nessuna anomalia
    """
    th = THRESHOLDS

    # Flag singoli
    df = df.withColumn("flag_ankle_impact",
        F.col("ankle_acc_rms_max") > th["ankle_acc_rms_max"]
    )
    df = df.withColumn("flag_wrist_impact",
        F.col("wrist_acc_rms_max") > th["wrist_acc_rms_max"]
    )
    df = df.withColumn("flag_ankle_rotation",
        F.col("ankle_gyr_mag_max") > th["ankle_gyr_mag_max"]
    )
    df = df.withColumn("flag_wrist_rotation",
        F.col("wrist_gyr_mag_max") > th["wrist_gyr_mag_max"]
    )
    df = df.withColumn("flag_asymmetry",
        (F.col("movement_symmetry_max") > th["asymmetry_ratio_max"]) |
        (F.col("movement_symmetry_min") < (1.0 / th["asymmetry_ratio_max"]))
    )
    df = df.withColumn("flag_low_samples",
        F.col("sample_count") < 8
    )
    # Instabilità: std molto alta rispetto alla media
    df = df.withColumn("flag_acc_instability",
        (F.col("ankle_acc_rms_std") > F.col("ankle_acc_rms_mean") * 1.5) &
        (F.col("ankle_acc_rms_mean") > 0.1)
    )

    # Punteggio composito (0–100)
    df = df.withColumn("anomaly_score",
        (
            F.col("flag_ankle_impact").cast("int")    * 35 +
            F.col("flag_wrist_impact").cast("int")    * 25 +
            F.col("flag_ankle_rotation").cast("int")  * 20 +
            F.col("flag_wrist_rotation").cast("int")  * 15 +
            F.col("flag_asymmetry").cast("int")       * 20 +
            F.col("flag_acc_instability").cast("int") * 15 +
            F.col("flag_low_samples").cast("int")     * 5
        ).cast("int")
    )

    # Livello testuale
    df = df.withColumn("alert_level",
        F.when(F.col("anomaly_score") >= 40, "CRITICO")
         .when(F.col("anomaly_score") >= 25, "ALTO")
         .when(F.col("anomaly_score") >= 10, "MEDIO")
         .when(F.col("anomaly_score") >   0, "BASSO")
         .otherwise("OK")
    )

    # Messaggio leggibile (priorità: dal più grave)
    df = df.withColumn("alert_message",
        F.when(F.col("flag_ankle_impact"),
               F.lit("Impatto/caduta — acc. caviglia eccessiva"))
         .when(F.col("flag_wrist_impact"),
               F.lit("Impatto forte — acc. polso eccessiva"))
         .when(F.col("flag_ankle_rotation"),
               F.lit("Rotazione eccessiva caviglia"))
         .when(F.col("flag_wrist_rotation"),
               F.lit("Rotazione eccessiva polso"))
         .when(F.col("flag_asymmetry"),
               F.lit("Asimmetria movimento caviglia/polso"))
         .when(F.col("flag_acc_instability"),
               F.lit("Segnale accelerometro instabile"))
         .otherwise(F.lit("Nessuna anomalia"))
    )

    return df


# =============================================================================
# 5. Classificazione intensità attività
# =============================================================================

def classify_intensity(df):
    """
    Clasifica l'intensità in base all'acc RMS della caviglia (proxy più affidabile).
    """
    df = df.withColumn("activity_intensity",
        F.when(F.col("ankle_acc_rms_mean") < 1.5,  "Riposo")
         .when(F.col("ankle_acc_rms_mean") < 5.0,  "Leggera")
         .when(F.col("ankle_acc_rms_mean") < 12.0, "Moderata")
         .otherwise("Intensa")
    )
    return df


# =============================================================================
# 6. Pipeline principale
# =============================================================================

def create_spark() -> SparkSession:
    return (
        SparkSession.builder
        .appName("MHEALTH Body Sensor Streaming")
        # local[2]: usa solo 2 core invece di tutti — evita overhead di thread
        # che consuma memoria off-heap su stream veloci
        .master("local[2]")
        # FORZATURA PER WINDOWS (Hadoop/Winutils bypass)
        .config("spark.hadoop.fs.file.impl", "org.apache.hadoop.fs.RawLocalFileSystem")
        .config("spark.hadoop.fs.raw.getPermission", "false")
        .config("spark.hadoop.fs.local.block.size", "33554432")
        # ── Memoria e GC ────────────────────────────────────────────────────
        .config("spark.sql.shuffle.partitions",       "2")   # ridotto: stream piccolo
        .config("spark.driver.memory",                "2g")
        .config("spark.driver.maxResultSize",         "512m") # evita OOM su collect
        # Fraction di memoria Spark dedicata a execution (aggregazioni)
        # vs storage (cache). Con streaming puro non serve cache, abbassa storage.
        .config("spark.memory.fraction",              "0.7")
        .config("spark.memory.storageFraction",       "0.2")
        # GC: usa G1GC che gestisce meglio heap grandi e long-lived objects
        .config("spark.driver.extraJavaOptions",
                "-XX:+UseG1GC -XX:G1HeapRegionSize=4m "
                "-XX:+UnlockDiagnosticVMOptions -XX:InitiatingHeapOccupancyPercent=35")
        # ── Streaming state ──────────────────────────────────────────────────
        .config("spark.sql.streaming.statefulOperator.stateRebalancing.enabled", "false")
        # Memoria off-heap: Spark usa memoria fuori dall'heap JVM per
        # sort e aggregazioni. Limitarla previene OOM silenzioso su Windows.
        .config("spark.memory.offHeap.enabled",  "true")
        .config("spark.memory.offHeap.size",     "256m")
        # Checkpoint WAL: mantieni solo gli ultimi 2 batch invece di accumularli
        .config("spark.sql.streaming.minBatchesToRetain", "2")
        # ── UI e checkpoint ─────────────────────────────────────────────────
        .config("spark.ui.enabled",               "true")
        .config("spark.ui.port",                  "4040")
        .config("spark.sql.streaming.forceDeleteTempCheckpointLocation", "true")
        #aggiunte
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.ansi.enabled", "false")
        .config("spark.sql.legacy.timeParserPolicy", "LEGACY")
        .getOrCreate()
    )


def run():
    print(f"\n{'='*60}")
    print(f"  MHEALTH Spark Structured Streaming Processor")
    print(f"{'='*60}")
    print(f"  Input  : socket://{SOCKET_HOST}:{SOCKET_PORT}")
    print(f"  Output : {OUTPUT_PATH}/")
    print(f"  Window : {WINDOW_DURATION} | Slide: {SLIDE_DURATION}")
    print(f"  Spark UI: http://localhost:4040")
    print(f"{'='*60}\n")

    # ── Pulizia automatica all'avvio ──────────────────────────────────────
    # Cancella checkpoint, Parquet, metadati Spark e tmp ad ogni avvio.
    # CRITICO: deve cancellare anche _spark_metadata nella cartella output,
    # altrimenti Spark pensa di dover ripartire dall'ultimo batch della
    # sessione precedente e non scrive nulla finché non arrivano dati "futuri".
    import shutil
    _cleaned = []
    
    # Lista completa di path da pulire
    _paths_to_clean = [
        CHECKPOINT_PATH,
        os.path.join(os.getcwd(), "tmp", "spark"),
        os.path.join(OUTPUT_PATH, "_spark_metadata"),  # CRITICO su Windows
    ]
    
    for _path in _paths_to_clean:
        if os.path.exists(_path):
            try:
                shutil.rmtree(_path, ignore_errors=False)  # False per vedere errori
                _cleaned.append(_path)
            except Exception as e:
                print(f"[Startup] Warning: impossibile rimuovere {_path}: {e}")
    
    # Cancella anche i Parquet della sessione precedente
    _parquet_removed = 0
    for _f in glob.glob(os.path.join(OUTPUT_PATH, "**", "*.parquet"), recursive=True):
        try:
            os.remove(_f)
            _parquet_removed += 1
        except Exception:
            pass
    
    if _cleaned:
        print(f"[Startup] Pulizia completata: {', '.join(_cleaned)}")
    print(f"[Startup] {_parquet_removed} Parquet rimossi — partenza pulita\n")

    spark  = create_spark()
    schema = build_schema()
    spark.sparkContext.setLogLevel("WARN")

    # ── A. Lettura raw stream ─────────────────────────────────────────────
    raw = (
        spark.readStream
        .format("socket")
        .option("host", SOCKET_HOST)
        .option("port", SOCKET_PORT)
        .load()
    )

    # ── B. Parse JSON ─────────────────────────────────────────────────────
    parsed = (
        raw
        .select(F.from_json(F.col("value"), schema).alias("d"))
        .select("d.*")
        .withColumn(
            "source_time",
            F.to_timestamp("timestamp")
        )
        .withColumn(
            "event_time",
            F.current_timestamp()
        )
        .filter(F.col("event_time").isNotNull())
        .filter(F.col("subject_id").isNotNull())
        # ── WATERMARK: dichiarato qui, subito dopo event_time ─────────────
        # Deve stare il prima possibile nel piano logico Spark, prima di
        # qualsiasi trasformazione o aggregazione.
        #
        # Valore 10s = WINDOW_DURATION (4s) + SLIDE_DURATION (2s) + 4s margine.
        # Semantica: record che arrivano con piu di 10s di ritardo rispetto
        # al fronte corrente vengono scartati; Spark puo liberare dalla
        # memoria lo stato delle finestre chiuse, prevenendo OutOfMemoryError
        # su stream di lunga durata.
        .withWatermark("event_time", "10 seconds")
    )

    # ── C. Feature engineering ────────────────────────────────────────────
    enriched = add_features(parsed)

    # ── D. Windowed statistics ────────────────────────────────────────────
    stats = build_stats(enriched)

    # ── E. Anomaly detection + intensità ─────────────────────────────────
    result = detect_anomalies(stats)
    result = classify_intensity(result)

    # ── F. Output → Parquet (letto dalla dashboard) ───────────────────────
    os.makedirs(OUTPUT_PATH,     exist_ok=True)
    os.makedirs(CHECKPOINT_PATH, exist_ok=True)

    q_parquet = (
        result.writeStream
        .outputMode("append")
        .format("parquet")
        .option("path", OUTPUT_PATH)
        .option("checkpointLocation", os.path.join(CHECKPOINT_PATH, "parquet"))
        .trigger(processingTime=TRIGGER_INTERVAL)
        .start()
    )

    # ── G. Output → Console (debug) ───────────────────────────────────────
    debug_cols = [
        "window_start", "subject_id", "activity_name",
        "ankle_acc_rms_mean", "wrist_acc_rms_mean",
        "ankle_gyr_mag_mean", "anomaly_score",
        "alert_level", "activity_intensity", "sample_count",
    ]
    q_console = (
        result.select(*debug_cols)
        .writeStream
        .outputMode("update")
        .format("console")
        .option("truncate", False)
        .option("numRows", 15)
        .trigger(processingTime=TRIGGER_INTERVAL)
        .start()
    )

    # ── H. Garbage collector Parquet in background ───────────────────────────
    # Cancella i file Parquet più vecchi di PARQUET_MAX_AGE_MIN minuti.
    # Gira in un thread daemon ogni PARQUET_GC_INTERVAL_S secondi,
    # così il disco non cresce senza limite e la dashboard rimane veloce.
    PARQUET_MAX_AGE_MIN    = 20   # tieni solo gli ultimi 20 min su disco
    PARQUET_GC_INTERVAL_S  = 30   # controlla ogni 30 secondi (più aggressivo)

    def _parquet_gc():
        import time as _time
        while True:
            _time.sleep(PARQUET_GC_INTERVAL_S)
            try:
                cutoff = _time.time() - PARQUET_MAX_AGE_MIN * 60
                removed = 0
                # Rimuovi Parquet vecchi
                for f in glob.glob(
                    os.path.join(OUTPUT_PATH, "**", "*.parquet"), recursive=True
                ):
                    if os.path.getmtime(f) < cutoff:
                        os.remove(f)
                        removed += 1
                if removed:
                    print(f"[GC] {removed} Parquet rimossi "
                          f"(>{PARQUET_MAX_AGE_MIN} min)")
                # Rimuovi file WAL del checkpoint più vecchi di 10 min
                # (Spark li accumula in commits/ e offsets/ dentro il checkpoint)
                wal_cutoff = _time.time() - 10 * 60
                wal_removed = 0
                for wal_dir in ["commits", "offsets"]:
                    wal_path = os.path.join(CHECKPOINT_PATH, "parquet", wal_dir)
                    if not os.path.exists(wal_path):
                        continue
                    entries = sorted(os.listdir(wal_path))
                    # Tieni sempre gli ultimi 5 file — Spark ne ha bisogno
                    for entry in entries[:-5]:
                        fpath = os.path.join(wal_path, entry)
                        if os.path.getmtime(fpath) < wal_cutoff:
                            try:
                                os.remove(fpath)
                                wal_removed += 1
                            except Exception:
                                pass
                if wal_removed:
                    print(f"[GC] {wal_removed} file WAL checkpoint rimossi")
            except Exception as e:
                print(f"[GC] Errore: {e}")

    import glob as _glob_mod
    gc_thread = threading.Thread(target=_parquet_gc, daemon=True, name="parquet-gc")
    gc_thread.start()
    print(f"[GC] Avviato — pulizia Parquet ogni {PARQUET_GC_INTERVAL_S}s, "
          f"max età {PARQUET_MAX_AGE_MIN} min\n")

    print("[Spark] Pipeline attiva. Premi Ctrl+C per fermare.\n")
    try:
        q_parquet.awaitTermination()
    except KeyboardInterrupt:
        print("\n[Spark] Interruzione...")
        q_parquet.stop()
        q_console.stop()
        spark.stop()
        print("[Spark] Fermato.")


if __name__ == "__main__":
    run()
