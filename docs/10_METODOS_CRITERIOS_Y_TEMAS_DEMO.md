# 10 — Métodos Matemáticos, Criterios de Decisión y Catálogo Curado de Demo

> **Decisión para la demo:** Ofrecer cinco temas curados y dos rutas guiadas. Mostrar las pruebas de las rutas por separado de los resultados históricos de conectores y no presentar estos últimos como disponibilidad actual.

---

## 1. Guía técnica completa de métodos y criterios

| Método | Fórmula / Idea matemática clave | Criterio de selección e hiperparámetros | Complejidad | Modo de fallo conocido y solución en OFFGRID |
|---|---|---|---|---|
| **TF-IDF Bilingüe** | $\text{tfidf}(t,d) = (1 + \log \text{tf}_{t,d}) \cdot \log\frac{1+N}{1+\text{df}_t}$ | `sublinear_tf=True`, `ngram_range=(1,2)`, `max_features=1200`, `stop_words=EN\|ES` | $O(N \cdot \bar{L})$ | Sin stopwords bilingües agrupa por idioma; **solución:** stopwords EN+ES + deduplicación |
| **TruncatedSVD** | $X \approx U_r \Sigma_r V_r^T$ sin centrar; LSA sobre TF-IDF disperso | Hasta `8` componentes para ranking/clustering y dos para visualizar; comparar varianza explicada y calidad en validación | Depende del solver y la dispersión | Componentes con signo, no etiquetas temáticas → usar NMF para etiquetas |
| **PCA** | Proyección de $X-\bar X$ sobre direcciones de máxima varianza | Reportarla solo si se aplica a datos centrados; una proyección 2D de TruncatedSVD no es PCA | Depende del solver y la representación | Centrar TF-IDF explícitamente puede eliminar la dispersión |
| **NMF** | $\min_{W,H \ge 0} \|X - WH\|_F^2$ (factorización aditiva no negativa) | `init="nndsvda"`, `n_components=K`; criterio: error Frobenius + coherencia de top-5 términos | $O(\text{iter} \cdot N \cdot D \cdot K)$ | Sensible a inicialización aleatoria → `nndsvda` determinística + semilla fija |
| **K-Means** | Minimiza inercia $\sum_{k=1}^K \sum_{x \in C_k} \|x - \mu_k\|^2$ | Máxima **Silhouette** entre $K \in \{3,4,5\}$ en búsqueda académica; Wikispeedia usa $K=20$ fijo, `Silhouette >= 0.90`; Davies–Bouldin es diagnóstico | $O(\text{iter} \cdot N \cdot K \cdot r)$ | Asume clusters convexos; en textos muy cortos puede variar → se fija `n_init=10` y se compara con Jerárquico |
| **Clustering Jerárquico (Ward)** | Fusión aglomerativa minimizando incremento de varianza intracluster $\Delta \text{SSE}$ | `linkage="ward"`, métrica euclidiana sobre SVD | $O(N^2)$ (rápido para $N \le 100$ docs por búsqueda) | Costoso si $N > 10,000$ → solo se aplica sobre resultados de consulta ($N \le 50$) o centroides |
| **Isolation Forest** | Score $s(x, n) = 2^{-E[h(x)] / c(n)}$: las anomalías se aíslan con menos particiones aleatorias | `n_estimators=200`, `contamination=0.01`; `log1p` del tiempo de lectura con tope previo de `180 s`; `ROC-AUC >= 0.98`, recall `>= 95%`, FP `<= 2%` | $O(t \cdot \psi \log \psi)$ | La cola larga de lectura puede elevar FP; ajustar solo en entrenamiento/validación y evaluar en sesiones retenidas |
| **Q-Learning (MDP)** | $Q(s,a) \leftarrow Q(s,a) + \alpha[r + \gamma \max_{a'} Q(s',a') - Q(s,a)]$ | Estado `(topic_bitmask, budget_bin)`, $\alpha=0.2$, $\gamma=0.9$, $\epsilon$-greedy decreciente, colas ordenadas por relevancia pura | $O(E \cdot B \cdot K)$; latencia por medir | Penalizar bytes en la recompensa, no al ordenar la cola; exigir cobertura `>= Greedy`, presupuesto estricto, cero duplicados y planificación `< 500 ms` |
| **Bootstrap pareado (IC 95%)** | Remuestrea con reemplazo $M=2{,}000$ veces el vector de diferencias $d_i = \text{cand}_i - \text{base}_i$ de las mismas decisiones | Exige `CI_lo > 0` y $\Delta \ge +1.0\text{ pp}$; peor cuartil `>= -2.0 pp` | $O(M \cdot N)$; latencia por medir | `N < 500` decisiones nuevas válidas → `WAIT` si no falló un filtro anterior |
| **McNemar bilateral binomial exacta** | Con $b$ aciertos exclusivos del candidato y $c$ del Champion, $X\sim\mathrm{Binomial}(b+c, 0.5)$ bajo la hipótesis nula; $p=\min(1,2P[X\le\min(b,c)])$. Si $b+c=0$, $p=1$ | Exige $p < 0.05$ junto con los demás filtros | Sobre los conteos de pares discordantes | Mide evidencia de asimetría, no magnitud ni bytes; informar junto con $\Delta$ e IC 95% |

---

## 2. Evidencia de Wikispeedia por corrida

**Anexo reproducido:** sobre `7,549` rutas, `4,854 → 4,921` con lote limpio (`166 / 99`, `+0.89 pp` → **`WAIT`**) y `4,815` con el lote 20× (`278 / 317`, `-0.52 pp` → **`REJECT`**). El anexo no emite IC ni $p$. Los 15 checks simulados no certifican el [protocolo de producción del documento 17](17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md).

**Corrida histórica `166 / 102`:** tabla atribuida a `try/offgrid_research/loop7_verification.json` (`N = 7,549`); no se recuperaron salida ni script. Sus $p$ son los informados por la **aproximación chi cuadrado con corrección de continuidad**, $\chi^2_{\text{cc}} = (|b-c|-1)^2/(b+c)$ para $b+c>0$, no por la prueba exacta del protocolo nuevo. Ni los IC ni los $p$ se transfieren al anexo:

| Escenario | $\Delta$ Top-5 | IC 95% Bootstrap (2,000) | $b$ gana / $c$ pierde | McNemar $\chi^2_{\text{cc}}$ | Valor-$p$ reportado | Lectura del antecedente |
|---|---:|---|---:|---:|---:|---|
| `+1,000` rutas limpias | +0.159 pp | `[-0.013, +0.332]` | 28 / 16 | 2.750 | `0.0973` | No significativo ($p \ge 0.05$) → **`WAIT`** |
| `+5,000` rutas limpias | +0.477 pp | `[+0.132, +0.848]` | 117 / 81 | 6.187 | `0.0129` | Significativo ($p < 0.05$), <1 pp → **`WAIT`** |
| **`+7,535` rutas limpias** | **+0.848 pp** | **`[+0.437, +1.258]`** | **166 / 102** | **14.810** | **`0.000119`** | **`WAIT`** por debajo de `+1.0 pp`, aunque el $p$ reportado sea bajo |
| **Lote 20× duplicado** | **-0.517 pp** | **`[-1.166, +0.106]`** | **277 / 316** | 2.435 | `0.1186` | **`REJECT`** por regresión global; `-1.484 pp` en el peor cuartil no cruza `-2.0 pp` |

---

## 3. Catálogo curado para la demostración

En búsqueda federada, **`topic_id` es la única referencia al tema**. El cliente envía uno de estos cinco valores tras una selección explícita, con los filtros validados del [contrato API](06_CONTRATOS_API_Y_BASE_DE_DATOS.md). El servidor resuelve la consulta editorial a partir del catálogo. La búsqueda por texto libre se ejecuta **solo en el dispositivo** sobre contenido local; nunca viaja en IDs, payloads, logs, analítica ni claves de caché. Para la demo sin red, usar el corpus semilla de los cinco temas.

### 3.1 Temas de Smart Academic Search y mediciones históricas

Los hits, tiempos, tesis y métricas RL se atribuyen al ensayo del 15-Dic-2026 contra Wikipedia EN, arXiv, ALICIA–CONCYTEC y DOAJ (`loop7_verification.json`, no recuperado). Son antecedentes, no resultados en vivo garantizados ni prueba de los tres presupuestos de CI.

| `topic_id` | Tema editorial en inglés (etiqueta de UI) | Hits reportados | Tesis UNA Puno en Top-8 ALICIA | Cobertura Temas (Greedy vs **Q-Learning**) | Ganancia Utilidad **Q-Learning** | Contexto de demo |
|---|---|---|---:|---|---:|---|
| `quinoa_frost_altiplano` | **`AI and precision agriculture for quinoa frost in the Altiplano`** | Wiki: 9 · arXiv: 925k · ALICIA: 12 · DOAJ: 2 (`3.47 s`) | **2 tesis UNA Puno** | `3/5` vs **`5/5`** | **`+15.9%`** (`11.26` vs `9.72`) | Vincula IA con un problema agrícola de Puno |
| `automation_peru` | **`Automation models applied in Peru`** | Wiki: 1,323 · arXiv: 553k · ALICIA: **2,487** · DOAJ: 103 (`2.91 s`) | 0 (PUCP/UNI/UPC) | `4/5` vs **`5/5`** | **`+9.7%`** (`11.34` vs `10.34`) | Ingeniería peruana y RPA internacional |
| `solar_andes` | **`Solar photovoltaic renewable energy in the High Andes`** | Wiki: 21 · arXiv: 847k · ALICIA: 50 · DOAJ: 1 (`3.38 s`) | **6 de 8 tesis son UNA Puno** | `4/5` vs **`5/5`** | **`+3.4%`** (`11.53` vs `11.15`) | Alta presencia de tesis de la universidad |
| `lake_titicaca_water` | **`Lake Titicaca water quality and pollution monitoring`** | Wiki: 14 · arXiv: 181k · ALICIA: 84 · DOAJ: 2 (`2.61 s`) | **3 tesis UNA Puno** | `5/5` vs **`5/5`** | `-1.0%` *(empate en cobertura, no en utilidad)* | Tópico NMF reportado: **`bahía interior, puno`** |
| `offline_ml_education` | **`Machine learning for offline rural education`** | Wiki: 261 · arXiv: 622k · ALICIA: 1 · DOAJ: 1 (`2.61 s`) | **1 tesis UNA Puno** | `5/5` vs **`5/5`** | `0.0%` *(empate)* | El tema conecta con el propósito educativo de Quipu |

### 3.2 Rutas guiadas: predicciones del anexo reproducido
Son salidas del grafo histórico completo, no de la corrida `166 / 102` ni del catálogo publicado. En la app, solo se sugieren enlaces válidos con fichas disponibles en el catálogo.

| Ruta | Base y lote limpio (mismo orden) | Lote 20× duplicado |
|---|---|---|
| `Peru` → `Lake_Titicaca` | `South_America`, `Bolivia`, `Inca_Empire`, `Andes`, `Lima` | `South_America`, `Inca_Empire`, `Bolivia`, `Argentina`, `Musical_instrument` |
| `Peru` → `Machu_Picchu` | `Inca_Empire`, `Andes`, `South_America`, `Japan`, `Brazil` | `Andes`, `Inca_Empire`, `Japan`, `Argentina`, `Musical_instrument` |
