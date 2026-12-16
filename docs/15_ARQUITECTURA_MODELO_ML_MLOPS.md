# 15 — Arquitectura del Modelo ML/RL y Pipeline MLOps

> **Diseño central:** Quipu separa explícitamente dos pipelines con ritmos y garantías distintos:
> 1. **Pipeline Online de Inferencia y Empaquetado** (ejecuta en `< 400 ms` por búsqueda del estudiante, sin GPU y con `< 120 MB` RAM).
> 2. **Pipeline Offline de Entrenamiento Continuo (CT) y Gobierno Champion–Challenger** (ejecuta por lotes en GitHub Actions / panel TI, protege producción con Isolation Forest y pruebas estadísticas pareadas).

---

## 1. Pipeline Online — Inferencia y Optimización de Paquete (`< 400 ms`)

```mermaid
flowchart LR
    DOCS["Docs crudos multi-fuente\n(15–40 docs + PDFs locales)"] --> NORM["1. Normalización Bilingüe\nUnicode · Stopwords EN+ES\nDeduplicación por título/DOI"]
    NORM --> RANK["2. Motor de Ranking Híbrido\n0.65 Okapi BM25\n+ 0.25 TF-IDF (1,2-gram)\n+ 0.10 TruncatedSVD"]
    NORM --> NMF["3. Modelado Temático NMF\ninit='nndsvda', K=3..5\nEtiquetas legibles top-4"]
    RANK --> SVD["4. Proyección SVD / PCA\n8D para clustering\n2D para Knowledge Map"]
    SVD --> CLUST["5. Clustering Dual\nK-Means (auto-K Silhouette)\n+ Ward Jerárquico (árbol)"]
    CLUST --> RL["6. Agente Q-Learning (MDP)\nEstado: (topic_mask, budget_bin)\nAcción: cluster -> doc top-rel\nvs Baseline Greedy Top-N"]
    RANK --> RL
    RL --> OUT["Paquete Óptimo Verificable\n+ Explicación + Comparativa RL vs Greedy"]
```

### 1.1 Formas de datos, contratos internos y latencia esperada

| Etapa | Entrada | Transformación exacta | Salida | Latencia (1 vCPU) |
|---|---|---|---|---:|
| **1. Normalizador** | Lista heterogénea `RawDoc[]` | Limpieza HTML/arXiv (compresión 81.1%), `unquote`, deduplicación por hash de título normalizado | `CleanDoc[]` ($N \le 40$) | ~10 ms |
| **2. Ranking Híbrido** | `CleanDoc[]` + `query` | `CountVectorizer` → Okapi BM25 (`k1=1.5, b=0.75`) + `TfidfVectorizer` (EN+ES stopwords) + coseno SVD (`0.65/0.25/0.10`) | Vector `rel_score` $\in [0,1]^N$ | ~35 ms |
| **3. NMF** | Matriz dispersa TF-IDF $X \in \mathbb{R}_{\ge 0}^{N \times V}$ | `NMF(n_components=K, init="nndsvda", random_state=42)` | $W \in \mathbb{R}^{N \times K}$ + top-4 palabras por tópico | ~45 ms |
| **4. SVD / PCA** | $X$ | `TruncatedSVD(n_components=min(8, N-1))` | $Z_8 \in \mathbb{R}^{N \times 8}$ + coordenadas `(x, y)` 2D | ~20 ms |
| **5. Clustering Dual** | $Z_8$ | `KMeans` probando $K \in \{3,4,5\}$ eligiendo mayor Silhouette + `AgglomerativeClustering(linkage="ward")` | `cluster_id` por doc + árbol jerárquico JSON | ~40 ms |
| **6. Q-Learning MDP** | `rel_score`, `cluster_id`, `source`, `bytes`, `budget_bytes` | 700 episodios tabulares ($\alpha=0.2, \gamma=0.9, \epsilon: 0.45 \to 0.05$), colas internas por relevancia pura | Lista `rl_pack_ids` + `greedy_pack_ids` + métricas comparadas | ~90 ms |
| **Total Online** | — | — | Payload completo para `Pack Planner` | **~240 ms** |

### 1.2 Modo Ruta Guiada (`Start → Goal` — Wikispeedia + Clickstream)
Usa el artefacto preentrenado del **Champion activo** cargado en memoria al iniciar FastAPI (~18 MB RAM):
$$\text{score}(a, g, v) = \ln(1 + h_{a,v}) + \ln(1 + 8 m_{a,g,v}) + \ln(1 + 8 \cdot \mathbb{I}[v \to g]) + \ln\!\left(1 + \frac{32\,c_{g,v}}{\sqrt{1+f_v}}\right) + \ln(1 + cl_{a,\text{km}(g),v}) + \beta_{\text{local}} \cdot \tilde{p}_{\text{local}}(a,g,v)$$
donde $\beta_{\text{local}} \in \{0, 0.10, 0.25\}$ se ajusta por validación temporal sobre telemetría limpia autorizada.

