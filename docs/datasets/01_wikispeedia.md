# Dataset 01 — Wikispeedia (Stanford SNAP)

> **Decisión de uso:** Dataset principal de **referencia histórica y validación temporal** para predicción de navegación en grafos de conocimiento, pruebas de degradación por datos contaminados y validación del flujo Champion–Challenger.

## 1. Ficha técnica verificada

| Campo | Valor verificado (15-Dic-2026) |
|---|---|
| **Origen académico** | Stanford Network Analysis Project (SNAP) — West, Pineau & Precup (2009); West & Leskovec (2012) |
| **Fuente descargada** | Mirror reproducible usado en `OFFGRID_MVP_v2.md`: `https://raw.githubusercontent.com/plspeziali/Wikispeedia-BigData/main/dataset/` |
| **Ubicación local verificada** | `data/raw/wikispeedia/` (y reporte empírico en `data/feature_store/DATA_QUALITY_REPORT.json`) |
| **Archivos disponibles (`HTTP 200`)** | `paths_finished.tsv` (5.60 MB), `links.tsv` (3.11 MB), `categories.tsv` (284 KB) — Total: **8.98 MB** |
| **Archivos ausentes en el mirror (`HTTP 404`)** | `paths_unfinished.tsv`, `articles.tsv` (el conjunto de artículos se deriva directamente de `categories.tsv` y `links.tsv`) |
| **Rango temporal real** | `2008-08-18 21:29:32 UTC` hasta `2014-01-15 22:00:50 UTC` |
| **Licencia / uso** | Datos académicos públicos de investigación (SNAP / Wikipedia for Schools) |

---

## 2. Esquema y perfil estadístico real

Perfilado ejecutado con Python/Pandas y auditado en `data/feature_store/DATA_QUALITY_REPORT.json`:

### 2.1 `paths_finished.tsv` (51,318 recorridos humanos)
- **Columnas:** `hashedIpAddress`, `timestamp` (Unix epoch), `durationInSec`, `path` (artículos separados por `;`, con `<` para retroceso), `rating` (1–5 o `NULL`).
- **Métricas clave:**
  - Mediana de longitud: **6 pasos** (media: `6.76`).
  - Mediana de duración: **107 s** (percentil 95: `413 s`).
  - Recorridos con retroceso (`<`): **17.53%** (`8,995` rutas).
  - Rutas cortas (`< 3` nodos): `809`.
  - Rutas válidas tras limpieza de transición inicial (`kept`): **50,490**.
  - Orígenes únicos: **4,134** · Metas únicas: **3,326**.
  - Rating presente: `55.54%` (`44.46%` es `NULL`).

### 2.2 `links.tsv` (119,882 aristas dirigidas)
- **Columnas:** `source`, `destination` (nombres URL-encoded de Wikipedia, ej. `Lake_Titicaca`, `%C3%81ed%C3%A1n_mac_Gabr%C3%A1in`).
- **Estructura del grafo:** `4,587` nodos origen, `4,135` nodos destino; mediana de grado de salida = **19 enlaces**; nodo hub máximo = `United_States` (294 salientes, 1,551 entrantes).
- **Caso de estudio Perú:** `Peru` tiene **93 enlaces salientes** y aparece como inicio en **19 rutas**.

### 2.3 `categories.tsv` (5,204 asignaciones)
- **Columnas:** `article`, `category` (jerarquía `subject.<Area>.<Subarea>...`).
- **Artículos categorizados:** `4,598` distribuidos en **15 áreas principales**: `Science` (1,122), `Geography` (1,084), `People` (689), `History` (545), `Everyday_life` (374), `Design_and_Technology` (254), `Countries` (229), `Citizenship` (224), `Language_and_literature` (196), `Religion` (134), `Music` (97), `Business_Studies` (88), `IT` (85), `Mathematics` (45), `Art` (38).

---

## 3. Hallazgos técnicos y gotchas reales

> [!WARNING]
> **Gotcha de parseo verificado en `paths_finished.tsv`:** La línea 1 (encabezado) separa los nombres de columnas con **espacios múltiples** (`hashedIpAddress   timestamp   durationInSec   path   rating`), mientras que las 51,318 filas de datos usan **tabuladores (`\t`)**. Usar `pd.read_csv(..., sep="\t")` sin `skiprows=1` falla con `KeyError: 'path'`. El cargador de producción debe pasar `skiprows=1` y nombres explícitos.

- **URL-encoding en títulos:** Artículos con acentos o símbolos vienen codificados (`%C3%81...`); normalizar con `urllib.parse.unquote` antes de cruzar con Wikipedia o mostrar en UI.
- **Límite de dominio:** Wikispeedia proviene de Wikipedia for Schools (4,604 artículos, corte 2007–2014). No cubre consultas contemporáneas como RPA o tesis peruanas recientes; por ello en OFFGRID v3 se complementa con conectores en vivo y Wikimedia Clickstream 2026.

