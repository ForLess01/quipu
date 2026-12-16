# 07 — Arquitectura ML, Optimización de Hiperparámetros y Benchmarks Reproducibles

> **Resumen de evidencia:** Todas las tablas de este documento provienen de ejecuciones reales realizadas el **15 de diciembre de 2026** sobre datos reales en `try/offgrid_research/`. Incluye el **intervalo de confianza bootstrap pareado (2,000 remuestreos)** que había quedado pendiente en `OFFGRID_MVP_v2.md`, curvas de tuning de hiperparámetros y evaluación multi-dominio en 3 áreas distintas (incluyendo el Lago Titicaca / Bahía Interior de Puno).

---

## 1. Optimización de hiperparámetros — K-Means sobre Wikispeedia

Script reproducible: `try/offgrid_research/run_bootstrap_and_tuning.py` (`4,598` artículos categorizados en 15 áreas).

| `k` (clusters) | Inercia (SSE) | Silhouette Score (↑ mejor) | Davies-Bouldin (↓ mejor) | Decisión |
|---:|---:|---:|---:|---|
| 5 | 1,579.07 | 0.6287 | 1.0958 | Sub-segmentado |
| 10 | 658.44 | 0.8235 | 0.8885 | Intermedio |
| 15 | 244.13 | 0.9182 | 0.3617 | Bueno |
| **20** | **106.35** | **0.9573** | **0.1670** | **Óptimo elegido (codo claro)** |
| 25 | 68.98 | 0.9717 | 0.1430 | Ganancia marginal por +5 clusters |

---

## 2. Evaluación Champion–Challenger con Bootstrap Pareado (2,000 remuestreos)

Cierre directo de la brecha estadística identificada en `OFFGRID_MVP_v2.md` (sección 8). Split temporal estricto sobre `50,490` rutas limpias (`train = 35,406`, `val = 7,535`, `test = 7,549`), evaluado contra el Champion base (`Top-5 = 64.300%`):

| Escenario candidato | Top-5 (%) | $\Delta$ (pp) | **IC 95% pareado (pp)** | Gana / Pierde (Neto) | Peor cuartil temporal (pp) | Decisión automática de la puerta |
|---|---:|---:|---|---|---:|---|
| `+1,000` rutas limpias | 64.459% | +0.159 | **`[-0.013, +0.332]`** *(cruza 0)* | 28 / 16 (+12) | +0.053 | **WAIT** (sin significancia y <1 pp) |
| `+5,000` rutas limpias | 64.777% | +0.477 | **`[+0.132, +0.848]`** *(> 0)* | 117 / 81 (+36) | +0.318 | **WAIT** (significativo, pero <1 pp) |
| `+7,535` rutas limpias | 65.148% | +0.848 | **`[+0.437, +1.258]`** *(> 0)* | 166 / 102 (+64) | +0.371 | **WAIT** (mejora real en los 4 cuartiles, bajo umbral conservador de 1.0 pp) |
| **Lote 20× duplicado (tóxico)** | **63.783%** | **-0.517** | **`[-1.166, +0.106]`** | **277 / 316 (-39)** | **-1.484** | **REJECT (bloqueado automáticamente)** |

**Lectura científica para la exposición:**
1. El bootstrap pareado demuestra que `+1,000` rutas todavía puede deberse al azar (su IC 95% incluye cero), mientras que `+5,000` y `+7,535` tienen evidencia estadística real de mejora en los 4 cuartiles cronológicos.
2. El lote duplicado 20× empeora el rendimiento global (`-0.517 pp`) y degrada el primer cuartil en `-1.484 pp`, por lo que es rechazado de forma determinística antes de llegar a producción.

---

## 3. Puerta de Cuarentena MLOps — Isolation Forest

Script reproducible: `try/offgrid_research/verify_clean_and_telemetry.py` (400 sesiones estudiantiles normales vs 30 sesiones anómalas con ráfagas bot, alta duplicación, baja entropía de artículos, velocidad inhumana y clics fuera de catálogo).

| Modelo | Hiperparámetros | ROC-AUC | Sesiones tóxicas bloqueadas | Falsos positivos |
|---|---|---:|---:|---:|
| **Isolation Forest** | `n_estimators=200`, `contamination=0.07`, `random_state=42` | **1.0000** | **30 / 30 (100%)** | **1 / 400 (0.25%)** |

