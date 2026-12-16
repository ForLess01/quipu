# 07 — Arquitectura ML, Tuning y Estado de la Evidencia

> **Decisión:** Usar el [anexo reproducible de OFFGRID v2](../OFFGRID_MVP_v2.md#11-anexo-reproducible) como referencia para navegación. Las tablas históricas del 15-Dic-2026 se conservan como antecedentes: no se recuperaron sus scripts o salidas originales en `try/offgrid_research/` y no sustituyen una prueba de CI/CT.

---

## 1. Optimización de hiperparámetros — K-Means sobre Wikispeedia

**Ensayo histórico no reproducido:** se atribuye a `try/offgrid_research/run_bootstrap_and_tuning.py` (`4,598` artículos categorizados en 15 áreas). El anexo usa `k=20` fijo; no verifica esta curva de tuning.

| `k` (clusters) | Inercia (SSE) | Silhouette Score (↑ mejor) | Davies-Bouldin (↓ mejor) | Decisión |
|---:|---:|---:|---:|---|
| 5 | 1,579.07 | 0.6287 | 1.0958 | Sub-segmentado |
| 10 | 658.44 | 0.8235 | 0.8885 | Intermedio |
| 15 | 244.13 | 0.9182 | 0.3617 | Bueno |
| **20** | **106.35** | **0.9573** | **0.1670** | **Óptimo elegido (codo claro)** |
| 25 | 68.98 | 0.9717 | 0.1430 | Ganancia marginal por +5 clusters |

---

## 2. Champion–Challenger: dos corridas distintas

### 2.1 Anexo reproducido: `166 / 99`

Pasaron **15 comprobaciones locales** (2 de eventos, 10 decisiones y 3 cambios de versión simulados). En `--historico`, sobre `7,549` rutas de prueba, la base acertó `4,854`; con `+7,535` limpias pasó a `4,921` (`166 / 99`, `+0.89 pp` → **`WAIT`**); con el lote 20× duplicado bajó a `4,815` (`278 / 317`, `-0.52 pp` → **`REJECT`**). Las 186,106 filas del lote duplicado no son observaciones independientes. El anexo no calcula IC ni McNemar, no mide desperdicio de bytes y no ejecuta las compuertas de CI/CT de producción.

### 2.2 Ensayo histórico sin script recuperado: `166 / 102`

Registro histórico atribuido a `run_bootstrap_and_tuning.py`: `50,490` rutas limpias (`train = 35,406`, `val = 7,535`, `test = 7,549`), base `64.300%`, e IC 95% de bootstrap pareado informado con `2,000` remuestreos. Estos IC corresponden **solo** a esta tabla:

| Escenario candidato | Top-5 (%) | $\Delta$ (pp) | **IC 95% pareado (pp)** | Gana / Pierde (Neto) | Peor cuartil temporal (pp) | Lectura del antecedente |
|---|---:|---:|---|---|---:|---|
| `+1,000` rutas limpias | 64.459% | +0.159 | **`[-0.013, +0.332]`** *(cruza 0)* | 28 / 16 (+12) | +0.053 | **WAIT** (sin significancia y <1 pp) |
| `+5,000` rutas limpias | 64.777% | +0.477 | **`[+0.132, +0.848]`** *(> 0)* | 117 / 81 (+36) | +0.318 | **WAIT** (significativo, pero <1 pp) |
| `+7,535` rutas limpias | 65.148% | +0.848 | **`[+0.437, +1.258]`** *(> 0)* | 166 / 102 (+64) | +0.371 | **WAIT** (por debajo de +1.0 pp) |
| **Lote 20× duplicado (tóxico)** | **63.783%** | **-0.517** | **`[-1.166, +0.106]`** | **277 / 316 (-39)** | **-1.484** | **REJECT** (regresión global) |

Los IC globales reportados para `+5,000` y `+7,535` no incluyen cero, pero eso no demuestra significancia en cada cuartil. El peor cuartil del lote duplicado no cruza `-2.0 pp`; la caída global basta para `REJECT` si el lote llega a evaluación. Ambas corridas son retrospectivas y ninguna autoriza promoción. Para un candidato nuevo, usar una ventana temporal no reutilizada para tuning y aplicar los [ocho filtros en orden](17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md#3-regla-de-decisión-agregada-de-los-8-filtros-de-promoción-championchallenger), con McNemar bilateral binomial exacta; los valores históricos del [documento 10](10_METODOS_CRITERIOS_Y_TEMAS_DEMO.md) usaron chi cuadrado corregido.

---

## 3. Puerta de Cuarentena MLOps — Isolation Forest

**Ensayo histórico no reproducido:** se atribuye a `try/offgrid_research/verify_clean_and_telemetry.py` (400 sesiones normales y 30 anómalas reportadas; no es la evaluación retenida de Wikispeedia).

| Modelo | Hiperparámetros | ROC-AUC | Sesiones tóxicas bloqueadas | Falsos positivos |
|---|---|---:|---:|---:|
| **Isolation Forest** | `n_estimators=200`, `contamination=0.07`, `random_state=42` | **1.0000** | **30 / 30 (100%)** | **1 / 400 (0.25%)** |

La configuración de referencia es `contamination=0.01` y `log1p` del tiempo de lectura con tope previo de `180 s`, no `0.07`. El [reporte de calidad](../data/feature_store/DATA_QUALITY_REPORT.json) conserva métricas de un ensayo distinto sobre sesiones humanas retenidas (`ROC-AUC 0.9984`, `40/40` ataques y `4/200` falsos positivos); no es una ejecución actual de CI.

---

## 4. Benchmark Multi-Dominio en Vivo (3 Consultas Reales)

**Ensayo histórico no reproducido:** se atribuye a `try/offgrid_research/run_multi_domain_benchmark.py` (cosecha de Wikipedia EN, arXiv, ALICIA–CONCYTEC Perú y DOAJ; TF-IDF bilingüe, selección de `K` por Silhouette, NMF, Ward y Q-Learning vs Greedy Top-N). No representa la configuración híbrida de referencia (`0.80 BM25 + 0.15 TF-IDF + 0.05 SVD`). En esa configuración, TruncatedSVD opera sin centrar la matriz dispersa; PCA centra sus variables.

| Dominio probado | Docs únicos | Tiempo cosecha | `K` auto (Sil. KM / Jer.) | Tópicos NMF descubiertos (ejemplos) | Greedy Top-N (Utilidad / Temas / Fuentes) | **Q-Learning** (Utilidad / Temas / Fuentes) | Diferencia |
|---|---:|---:|---|---|---|---|---:|
| **1. Automation Peru** | 26 | 3.39 s | `k=5` (0.258 / 0.295) | `perú, automatización, trabajo`; `rpa, process automation`; `industrial robots` | `9.495` (`3/5` temas, `3/4` fuentes, 65.3 KB) | **`10.282`** (**`5/5`** temas, **`4/4`** fuentes, **62.6 KB**) | **`+8.3%`** |
| **2. Lake Titicaca Water (Puno)** | 24 | 3.14 s | `k=5` (0.356 / 0.362) | `contaminación lago titicaca`; **`bahía interior, puno`**; `water quality monitoring` | `12.518` (`4/5` temas, `4/4` fuentes, 53.9 KB) | `12.250` (`4/5` temas, `4/4` fuentes, **52.6 KB**) | **`-2.1%`** *(ver análisis)* |
| **3. Offline ML Education** | 16 | 4.06 s | `k=5` (0.257 / 0.238) | `machine learning`; `mobile apps`; `offline datasets`; `learning management` | `11.070` (`5/5` temas, `4/4` fuentes, 64.4 KB) | `11.070` (`5/5` temas, `4/4` fuentes, 64.4 KB) | `0.0%` (empate) |

### Análisis honesto de cuándo gana Q-Learning (y ajuste de ingeniería derivado)
- **Automation Peru (`+8.3%`, y `+31%` reportado en la prueba de 39 docs):** La concentración de resultados relevantes en pocos subtemas puede favorecer el empaquetado diversificado. En esta tabla, Q-Learning reportó `5/5` temas frente a `3/5` de Greedy.
- **Lake Titicaca Water (`-2.1%` de utilidad):** Empató en cobertura y reportó `1.3 KB` menos. La hipótesis del ensayo atribuye parte de la pérdida a ordenar por `relevancia / log(bytes)`. El diseño ordena por **relevancia pura** y penaliza bytes en la recompensa; no garantiza que gane. Debe demostrar cobertura `>= Greedy`, presupuesto estricto, cero duplicados y planificación `< 500 ms` en la matriz de [pruebas del documento 17](17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md).

---

## 5. Antecedente de compresión para almacenamiento offline (arXiv HTML)

**Medición histórica no reproducida:** se atribuye a la prueba con `arXiv:2401.00001v1` (`try/offgrid_research/multi_domain_benchmark.json`, salida no recuperada):

| Métrica | Valor reportado |
|---|---:|
| HTML crudo descargado de `arxiv.org/html/2401.00001v1` | `153,383 bytes` (153.4 KB) |
| Texto limpio estructurado tras eliminar scripts/estilos/navegación | **`28,950 bytes` (28.9 KB)** |
| **Reducción de almacenamiento** | **`81.1%`** |
| Palabras del texto limpio | **4,776 palabras** |

**Estimación, no prueba de capacidad:** `1 MB` alcanza para alrededor de **35 textos de ese tamaño**, sin contabilizar metadatos ni sobrecarga de IndexedDB. Medir los bytes reales de cada paquete.
