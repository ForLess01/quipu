# 15 — Arquitectura del Modelo ML/RL y Pipeline MLOps

> **Diseño central:** Separar inferencia/empaquetado sin GPU de entrenamiento por lotes (CT). Solo los lotes autorizados y limpios llegan a CT; la producción no cambia hasta aprobar los filtros y el piloto. Los presupuestos de latencia y memoria son estimaciones de diseño, no mediciones de producción.

---

## 1. Pipeline Online — Inferencia y Optimización de Paquete

La búsqueda federada identifica el tema solo por el `topic_id` de uno de los [cinco temas curados](10_METODOS_CRITERIOS_Y_TEMAS_DEMO.md), elegido explícitamente. El servidor utiliza la consulta editorial asociada al identificador y los filtros del [contrato API](06_CONTRATOS_API_Y_BASE_DE_DATOS.md). El texto libre se busca solo en el cliente sobre contenido local; no se transmite ni se deriva de él un identificador, clave de caché o valor de analítica.

```mermaid
flowchart LR
    DOCS["Docs crudos multi-fuente\n(15–40 docs de tema curado)"] --> NORM["1. Normalización Bilingüe\nUnicode · Stopwords EN+ES\nDeduplicación por título/DOI"]
    NORM --> RANK["2. Motor de Ranking Híbrido\n0.80 Okapi BM25\n+ 0.15 TF-IDF (1,2-gram)\n+ 0.05 TruncatedSVD"]
    NORM --> NMF["3. Modelado Temático NMF\ninit='nndsvda', K=3..5\nEtiquetas legibles top-4"]
    NORM --> SVD["4. TruncatedSVD sobre TF-IDF\nHasta 8D para clustering\n2D para Knowledge Map"]
    SVD --> CLUST["5. Clustering Dual\nK-Means (auto-K Silhouette)\n+ Ward Jerárquico (árbol)"]
    CLUST --> RL["6. Agente Q-Learning (MDP)\nEstado: (topic_mask, budget_bin)\nAcción: cluster -> doc top-rel\nvs Baseline Greedy Top-N"]
    RANK --> RL
    RL --> OUT["Paquete verificable\n+ Explicación + Comparativa RL vs Greedy"]
```

### 1.1 Formas de datos, contratos internos y latencia estimada

El objetivo interno es `< 400 ms` para procesar un corpus ya disponible (sin cosecha remota, transferencia ni arranque en frío); `~240 ms` es la suma estimada a 1 vCPU. El filtro de planificación de [T-ML-06](17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md) sigue siendo `< 500 ms`, con cobertura `>= Greedy`, cero duplicados y presupuesto estricto. Medir etapas y extremo a extremo por separado.

| Etapa | Entrada | Transformación | Salida | Latencia estimada (1 vCPU) |
|---|---|---|---|---:|
| **1. Normalizador** | Lista heterogénea `RawDoc[]` | Limpieza HTML/arXiv, decodificación de títulos y deduplicación por hash de título normalizado | `CleanDoc[]` ($N \le 40$) | ~10 ms |
| **2. Ranking híbrido** | `CleanDoc[]` + consulta editorial resuelta por `topic_id` | Okapi BM25 (`k1=1.5, b=0.75`) + `TfidfVectorizer` (EN+ES stopwords) + coseno SVD; pesos `0.80/0.15/0.05` congelados antes de test | Vector `rel_score` $\in [0,1]^N$ | ~35 ms |
| **3. NMF** | Matriz dispersa TF-IDF $X \in \mathbb{R}_{\ge 0}^{N \times V}$ | `NMF(n_components=K, init="nndsvda", random_state=42)` | $W \in \mathbb{R}^{N \times K}$ + top-4 palabras por tópico | ~45 ms |
| **4. TruncatedSVD** | $X$ dispersa | Proyección sin centrar, con hasta 8 componentes según las dimensiones disponibles; no es PCA (que centra los datos) | Proyección $Z$ y dos coordenadas para visualizar cuando hay dimensiones suficientes | ~20 ms |
| **5. Clustering Dual** | $Z$ | `KMeans` probando $K \in \{3,4,5\}$ eligiendo mayor Silhouette + `AgglomerativeClustering(linkage="ward")` | `cluster_id` por doc + árbol jerárquico JSON | ~40 ms |
| **6. Q-Learning MDP** | `rel_score`, `cluster_id`, `source`, `bytes`, `budget_bytes` | 700 episodios tabulares ($\alpha=0.2, \gamma=0.9, \epsilon: 0.45 \to 0.05$), colas internas por relevancia pura | Lista `rl_pack_ids` + `greedy_pack_ids` + métricas comparadas | ~90 ms |
| **Total Online** | — | — | Payload completo para `Pack Planner` | **~240 ms** |