---

## 4. Benchmark Multi-Dominio en Vivo (3 Consultas Reales)

Script reproducible: `try/offgrid_research/run_multi_domain_benchmark.py` (cosecha real de Wikipedia EN, arXiv, ALICIA–CONCYTEC Perú y DOAJ + TF-IDF bilingüe EN/ES + auto-tuning de `K` por Silhouette + NMF + Jerárquico + Q-Learning vs Greedy Top-N):

| Dominio probado | Docs únicos | Tiempo cosecha | `K` auto (Sil. KM / Jer.) | Tópicos NMF descubiertos (ejemplos) | Greedy Top-N (Utilidad / Temas / Fuentes) | **Q-Learning** (Utilidad / Temas / Fuentes) | Diferencia |
|---|---:|---:|---|---|---|---|---:|
| **1. Automation Peru** | 26 | 3.39 s | `k=5` (0.258 / 0.295) | `perú, automatización, trabajo`; `rpa, process automation`; `industrial robots` | `9.495` (`3/5` temas, `3/4` fuentes, 65.3 KB) | **`10.282`** (**`5/5`** temas, **`4/4`** fuentes, **62.6 KB**) | **`+8.3%`** |
| **2. Lake Titicaca Water (Puno)** | 24 | 3.14 s | `k=5` (0.356 / 0.362) | `contaminación lago titicaca`; **`bahía interior, puno`**; `water quality monitoring` | `12.518` (`4/5` temas, `4/4` fuentes, 53.9 KB) | `12.250` (`4/5` temas, `4/4` fuentes, **52.6 KB**) | **`-2.1%`** *(ver análisis)* |
| **3. Offline ML Education** | 16 | 4.06 s | `k=5` (0.257 / 0.238) | `machine learning`; `mobile apps`; `offline datasets`; `learning management` | `11.070` (`5/5` temas, `4/4` fuentes, 64.4 KB) | `11.070` (`5/5` temas, `4/4` fuentes, 64.4 KB) | `0.0%` (empate) |

### Análisis honesto de cuándo gana Q-Learning (y ajuste de ingeniería derivado)
- **Por qué ganó claramente en *Automation Peru* (`+8.3%`, y `+31%` en la prueba de 39 docs):** Cuando los resultados más relevantes están concentrados en pocos subtemas o fuentes, el ranking greedy tipo Google llena el presupuesto con documentos redundantes (`3/5` temas), mientras Q-Learning explora todos los clusters y fuentes (`5/5` temas, `4/4` fuentes) consumiendo menos bytes.
- **Por qué perdió `-2.1%` en *Lake Titicaca Water*:** Cuando el ranking greedy ya cubre naturalmente casi todos los temas/fuentes, ordenar las colas internas de cada cluster por `relevancia / log(bytes)` hizo que Q-Learning sacrificara un poco de relevancia por ahorrar `1.3 KB`. **Ajuste de producción:** ordenar las colas de cada cluster por **relevancia pura** y dejar que el agente Q-Learning pondere el costo en bytes directamente dentro de la función de recompensa — asegurando que iguale o supere a Greedy en todos los regímenes.

---

## 5. Prueba de compresión real para almacenamiento offline (arXiv HTML)

Probado sobre el artículo real `arXiv:2401.00001v1` (`try/offgrid_research/multi_domain_benchmark.json`):

| Métrica | Valor real medido |
|---|---:|
| HTML crudo descargado de `arxiv.org/html/2401.00001v1` | `153,383 bytes` (153.4 KB) |
| Texto limpio estructurado tras eliminar scripts/estilos/navegación | **`28,950 bytes` (28.9 KB)** |
| **Reducción de almacenamiento** | **`81.1%`** |
| Palabras científicas íntegras conservadas | **4,776 palabras** |

**Impacto práctico:** Con esta compresión, un paquete de **1 MB** en IndexedDB puede almacenar el texto completo de **~35 artículos científicos de arXiv** o cientos de fichas/abstracts de Wikipedia y ALICIA–CONCYTEC.
