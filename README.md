# MHEALTH Body Sensor Network — Real-Time Monitor
### Progetto 6A · Modelli e tecniche per Big Data · Apache Spark Structured Streaming

---

## Architettura del sistema

```
[mhealth_raw_data.csv]
  alx,aly,alz,glx,gly,glz
  arx,ary,arz,grx,gry,grz
  Activity, subject
         │
         ▼
┌─────────────────────────────────────────┐
│  1_data_generator.py                    │
│                                         │
│  • Carica il CSV reale                  │
│  • Genera N soggetti sintetici          │
│    (rumore gaussiano + scala casuale)   │
│  • Invia stream JSON su TCP socket      │
│    a 500+ campioni/s (interleaved)      │
└──────────────────┬──────────────────────┘
                   │  TCP :9999  (JSON lines)
                   ▼
┌─────────────────────────────────────────┐
│  2_spark_processor.py                   │
│                                         │
│  • Spark Structured Streaming           │
│  • Parse JSON → schema tipizzato        │
│  • Feature engineering:                 │
│    - RMS accelerazione (caviglia/polso) │
│    - Magnitudine giroscopio             │
│    - Indice simmetria movimento         │
│  • Windowed aggregations                │
│    (finestra 4s, slide 2s)              │
│  • Anomaly detection multi-livello      │
│    (impatto, rotazione, asimmetria)     │
│  • Classificazione intensità attività   │
│  • Output → Parquet + Console           │
└──────────────────┬──────────────────────┘
                   │  Parquet files
                   ▼
┌─────────────────────────────────────────┐
│  3_dashboard.py (Streamlit)             │
│                                         │
│  • Tema scuro biomedicale professionale │
│  • Accelerometro RMS live               │
│  • Giroscopio magnitudine live          │
│  • Dettaglio assi X/Y/Z                 │
│  • Indice simmetria caviglia/polso      │
│  • Radar intensità sensori              │
│  • Donut distribuzione attività         │
│  • Timeline anomalie con soglie         │
│  • Tabella alert in tempo reale         │
│  • Confronto multi-soggetto             │
│  • Auto-refresh ogni 2 secondi          │
└─────────────────────────────────────────┘
```

---

## Setup su Windows

### 1. Verifica prerequisiti

```cmd
python --version    # deve essere 3.9 o superiore
java -version       # deve essere JDK 11 o superiore
```

Se `JAVA_HOME` non è impostato, aggiungilo alle variabili d'ambiente:
```
JAVA_HOME = C:\Program Files\Java\jdk-11  (o il tuo percorso)
```

### 2. Installa le dipendenze Python

```cmd
pip install -r requirements.txt
```

### 3. Prepara il dataset

Crea la cartella `data\` e spostaci il CSV:
```
mhealth_streaming\
└── data\
    └── mhealth_raw_data.csv    ← il tuo file
```

Il file viene letto aspettandosi questa intestazione:
```
alx,aly,alz,glx,gly,glz,arx,ary,arz,grx,gry,grz,Activity,subject
```

---

## Avvio (3 terminali separati)

**Apri 3 finestre di Prompt dei comandi nella cartella del progetto.**

### Terminale 1 — Generatore
```cmd
python 1_data_generator.py
```
Aspetta:
```
In attesa di connessione da Spark Streaming...
```

### Terminale 2 — Spark
```cmd
python 2_spark_processor.py
```
Aspetta di vedere le prime tabelle di output sul terminale (dopo ~10 secondi).
Spark UI disponibile su: `http://localhost:4040`

### Terminale 3 — Dashboard
```cmd
python -m streamlit run 3_dashboard.py
```
Poi apri: `http://localhost:8501`

---

## Dataset MHEALTH

| Campo | Descrizione | Unità |
|-------|-------------|-------|
| `alx/aly/alz` | Accelerometro caviglia sinistra | m/s² |
| `glx/gly/glz` | Giroscopio caviglia sinistra | deg/s |
| `arx/ary/arz` | Accelerometro polso destro | m/s² |
| `grx/gry/grz` | Giroscopio polso destro | deg/s |
| `Activity` | Label attività (0–12) | — |
| `subject` | ID soggetto (1–10) | — |

Frequenza di campionamento: **50 Hz** · Soggetti reali: **10** · Attività: **12**

Fonte: UCI Machine Learning Repository — https://archive.ics.uci.edu/dataset/319/mhealth+dataset

---

## Parametri principali (`config.py`)

| Parametro | Default | Significato |
|-----------|---------|-------------|
| `PLAYBACK_SPEED` | 10 | Velocità simulazione (1=reale, 10=10x più veloce) |
| `WINDOW_DURATION` | "4 seconds" | Ampiezza finestra Spark |
| `SLIDE_DURATION` | "2 seconds" | Slide della finestra |
| `DASHBOARD_REFRESH_SECONDS` | 2 | Frequenza aggiornamento UI |