`svd_2d` devuelve las dos primeras coordenadas de TruncatedSVD por documento o una lista vacía si faltan dimensiones. Solo `AI Inspector` presenta el mapa.

### 1.2 Modo Ruta Guiada (`Start → Goal` — Wikispeedia + Clickstream)
El diseño prevé cargar el artefacto preentrenado del **Champion activo** al iniciar FastAPI (estimación preliminar: `~18 MB` de RAM):
$$\text{score}(a, g, v) = \ln(1 + h_{a,v}) + \ln(1 + 8 m_{a,g,v}) + \ln(1 + 8 \cdot \mathbb{I}[v \to g]) + \ln\!\left(1 + \frac{32\,c_{g,v}}{\sqrt{1+f_v}}\right) + \ln(1 + cl_{a,\text{km}(g),v}) + \beta_{\text{local}} \cdot \tilde{p}_{\text{local}}(a,g,v)$$
donde $\beta_{\text{local}} \in \{0, 0.10, 0.25\}$ se ajusta por validación temporal sobre telemetría limpia autorizada. El anexo histórico no mide este ajuste con estudiantes.

---

## 2. Pipeline Offline — Continuous Training (CT), Cuarentena y Gobierno MLOps

```mermaid
flowchart TD
    TEL["1. Telemetría opt-in\nsession_token · local_seq · elapsed_ms\nUNIQUE event_id"] --> DET["2. Filtro Determinístico\nconsentimiento válido · entorno separado\ncatálogo válido · primer intento"]
    DET --> FEAT["3. Agregador de Sesiones\n5 features por sesión:\nevent_rate · dup_ratio · entropy\ninter_click_s · off_catalog_ratio"]
    FEAT --> ISO["4. Isolation Forest Gate\nn_estimators=200 · contamination=0.01\nlog1p del tiempo de lectura con tope previo"]
    ISO -->|Anómalas / Bots / Duplicados| QUAR["Cuarentena + Alerta TI\n(No entra al Feature Store)"]
    ISO -->|Sesiones Limpias| FS["5. Feature Store Versionado\nParquet + manifest.json (SHA-256)"]
    FS --> TRAIN["6. Entrenamiento Candidato\nEntrenar y ajustar fuera del test\nEval BEIR/SciFact + Wikispeedia"]
    TRAIN --> STAT["7. Validación Estadística\nBootstrap Pareado 2,000 (IC 95%)\nMcNemar bilateral binomial exacta\nRegresión por 4 cuartiles"]
    STAT --> GATE{"8. Puerta Champion–Challenger"}
    GATE --> BLK["BLOCK: integridad u offline fallan"]
    GATE --> REJ["REJECT: falla cuarentena o hay regresión"]
    GATE --> WAIT["WAIT: muestra, mejora o evidencia insuficientes"]
    GATE --> PIL["PROPOSE_PILOT → PROMOTE tras piloto sano"]
```

**Tiempo y privacidad.** Telemetría opt-in, apagada por defecto. Agrupar por entorno y `session_token` (UUID aleatorio por sesión). Ordenar por `local_seq` y derivar intervalos de diferencias de `elapsed_ms`, tiempo no decreciente desde el inicio de la sesión, medido con reloj monótono en el dispositivo. Mantener los valores originales en reenvíos. Si se pierde el origen del reloj, iniciar otra sesión; no calcular intervalos entre sesiones ni con secuencias o tiempos inválidos. `received_at` sirve para recepción y ventanas de ingesta, nunca para intervalos. No enviar notas, texto libre, GPS ni IP en payloads. `hashedIpAddress` pertenece al benchmark público de Wikispeedia, no al producto.

