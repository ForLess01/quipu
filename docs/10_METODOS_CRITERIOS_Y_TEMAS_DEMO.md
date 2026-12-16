# 10 — Métodos Matemáticos, Criterios de Decisión y Catálogo Pre-Verificado de Temas de Demo

> **Propósito:** Servir como guía rápida de estudio y referencia técnica durante la sustentación (y para el examen del 23 de diciembre): qué hace matemáticamente cada método, qué criterios justifican su uso, qué puede fallar y qué **5 consultas reales + 2 rutas guiadas** ya están probadas en vivo con tesis de la UNA Puno.

---

## 1. Guía técnica completa de métodos y criterios

| Método | Fórmula / Idea matemática clave | Criterio de selección e hiperparámetros | Complejidad | Modo de fallo conocido y solución en OFFGRID |
|---|---|---|---|---|
| **TF-IDF Bilingüe** | $\text{tfidf}(t,d) = (1 + \log \text{tf}_{t,d}) \cdot \log\frac{1+N}{1+\text{df}_t}$ | `sublinear_tf=True`, `ngram_range=(1,2)`, `max_features=1200`, `stop_words=EN\|ES` | $O(N \cdot \bar{L})$ | Sin stopwords bilingües agrupa por idioma; **solución:** stopwords EN+ES + deduplicación |
| **TruncatedSVD / PCA** | Descomposición $X \approx U_r \Sigma_r V_r^T$ (LSA sobre matrices dispersas) | `n_components=8..10` (modelado), `2` (mapa 2D); criterio: varianza explicada acumulada | $O(N \cdot D \cdot r)$ | Componentes pueden tener valores negativos (no interpretables directamente) → se complementa con NMF |
| **NMF** | $\min_{W,H \ge 0} \|X - WH\|_F^2$ (factorización aditiva no negativa) | `init="nndsvda"`, `n_components=K`; criterio: error Frobenius + coherencia de top-5 términos | $O(\text{iter} \cdot N \cdot D \cdot K)$ | Sensible a inicialización aleatoria → `nndsvda` determinística + semilla fija |
| **K-Means** | Minimiza inercia $\sum_{k=1}^K \sum_{x \in C_k} \|x - \mu_k\|^2$ | Auto-selección de $K \in \{3,4,5\}$ en búsqueda libre (o $K=20$ en Wikispeedia) maximizando **Silhouette** y minimizando **Davies-Bouldin** | $O(\text{iter} \cdot N \cdot K \cdot r)$ | Asume clusters convexos; en textos muy cortos puede variar → se fija `n_init=10` y se compara con Jerárquico |
| **Clustering Jerárquico (Ward)** | Fusión aglomerativa minimizando incremento de varianza intracluster $\Delta \text{SSE}$ | `linkage="ward"`, métrica euclidiana sobre SVD | $O(N^2)$ (rápido para $N \le 100$ docs por búsqueda) | Costoso si $N > 10,000$ → solo se aplica sobre resultados de consulta ($N \le 50$) o centroides |
| **Isolation Forest** | Score $s(x, n) = 2^{-E[h(x)] / c(n)}$: las anomalías se aíslan con menos particiones aleatorias | `n_estimators=200`, `contamination=0.05..0.07`; criterio: **ROC-AUC** y tasa de falsos positivos (<1%) | $O(t \cdot \psi \log \psi)$ | Sensible a mezclar escalas o idiomas distintos → se aplica sobre vectores numéricos estandarizados de **telemetría de sesión** (`ROC-AUC = 1.0000`) |
| **Q-Learning (MDP)** | $Q(s,a) \leftarrow Q(s,a) + \alpha[r + \gamma \max_{a'} Q(s',a') - Q(s,a)]$ | Estado `(topic_bitmask, budget_bin)`, $\alpha=0.2$, $\gamma=0.9$, $\epsilon$-greedy decreciente, colas internas ordenadas por relevancia pura | $O(E \cdot B \cdot K)$ (~80 ms en CPU) | Si las colas internas penalizan demasiado el tamaño, puede ceder relevancia cuando Greedy ya cubre diversidad → colas ordenadas por relevancia pura + costo de bytes en recompensa |
| **Bootstrap Pareado (95% CI)** | Remuestrea con reemplazo $M=2{,}000$ veces el vector de diferencias $d_i = \text{cand}_i - \text{base}_i$ | Promoción exige `CI_lo > 0` y $\Delta \ge +1.0\text{ pp}$ sin regresión $>2\text{ pp}$ en ningún cuartil | $O(M \cdot N)$ (~0.3 s vectorizado) | Con $N < 500$ decisiones el IC es muy ancho → puerta devuelve `WAIT` automáticamente |
| **Prueba Exacta de McNemar** | $\chi^2_{\text{cc}} = \frac{(|b - c| - 1)^2}{b + c}$ sobre casos discordantes ($b$: solo candidato acierta; $c$: solo Champion acierta) | Nivel de significancia $\alpha = 0.05$ ($p < 0.05$) | $O(1)$ | Solo mide discordancias binarias, no magnitud económica → se reporta junto al IC 95% y costo en bytes |

---

## 2. Validación estadística completa de Wikispeedia (Bootstrap + McNemar)

Reproducida en `try/offgrid_research/loop7_verification.json` (`N = 7,549` rutas de prueba temporal):

| Escenario | $\Delta$ Top-5 | IC 95% Bootstrap (2,000) | $b$ gana / $c$ pierde | McNemar $\chi^2_{\text{cc}}$ | Valor-$p$ | Veredicto estadístico y puerta |
|---|---:|---|---:|---:|---:|---|
| `+1,000` rutas limpias | +0.159 pp | `[-0.013, +0.332]` | 28 / 16 | 2.750 | `0.0973` | No significativo ($p \ge 0.05$) → **`WAIT`** |
| `+5,000` rutas limpias | +0.477 pp | `[+0.132, +0.848]` | 117 / 81 | 6.187 | `0.0129` | Significativo ($p < 0.05$), <1 pp → **`WAIT`** |
| **`+7,535` rutas limpias** | **+0.848 pp** | **`[+0.437, +1.258]`** | **166 / 102** | **14.810** | **`0.000119`** | **Altamente significativo ($p < 0.001$)**, 4/4 cuartiles positivos → **`WAIT` (bajo umbral conservador 1 pp)** |
| **Lote 20× duplicado** | **-0.517 pp** | **`[-1.166, +0.106]`** | **277 / 316** | 2.435 | `0.1186` | Degrada media y peor cuartil (`-1.484 pp`) → **`REJECT`** |

---

## 3. Catálogo Pre-Verificado de Temas para la Demostración en Vivo

Todas estas consultas fueron **probadas en vivo el 15-Dic-2026** (`try/offgrid_research/loop7_verification.json`) contra las 4 fuentes abiertas sin API key (Wikipedia EN, arXiv, ALICIA–CONCYTEC Perú y DOAJ). Se recomienda precargar un *Snapshot Cache* de respaldo para estas 5 consultas por si el Wi-Fi del aula falla.

### 3.1 Consultas de búsqueda libre (Modo Smart Academic Search)

| # | Consulta en inglés (para mostrar en la UI) | Hits reales verificados | Tesis UNA Puno en Top-8 ALICIA | Cobertura Temas (Greedy vs **Q-Learning**) | Ganancia Utilidad **Q-Learning** | Por qué impacta ante el jurado |
|---|---|---|---:|---|---:|---|
| **1** | **`AI and precision agriculture for quinoa frost in the Altiplano`** | Wiki: 9 · arXiv: 925k · ALICIA: 12 · DOAJ: 2 (`3.47 s`) | **2 tesis UNA Puno** | `3/5` vs **`5/5`** | **`+15.9%`** (`11.26` vs `9.72`) | **Tema estrella local + mayor ganancia RL:** vincula IA con problemática agrícola directa de Puno |
| **2** | **`Automation models applied in Peru`** | Wiki: 1,323 · arXiv: 553k · ALICIA: **2,487** · DOAJ: 103 (`2.91 s`) | 0 (PUCP/UNI/UPC) | `4/5` vs **`5/5`** | **`+9.7%`** (`11.34` vs `10.34`) | **Consulta más abundante:** demuestra integración masiva de ingeniería peruana + RPA internacional |
| **3** | **`Solar photovoltaic renewable energy in the High Andes`** | Wiki: 21 · arXiv: 847k · ALICIA: 50 · DOAJ: 1 (`3.38 s`) | **6 de 8 tesis son UNA Puno** | `4/5` vs **`5/5`** | **`+3.4%`** (`11.53` vs `11.15`) | **Impacto institucional:** el 75% de resultados locales provienen de la propia universidad de la docente |
| **4** | **`Lake Titicaca water quality and pollution monitoring`** | Wiki: 14 · arXiv: 181k · ALICIA: 84 · DOAJ: 2 (`2.61 s`) | **3 tesis UNA Puno** | `5/5` vs **`5/5`** | `-1.0%` *(empate técnico)* | NMF descubre espontáneamente el tópico **`bahía interior, puno`** sin supervisión |
| **5** | **`Machine learning for offline rural education`** | Wiki: 261 · arXiv: 622k · ALICIA: 1 · DOAJ: 1 (`2.61 s`) | **1 tesis UNA Puno** | `5/5` vs **`5/5`** | `0.0%` *(empate)* | Meta-consulta sobre el propio propósito social de OFFGRID |

### 3.2 Rutas guiadas (Modo Guided Route — Grafo Wikispeedia)
1. **`Peru` → `Lake_Titicaca`:** predice `South_America`, `Bolivia`, `Inca_Empire`, `Andes`, `Lima`. Ideal para explicar visualmente el daño del lote envenenado 20× (que mete `Musical_instrument` en lugar de `Andes` y `Lima`).
2. **`Peru` → `Machu_Picchu`:** predice `Inca_Empire`, `Andes`, `South_America`, `Japan`, `Brazil` — demuestra el filtrado automático contra catálogo disponible.