---

## 2. Pipeline Offline — Continuous Training (CT), Cuarentena y Gobierno MLOps

```mermaid
flowchart TD
    TEL["1. Telemetría Opt-In\n(PostgreSQL telemetry_events\nUNIQUE event_id)"] --> DET["2. Filtro Determinístico\nconsent=true · env separado\ncatálogo válido · primer intento"]
    DET --> FEAT["3. Agregador de Sesiones\n5 features por sesión:\nevent_rate · dup_ratio · entropy\ninter_click_s · off_catalog_ratio"]
    FEAT --> ISO["4. Isolation Forest Gate\n(n_estimators=200, contam=0.07)\nROC-AUC = 1.0000 en pruebas"]
    ISO -->|Anómalas / Bots / Duplicados| QUAR["Cuarentena + Alerta TI\n(No entra al Feature Store)"]
    ISO -->|Sesiones Limpias| FS["5. Feature Store Versionado\nParquet + manifest.json (SHA-256)"]
    FS --> TRAIN["6. Entrenamiento Candidato\nSplit cronológico estricto +\nTuning hiperparámetros +\nEval BEIR/SciFact + Wikispeedia"]
    TRAIN --> STAT["7. Validación Estadística\nBootstrap Pareado 2,000 (IC 95%)\n+ Prueba de McNemar (p-value)\n+ Regresión por 4 Cuartiles"]
    STAT --> GATE{"8. Puerta Champion–Challenger"}
    GATE -->|Fallo integridad / offline / datos| BLK["BLOCK"]
    GATE -->|Δ < 0 ó peor cuartil < -2pp ó bytes > +1pp| REJ["REJECT\nConservar Champion"]
    GATE -->|N < 500 ó Δ < +1pp ó CI_lo <= 0| WAIT["WAIT\nExplicar qué falta"]
    GATE -->|Supera todos los umbrales| PIL["PROPOSE_PILOT -> PROMOTE\nNuevo Release Inmutable + Rollback Ready"]
```

---

## 3. Contrato de Artefactos en el Feature Store y Model Registry

### 3.1 Estructura versionada del Feature Store (`data/feature_store/<snapshot_id>/`)
- `wikispeedia_graph.parquet`: aristas dirigidas + asignaciones `K-Means (k=20)` frozen.
- `clickstream_subgrafo.parquet`: transiciones `type == "link"` filtradas del dump Wikimedia 2026-11.
- `academic_seed_corpus.parquet`: snapshot pre-cosechado de las 5 consultas de demostración (fallback de alta disponibilidad).
- `scifact_eval_pack.json`: subconjunto oficial BEIR/SciFact para evaluación objetiva en CI/CT.
- `manifest.json`: `{ snapshot_id, created_at, row_counts, sha256_by_file, source_versions }`.

### 3.2 Estructura inmutable de un Release en Model Registry (`artifacts/releases/<release_id>/`)
```json
{
  "release_id": "v1.0.0",
  "parent_release_id": null,
  "status": "active",
  "min_client_version": "1.0.0",
  "catalog_version": "2026.12.15",
  "feature_store_sha": "sha256:...",
  "hyperparameters": {
    "bm25": { "k1": 1.5, "b": 0.75 },
    "hybrid_weights": { "bm25": 0.65, "tfidf": 0.25, "svd": 0.10 },
    "kmeans_wikispeedia_k": 20,
    "isolation_forest": { "n_estimators": 200, "contamination": 0.07 },
    "q_learning": { "alpha": 0.2, "gamma": 0.9, "episodes": 700, "w_rel": 1.0, "w_topic": 0.8, "w_source": 0.6 }
  },
  "metrics": {
    "scifact_ndcg5": 0.5575,
    "scifact_mrr5": 0.5362,
    "wikispeedia_top5": 0.6430,
    "isolation_forest_auc": 1.0,
    "rl_avg_topic_coverage": 1.0
  },
  "artifact_files": {
    "route_model.joblib": "sha256:...",
    "isolation_forest.joblib": "sha256:...",
    "q_policy_config.json": "sha256:..."
  }
}
```

---

## 4. Presupuesto de Memoria en Producción (Azure Container Apps)

| Componente cargado en RAM del contenedor | Memoria estimada |
|---|---:|
| Runtime Python 3.11 + FastAPI + Uvicorn (1–2 workers) | ~45 MB |
| Scikit-learn + NumPy + SciPy + Pandas | ~65 MB |
| Champion `route_model` + `isolation_forest` + Snapshot Cache | ~25 MB |
| TTL Query Cache (máx. 100 consultas activas) + pico de inferencia | ~35 MB |
| **Total esperado en producción** | **~170 MB** *(holgado bajo 512 MB y comodísimo en 1 GiB de Azure Container Apps)* |
