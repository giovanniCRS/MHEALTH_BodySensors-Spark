# Dashboard Module

Architettura modulare della dashboard MHEALTH.

## Struttura

```
dashboard/
├── __init__.py         # Package initialization
├── styles.py          # CSS e visual styling (395 righe)
├── data.py            # Data loading & preprocessing (110 righe)
├── charts.py          # Grafici Plotly (229 righe)
├── components.py      # UI components (274 righe)
└── utils.py           # Helper functions (16 righe)
```

## Moduli

### `styles.py`
Gestisce tutto il CSS della dashboard:
- Variabili CSS (colori, font)
- Layout responsive
- Stili KPI, banner, alert
- Override Streamlit widgets
- Animazioni

**Funzione principale:** `inject_styles()`

### `data.py`
Gestisce caricamento e preprocessing dati:
- `load_data()` - Carica ultimi Parquet con filtro età
- `load_data_full()` - Carica tutti i dati per confronto
- `latest_per_subject()` - Ultima finestra per soggetto
- Timezone correction automatica
- Caching con `@st.cache_data`

### `charts.py`
Crea tutti i grafici Plotly:
- `chart_acc()` - Accelerazione RMS
- `chart_gyro()` - Giroscopio magnitudine
- `chart_axes()` - Dettaglio assi X/Y/Z
- `chart_anomaly()` - Timeline anomaly score
- `chart_activity_bar()` - Distribuzione attività
- `chart_radar()` - Radar polarizzato intensità
- `chart_symmetry()` - Simmetria movimento

Tutti i grafici usano `_layout()` per styling coerente.

### `components.py`
Componenti UI riutilizzabili:
- `render_sidebar()` - Parametri e controlli
- `render_header()` - Titolo pagina
- `render_kpis()` - Grid 6 KPI
- `render_activity_banner()` - Banner attività corrente
- `render_section_header()` - Titoli sezione
- `render_alerts()` - Tabella alert
- `render_confronto()` - Tabella comparativa soggetti

### `utils.py`
Helper functions generiche (placeholder per espansioni future).

## Vantaggi architettura modulare

1. **Manutenibilità**: Ogni modulo ha una responsabilità specifica
2. **Testabilità**: Ogni funzione testabile isolatamente
3. **Riusabilità**: Componenti riutilizzabili in altre dashboard
4. **Leggibilità**: ~200 righe per modulo vs 1154 righe monolitiche
5. **Collaborazione**: Team può lavorare su moduli diversi senza conflitti
6. **Debugging**: Errore in un chart → guardi solo `charts.py`

## Import pattern

```python
# Entry point (3_dashboard.py)
from dashboard.styles import inject_styles
from dashboard.data import load_data, load_data_full
from dashboard.charts import chart_acc, chart_gyro
from dashboard.components import render_sidebar, render_kpis
```

## Estensibilità

Per aggiungere un nuovo grafico:
1. Crea funzione in `charts.py`
2. Importala in `3_dashboard.py`
3. Chiamala nel main loop

Per aggiungere un nuovo componente UI:
1. Crea funzione in `components.py`
2. Importala e usala

## Confronto

**Prima (monolitico):**
```
3_dashboard.py  —  1154 righe
└─ tutto insieme (CSS, data, charts, UI, main)
```

**Dopo (modulare):**
```
3_dashboard.py     —   223 righe  (orchestrator)
dashboard/
  ├─ styles.py     —   395 righe  (CSS isolato)
  ├─ data.py       —   110 righe  (data layer)
  ├─ charts.py     —   229 righe  (visualization)
  └─ components.py —   274 righe  (UI components)
```

**Totale:** 1231 righe (vs 1154) ma con separazione logica.