---

## 4. Evidencia de navegación y detección de anomalías

**Separación de evidencia:** Se reprodujo el anexo de navegación. Las cifras de Isolation Forest proceden de un reporte de calidad distinto, no de ese anexo ni de una ejecución actual de CI.

### 4.1 Evaluación de sesiones humanas registrada (Isolation Forest)
- **Split reportado:** `6,883` sesiones del dataset, agrupadas por `hashedIpAddress`; `300` humanas para entrenamiento no supervisado (`contamination=0.01`), `200` humanas retenidas y `40` ataques simulados (replay 20×, ráfagas y enlaces forjados). Quipu no recopila IP: agrupa por `session_token` efímero y usa `elapsed_ms` relativo monótono local con `local_seq`, no `received_at`, para los intervalos.
- **Configuración de referencia:** `log1p(min(med_sec_per_step, 180))`. La [bitácora](../04_BITACORA_INVESTIGACION.md) registra `7.5%` de falsos positivos antes del cambio; el [reporte de calidad](../../data/feature_store/DATA_QUALITY_REPORT.json) registra **`ROC-AUC = 0.9984`**, **`PR-AUC = 0.9918`**, **`40/40` ataques bloqueados** y **`4/200` (`2.0%`) falsos positivos**. Los valores registrados alcanzan los umbrales de `T-ML-05` (`ROC-AUC >= 0.98`, recall `>= 95%`, FP `<= 2%`); para confirmar de manera independiente, congelar el detector antes de evaluar sesiones no usadas para ajustar el preprocesamiento.

### 4.2 Navegación: anexo reproducido (`166 / 99`)

Guardar el bloque del [anexo de OFFGRID v2](../../OFFGRID_MVP_v2.md#11-anexo-reproducible) como `offgrid.cjs` junto a `paths_finished.tsv`, `links.tsv` y `categories.tsv` de `data/raw/wikispeedia/`, en una carpeta de trabajo externa. Ejecutar `node offgrid.cjs --historico`: reproduce los **15 checks simulados** y las ocho filas de navegación sobre `train = 35,406`, `val = 7,535`, `test = 7,549`. Los prefijos de validación se solapan y no se deben sumar.

| Escenario | Rutas acumuladas | Aciertos Top-5 (de 7,549) | Top-5 (%) | Ganancias / Pérdidas vs Base |
|---|---:|---:|---:|---|
| Base (Champion) | 35,406 | 4,854 | 64.30% | 0 / 0 |
| +100 rutas limpias | 35,506 | 4,853 | 64.29% | 3 / 4 (degrada levemente) |
| +500 rutas limpias | 35,906 | 4,854 | 64.30% | 13 / 13 (empate neto) |
| +1,000 rutas limpias | 36,406 | 4,868 | 64.49% | 29 / 15 |
| +2,500 rutas limpias | 37,906 | 4,867 | 64.47% | 62 / 49 |
| +5,000 rutas limpias | 40,406 | 4,894 | 64.83% | 118 / 78 |
| +7,535 rutas limpias | 42,941 | 4,921 | **65.19%** | **166 / 99** (+0.89 pp) |
| Lote duplicado 20× (fallo de ingesta) | 186,106 | 4,815 | **63.78%** | **278 / 317** (-0.52 pp) |

**Lectura:** El lote limpio completo queda en **`WAIT`** (mejora menor que `+1.0 pp`); la inyección artificial 20× queda en **`REJECT`** (regresión global). Las 186,106 filas contabilizadas incluyen copias, no rutas independientes. El anexo no calcula IC ni $p$, no mide desperdicio de bytes y no prueba una promoción ni el impacto sobre estudiantes. Las predicciones de las dos rutas del anexo están en el [documento 10](../10_METODOS_CRITERIOS_Y_TEMAS_DEMO.md#32-rutas-guiadas-predicciones-del-anexo-reproducido).

### 4.3 Navegación: corrida histórica no recuperada (`166 / 102`)

La [otra corrida](../07_ARQUITECTURA_ML_Y_BENCHMARKS.md) registró `65.148%` (`166 / 102`, **`WAIT`**) y `63.783%` con duplicados (`277 / 316`, **`REJECT`**). No se recuperó su script. Sus IC y $p$ por chi cuadrado corregido pertenecen solo a esa corrida; no se atribuyen al anexo ni a sus predicciones. El protocolo nuevo usa McNemar bilateral binomial exacta y requiere una ventana distinta de la ya consultada para tuning.