**Evitar fuga de test.** Separar cronológicamente entrenamiento, validación y test. Ajustar pesos, transformaciones aprendidas, umbrales y selección de hiperparámetros solo con entrenamiento/validación; congelarlos antes de evaluar. Mantener sesiones retenidas fuera del ajuste del detector. El caso `log1p(min(segundos, 180))` del ensayo de Wikispeedia se aplica a su medida por paso; las features de producto se calculan con intervalos locales válidos. Los resultados registrados en [el reporte de calidad](../data/feature_store/DATA_QUALITY_REPORT.json) y en [OFFGRID v2](../OFFGRID_MVP_v2.md) no sustituyen una nueva ventana de evaluación.

**Decisión de CT.** Aplicar en orden [las ocho compuertas del documento 17, §3](17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md), incluida la cuarentena por duplicados, anomalías, AUC, recall y falsos positivos. El máximo resultado automático es `PROPOSE_PILOT`. La promoción requiere un piloto sano y una operación autorizada y auditada según [el contrato, §2.3](06_CONTRATOS_API_Y_BASE_DE_DATOS.md).

---

## 3. Contrato de Artefactos en el Feature Store y Model Registry

### 3.1 Snapshot semilla actual y metas de versionado

El [manifiesto real](../data/feature_store/manifest.json) está directamente en `data/feature_store/`: `snapshot_id = "quipu-fs-2026-12-15-v1"`, `created_at = "2026-12-16T00:35:43Z"` y `files`, un mapa de nombre a `{bytes, sha256}`. Contiene exactamente:

| Archivo | Uso |
|---|---|
| `academic_seed_corpus.parquet` | Corpus precosechado para los cinco temas curados |
| `clickstream_es_2026_11.parquet` | Subgrafo de transiciones `link` de Wikimedia ES |
| `peru_guided_catalog.json` | Catálogo de fichas para rutas guiadas de Perú |

Los reportes de calidad del mismo directorio no están enumerados en `files`. Como meta futura, guardar snapshots inmutables en `data/feature_store/<snapshot_id>/`, registrar conteos y versiones de fuente, y materializar `wikispeedia_graph.parquet` y `scifact_eval_pack.json`. Esos dos archivos y campos adicionales no forman parte del snapshot semilla.

### 3.2 Estructura inmutable de un Release en Model Registry (`artifacts/releases/<release_id>/`)

Ejemplo de **esquema futuro**, no un release generado ni activo. Las métricas deben poblarse con la evaluación propia y auditable de cada release; no se rellenan combinando ensayos previos.

```json
{
  "release_id": "v1.0.0",
  "parent_release_id": null,
  "status": "candidate",
  "min_client_version": "1.0.0",
  "catalog_version": "2026.12.15",
  "feature_store_sha": "sha256:...",
  "hyperparameters": {
    "bm25": { "k1": 1.5, "b": 0.75 },
    "hybrid_weights": { "bm25": 0.80, "tfidf": 0.15, "svd": 0.05 },
    "kmeans_wikispeedia_k": 20,
    "isolation_forest": { "n_estimators": 200, "contamination": 0.01, "dwell_cap_s": 180.0, "dwell_transform": "log1p" },
    "q_learning": { "alpha": 0.2, "gamma": 0.9, "episodes": 700, "w_rel": 1.0, "w_topic": 0.8, "w_source": 0.6 }
  },
  "metrics": {},
  "artifact_files": {
    "route_model.joblib": "sha256:...",
    "isolation_forest.joblib": "sha256:...",
    "q_policy_config.json": "sha256:..."
  }
}
```

---

## 4. Presupuesto de Memoria en Producción (Azure Container Apps)

Estimación preliminar del contenedor completo; no hay medición de RSS/pico ni presupuesto validado de `< 120 MB`. Medir memoria en reposo y bajo carga en la imagen final, consignando workers, concurrencia, runtime y tamaño del catálogo.

| Componente cargado en RAM del contenedor | Memoria estimada |
|---|---:|
| Runtime Python 3.11 + FastAPI + Uvicorn (1–2 workers) | ~45 MB |
| Scikit-learn + NumPy + SciPy + Pandas | ~65 MB |
| Champion `route_model` + `isolation_forest` + Snapshot Cache | ~25 MB |
| TTL Query Cache (máx. 100 consultas activas) + pico de inferencia | ~35 MB |
| **Total estimado** | **~170 MB**; validar con los límites del contenedor real |
