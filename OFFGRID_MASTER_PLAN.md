# Quipu (antes OFFGRID) — Documento Central del Proyecto (Hub de Arquitectura, Datos, ML y MLOps)

> **Identidad oficial del producto:** **`Quipu`** — *Predictive Offline Knowledge Engine*. Inspirado en el sistema andino de nudos que comprimía y transportaba conocimiento portátil sin papel ni conexión.

> **Resumen ejecutivo.** Quipu evoluciona de un lector offline de catálogo cerrado (`OFFGRID_MVP_v2.md`) a un **buscador académico inteligente con empaquetado predictivo offline y gobierno MLOps Champion–Challenger**. El estudiante escribe cualquier consulta en lenguaje natural (por ejemplo, *"Automation models applied in Peru"*), el sistema descubre y consolida conocimiento de fuentes académicas abiertas verificadas (Wikipedia, arXiv, ALICIA–CONCYTEC Perú, LA Referencia, DOAJ, CrossRef y PDFs propios), organiza el contenido mediante aprendizaje no supervisado, optimiza qué descargar dentro de un presupuesto de almacenamiento/tiempo usando Aprendizaje por Refuerzo (Q-Learning) y opera con pipelines automatizados CI/CD/CT y cuarentena contra datos contaminados.

> [!IMPORTANT]
> **Requisito obligatorio de rúbrica (SIS320):** La interfaz de usuario desplegada en producción debe operar **en inglés** (3/20 puntos de la evaluación en `Indicaciones.md`). El motor de búsqueda y el procesamiento de texto soportan consultas y documentos **bilingües (inglés y español)** para integrar investigación peruana (ALICIA–CONCYTEC, incluyendo tesis de la UNA Puno) junto con literatura internacional (arXiv, Wikipedia EN, DOAJ).

---

## Mapa completo de la documentación del proyecto

Este archivo es el **índice central**. Cada bloque crítico está detallado en su propio documento verificable para evitar lagunas conceptuales u operativas:

### Documentos troncales de ingeniería y curso
| Documento | Qué resuelve |
|---|---|
| [docs/01_REQUISITOS_Y_RUBRICA.md](docs/01_REQUISITOS_Y_RUBRICA.md) | Mapeo 1-a-1 de `Indicaciones.md` y el sílabo (semanas 10–18), desglose 20/20 pts, checklist previo a la sustentación |
| [docs/02_PERFIL_CRITERIOS_Y_FLUJO_MLOPS.md](docs/02_PERFIL_CRITERIOS_Y_FLUJO_MLOPS.md) | Mentalidad y criterios de un ingeniero ML/MLOps senior (Chip Huyen + Google ML Rules), skills, flujo de 9 etapas y anti-patrones |
| [docs/03_CONSIDERACIONES_RIESGOS_Y_DEFENSA.md](docs/03_CONSIDERACIONES_RIESGOS_Y_DEFENSA.md) | Límites reales de PWA Chrome/Safari y Render/Supabase/Cloudflare, matriz de 9 riesgos con mitigación y respuestas a preguntas duras del jurado |
| [docs/04_BITACORA_INVESTIGACION.md](docs/04_BITACORA_INVESTIGACION.md) | Bitácora cronológica y honesta de los 9 bucles de investigación (códigos HTTP, latencias, errores, gotchas y checks de cierre) |
| [docs/05_SKILLS_Y_ESTANDARES.md](docs/05_SKILLS_Y_ESTANDARES.md) | Inventario auditado de skills locales y las 5 skills instaladas del ecosistema `skills.sh` |
| [docs/06_CONTRATOS_API_Y_BASE_DE_DATOS.md](docs/06_CONTRATOS_API_Y_BASE_DE_DATOS.md) | DDL SQL completo (Supabase/PostgreSQL), contratos REST FastAPI, esquema IndexedDB + SHA-256 y especificación de los 4 workflows CI/CD/CT/Monitoring |
| [docs/07_ARQUITECTURA_ML_Y_BENCHMARKS.md](docs/07_ARQUITECTURA_ML_Y_BENCHMARKS.md) | Curvas de tuning de hiperparámetros, **IC 95% bootstrap pareado (2,000 remuestreos)**, benchmark multi-dominio (incluyendo Lago Titicaca / Puno) y compresión arXiv HTML (81.1%) |
| [docs/08_HARDWARE_CLIS_Y_ESTRATEGIA_DEPLOY.md](docs/08_HARDWARE_CLIS_Y_ESTRATEGIA_DEPLOY.md) | Auditoría de tu Mac **M5 Pro (24 GB)**, CLIs autenticados (`gh`, `az Azure for Students`, `vercel`, `supabase`, `gcloud`) y estrategia óptima **$0 sin cold start** |
| [docs/09_DESARROLLO_WEB_MOVIL_RESPONSIVE_Y_GRAFICAS.md](docs/09_DESARROLLO_WEB_MOVIL_RESPONSIVE_Y_GRAFICAS.md) | Guía Mobile-First PWA (`375px`–`1800px`), ergonomía táctil, estados UX completos, micro-interacciones y especificación de las **8 gráficas ML/MLOps** en Recharts/SVG |
| [docs/10_METODOS_CRITERIOS_Y_TEMAS_DEMO.md](docs/10_METODOS_CRITERIOS_Y_TEMAS_DEMO.md) | Fórmulas, complejidad, modos de fallo, **prueba exacta de McNemar** y catálogo pre-verificado de **5 temas de demo** con tesis reales de la **UNA Puno** |
| [docs/11_PRODUCTO_ESPERADO_PRD.md](docs/11_PRODUCTO_ESPERADO_PRD.md) | **PRD profesional de Quipu v1.0:** definición completa de los 5 módulos no-básicos, motor dual, estudio de lectura offline, consola MLOps y criterios de aceptación |
| [docs/12_LIMITACIONES_Y_RESTRICCIONES.md](docs/12_LIMITACIONES_Y_RESTRICCIONES.md) | **Limitaciones y fronteras explícitas:** rate limits verificados, ML/RAM sin PyTorch, PWA iOS/Android, costos Azure/Supabase, privacidad, licencias y exclusiones de v1.0 |
| [docs/13_ARQUITECTURA_UI_UX.md](docs/13_ARQUITECTURA_UI_UX.md) | **Arquitectura de UI/UX:** Sitemap, Design Tokens en 3 capas (alineados a Quipu #10), 4 User Journeys, Wireframes móvil `375px` / escritorio `1280px` y estado React/IndexedDB |
| [docs/14_ARQUITECTURA_SISTEMA_APP.md](docs/14_ARQUITECTURA_SISTEMA_APP.md) | **Arquitectura del Sistema (C4):** Contexto, Contenedores (Vercel + Azure Container Apps + Supabase), Clean Architecture backend/frontend, flujo anti-`429`, máquina offline y seguridad |
| [docs/15_ARQUITECTURA_MODELO_ML_MLOPS.md](docs/15_ARQUITECTURA_MODELO_ML_MLOPS.md) | **Arquitectura del Modelo ML/RL y MLOps:** Pipeline Online (`~240 ms`), Pipeline Offline CT + Isolation Forest + Champion–Challenger, contrato de artefactos y presupuesto RAM (`~170 MB`) |

### Documentos dedicados por dataset y fuente externa
| Documento | Contenido verificado |
|---|---|
| [docs/datasets/01_wikispeedia.md](docs/datasets/01_wikispeedia.md) | Stanford SNAP (`51,318` rutas, `119,882` aristas), perfil estadístico, gotcha de encabezado y benchmark temporal reproducido |
| [docs/datasets/02_wikimedia_clickstream.md](docs/datasets/02_wikimedia_clickstream.md) | Dump real de Noviembre 2026 (`eswiki` 42 MB / `enwiki` 441 MB), filtro `type == "link"` y actualización mensual CT |
| [docs/datasets/03_wikipedia_api.md](docs/datasets/03_wikipedia_api.md) | Wikipedia Action API + REST API (EN & ES), texto plano completo, grafo de enlaces internos y atribución CC BY-SA 4.0 |
| [docs/datasets/04_alicia_concytec_y_la_referencia.md](docs/datasets/04_alicia_concytec_y_la_referencia.md) | ALICIA–CONCYTEC Perú (2,487 tesis + 32 tesis UNA Puno) y LA Referencia LatAm; taxonomía OCDE, duplicados y bloqueo anti-bot en Handles |
| [docs/datasets/05_arxiv_doaj_y_crossref.md](docs/datasets/05_arxiv_doaj_y_crossref.md) | arXiv (Atom + **HTML full-text 0.28 s** + PDF), DOAJ Open Access (EN/ES), CrossRef y carga de PDFs propios |
| [docs/datasets/06_fuentes_bloqueadas_y_alternativas.md](docs/datasets/06_fuentes_bloqueadas_y_alternativas.md) | Constancia honesta de OpenAlex (`429`), SciELO (`403`), Semantic Scholar (`429`), CORE (`429`), Europe PMC (timeout) y contingencias |
| [docs/datasets/07_auditoria_calidad_y_beir_scifact.md](docs/datasets/07_auditoria_calidad_y_beir_scifact.md) | **Auditoría final de calidad:** benchmark objetivo **BEIR/SciFact** (`NDCG@5 = 0.5575`, `MRR@5 = 0.5362`), **Wikibooks EN/ES** (`200 OK`) y descarte fundamentado de OULAD |

---

## 1. Diferenciación frente a Google, Moodle, TikTok y Kiwix

Cuando el jurado pregunte *"¿Por qué no usar Google, Moodle o descargar PDFs manualmente?"*, la respuesta técnica se resume en cinco capacidades estructurales que esas herramientas no cubren juntas:

| Capacidad | Google Search | Moodle App | TikTok Offline | Kiwix (Wikipedia offline) | **OFFGRID** |
|---|---|---|---|---|---|
| Búsqueda libre en lenguaje natural | Sí (solo online) | No (solo cursos asignados) | No (feed de video) | Parcial (títulos locales) | **Sí (online multi-fuente + búsqueda local offline)** |
| Funciona al 100% sin Internet (modo avión) | **No** (falla al abrir enlaces) | Sí (descarga manual) | Parcial (lotes fijos de video) | Sí | **Sí (PWA + IndexedDB + Cache Storage)** |
| Empaquetado predictivo bajo presupuesto (MB / tiempo) | **No** (lista plana de enlaces) | **No** (descarga curso entero) | **No** (secuencial) | **No** (descarga dumps de GB) | **Sí (Q-Learning maximiza relevancia + subtemas + fuentes dentro del tope en MB)** |
| Organización temática automática (cold-start) | **No** (ranking lineal) | Manual por docente | **No** | **No** | **Sí (TF-IDF + NMF + K-Means + Jerárquico)** |
| Captura de consultas fallidas sin red + mejora controlada | **No** | **No** | Opaco / propietario | **No** | **Sí (cola offline opt-in + Isolation Forest + Champion–Challenger + rollback)** |

**Diferencia central frente a Google:** Google devuelve una lista de hipervínculos que asumen conectividad permanente y ancho de banda ilimitado; si el estudiante viaja entre Puno e Ilave y abre un enlace que no cargó, pierde acceso al conocimiento. OFFGRID transforma una consulta en un **paquete de estudio autocontenido, verificable (SHA-256), diversificado por subtemas y ejecutable sin red**, cuyo motor de selección se reentrena y audita automáticamente sin degradar dispositivos desconectados.

---

## 2. Inventario Verificado de Datasets y Fuentes Externas

Todas las fuentes listadas abajo fueron **probadas y/o descargadas el 15 de diciembre de 2026** en `try/offgrid_research/`. No se incluyen fuentes teóricas sin verificación de respuesta HTTP.

### 2.1 Datasets offline para entrenamiento, Feature Store y evaluación

| Dataset | Estado verificado | Tamaño real | Contenido y esquema verificado | Rol en OFFGRID |
|---|---|---|---|---|
| **Wikispeedia (Stanford SNAP)** | Descargado y reproducido (`try/offgrid_research/wikispeedia/`) | 8.98 MB total (`paths_finished.tsv` 5.6 MB, `links.tsv` 3.1 MB, `categories.tsv` 284 KB) | `51,318` rutas humanas con timestamp, `119,882` aristas dirigidas, `5,204` categorías en 15 áreas | Benchmark histórico de navegación en grafo, split temporal (`35,406` / `7,535` / `7,549`) y simulación de degradación por lotes duplicados |
| **Wikimedia Clickstream (Nov 2026)** | Verificado en vivo (`dumps.wikimedia.org/other/clickstream/2026-11/`, publicado 03-Dic-2026) | `eswiki`: **42.0 MB** (`tsv.gz`); `enwiki`: 440.9 MB | Columnas `prev`, `curr`, `type` (`link`/`external`/`other`), `n` (conteo real de clics mensuales) | Transiciones reales actuales entre artículos de Wikipedia para enriquecer el predictor de enlaces sin depender solo de 2009–2013 |
| **Corpus Académico Multifuente (Snapshot propio)** | Cosechado en vivo en 4.07 s (`try/offgrid_research/academic_corpus_sample.json`) | ~1–5 MB en Parquet (para 300–1,000 docs semilla) | `id`, `source`, `lang`, `title`, `text`, `bytes`, `url`, `subjects`, `year` | Semilla inicial del Feature Store y conjunto de evaluación reproducible para CI/CT en GitHub Actions |

### 2.2 Conectores de fuentes académicas en vivo (verificados por HTTP)

| Fuente | Endpoint probado | Estado HTTP y latencia | Auth / API Key | Campos verificados | Uso en OFFGRID |
|---|---|---|---|---|---|
| **ALICIA – CONCYTEC (Perú)** | `https://alicia.concytec.gob.pe/vufind/api/v1/search?lookfor=...&field[]=summary&field[]=subjects&field[]=urls&field[]=institutions` | **`200 OK` (0.34–0.37 s)** — 2,487 tesis (*automatizacion peru*) + **32 tesis UNA Puno** | **Ninguna** | `id`, `title`, `authors`, `subjects` (OCDE), `summary` (~1,400 chars), `institutions`, `urls` (nota: Handles DSpace pueden tener reto anti-bot; ver `04_alicia...md`) | **Conector estrella local:** tesis peruanas y de UNA Puno reales |
| **LA Referencia (LatAm)** | `https://www.lareferencia.info/vufind/api/v1/search?lookfor=...` | **`200 OK` (1.08 s)** — 48 registros LatAm | **Ninguna** | Metadatos VuFind de repositorios abiertos latinoamericanos | Cobertura académica regional complementaria |
| **Wikipedia Action & REST API (EN & ES)** | `https://{en,es}.wikipedia.org/w/api.php?action=query&prop=extracts\|links\|categories` | **`200 OK` (0.42–0.72 s)** | **Ninguna** | Texto plano completo, resúmenes REST, hipervínculos internos (grafo real), categorías, bytes exactos | Base conceptual + grafo navegable de artículos enciclopédicos |
| **arXiv API + HTML Full-Text** | `https://export.arxiv.org/api/query?search_query=all:...` y `https://arxiv.org/html/{id}` | **`200 OK` (0.28–0.69 s)** | **Ninguna** | Abstracts, categorías, **texto completo HTML ligero (~153 KB)** y PDF directo (~195 KB) | Artículos científicos en CS, IA, ingeniería y automatización |
| **DOAJ API** | `https://doaj.org/api/search/articles/{query}?pageSize=10` | **`200 OK` (0.79 s)** | **Ninguna** | `title`, `abstract`, `year`, `journal.language` (EN/ES), `link` open-access | Revistas científicas open-access revisadas por pares (incluye LatAm) |
| **CrossRef API** | `https://api.crossref.org/works?query=...&mailto=...` | **`200 OK` (0.72 s)** | **Ninguna** (polite pool) | `DOI`, `title`, `abstract` (parcial), editorial, citas | Respaldo bibliográfico masivo (1.8M+ registros) |
| **OpenAlex API** | `https://api.openalex.org/works?search=...` | **`429 Too Many Requests`** sin API key (cuota compartida por IP agotada) | **Requiere API key gratuita** (`?api_key=...`) | Metadatos CC0, abstracts invertidos, filtro `country_code:PE`, estado Open Access | **Conector opcional:** se activa automáticamente si existe `OPENALEX_API_KEY` en entorno |
| **SciELO** | `search.scielo.org` (`403 Forbidden`) / `articlemeta.scielo.org` (`200 OK`, 0.81 s) | Web bloqueada por anti-bot; ArticleMeta activo | Ninguna | Identificadores de revistas y metadatos por colección (`collection=per`) | Cubierto indirectamente vía DOAJ/CrossRef y opcionalmente ArticleMeta (evitar scraping frágil) |
| **PDFs propios del estudiante** | Carga local en el cliente / endpoint `/api/ingest/pdf` | Local | N/A | Texto extraído con `pypdf`/`pdfjs-dist`, tamaño real en bytes | Permite sumar sílabos, separatas y apuntes del curso al mismo espacio semántico offline |

### 2.3 Hallazgos empíricos críticos detectados al probar los datos

1. **Contaminación por idioma en TF-IDF/NMF:** Al mezclar fuentes en inglés (arXiv, Wikipedia EN) y español (ALICIA–CONCYTEC), TF-IDF sin lista de *stopwords* bilingüe generó tópicos dominados por conectores (`and/the/of` vs `de/el/la`). **Solución verificada:** lista combinada `ENGLISH_STOP_WORDS | SPANISH_STOP_WORDS` + normalización ligera, logrando tópicos temáticos limpios (`machine learning`, `automatización de procesos`, `industrial automation`).
2. **Duplicados reales en ALICIA–CONCYTEC:** Una misma consulta devolvió tesis repetidas con distinto identificador interno pero título idéntico. **Solución verificada:** deduplicación determinística por hash de título normalizado + DOI/URL antes de vectorizar (`39 → 37` documentos únicos en la prueba).
3. **Resolución de la objeción sobre K-Means:** En `OFFGRID_MVP_v2.md`, agregar K-Means sobre coocurrencias históricas de Wikispeedia empataba/bajaba 3 aciertos (`1,723` vs `1,720`). Al evolucionar a **búsqueda libre multi-fuente (cold-start)**, las tablas de coocurrencia no existen para documentos nuevos de arXiv o ALICIA; aquí K-Means, Jerárquico y NMF son **indispensables** para descubrir subtemas y alimentar el espacio de estados de Q-Learning.

---

## 3. Arquitectura de Machine Learning (Unidad 2 — Cada Algoritmo Justificado)

Ningún algoritmo está incluido solo para "cumplir el sílabo". Cada técnica resuelve un cuello de botella medible dentro de dos flujos claros: **Flujo de Descubrimiento y Empaquetado** (tiempo de consulta) y **Flujo de Gobierno y Aprendizaje Continuo** (MLOps).

```mermaid
flowchart LR
    Q["Consulta libre del usuario\n+ Presupuesto (MB / min)"] --> HARV["Conectores Multi-Fuente\nWiki + arXiv + ALICIA + DOAJ + PDFs"]
    HARV --> DEDUP["Limpieza + Deduplicación\n+ Stopwords EN/ES"]
    DEDUP --> TFIDF["TF-IDF Bilingüe\n(Feature Store)"]
    TFIDF --> SVD["TruncatedSVD / PCA\nEspacio semántico + Mapa 2D"]
    TFIDF --> NMF["NMF\nTemas latentes interpretables"]
    SVD --> KM["K-Means + Clustering Jerárquico\nSubtemas y árbol conceptual"]
    KM --> RL["Q-Learning (RL)\nSelección bajo presupuesto MB"]
    WIKI["Grafo Wikispeedia / Clickstream\n(enlaces conocidos)"] --> RL
    RL --> PACK["Paquete Offline Verificado\n(IndexedDB + SHA-256)"]
```

### 3.1 Mapa técnico de los modelos y evidencia experimental

| Técnica (Unidad 2) | Problema concreto que resuelve | Hiperparámetros clave a optimizar | Métrica de evaluación | Evidencia ya verificada (`try/offgrid_research/`) |
|---|---|---|---|---|
| **TF-IDF + TruncatedSVD (PCA)** | Representar consultas y documentos nuevos sin historial previo; proyectar mapa 2D de conocimiento | `max_features`, `ngram_range=(1,2)`, `n_components` (8–16) | Varianza explicada acumulada, similitud coseno | `10` componentes explican `41.4%` de varianza sobre 39 docs heterogéneos en <0.1 s |
| **NMF** | Extraer tópicos humanos legibles ("por qué este documento entra al paquete") | `n_components` (3–6), `init="nndsvda"`, regularización `alpha_W` | Error de reconstrucción Frobenius + coherencia de términos top-5 | Separa limpiamente ML, automatización laboral en Perú (ES), automatización industrial (EN) y outliers |
| **K-Means** | Particionar resultados de búsqueda en clusters temáticos para evitar paquetes redundantes | `k` (3–8), `n_init=10` (selección automática por Silhouette) | Silhouette Score, Davies-Bouldin | `Silhouette = 0.187–0.238` en corpus bilingüe corto; define los estados de diversidad de Q-Learning |
| **Clustering Jerárquico (Ward)** | Construir la jerarquía tema → subtema visible en la interfaz de estudio | `linkage` (`ward`/`average`), umbral de distancia | Silhouette Score, correlación cofenética | `Silhouette = 0.204–0.415` (supera a K-Means en estructura jerárquica de subtemas) |
| **Isolation Forest** | **Puerta de Cuarentena MLOps:** detectar sesiones anómalas, bots, reenvíos masivos o telemetría corrupta antes de reentrenar | `n_estimators=200`, `contamination=0.05–0.10`, `max_samples` | ROC-AUC, Recall de lotes tóxicos, tasa de falsos positivos | **`ROC-AUC = 1.0000`**: atrapó **30/30** sesiones envenenadas con solo **1/400** falsos positivos |
| **Q-Learning (RL)** | Optimizar qué documentos descargar bajo límite estricto de bytes/tiempo maximizando relevancia + cobertura temática + diversidad de fuentes | `alpha` (0.1–0.3), `gamma` (0.85–0.95), `epsilon_decay`, pesos de recompensa | Utilidad acumulada, cobertura de clusters, cobertura de fuentes, bytes desperdiciados | Bajo 60 KB: **Q-Learning** logra utilidad **`12.20`** (`10` docs, **`4/4` fuentes**, `52.8 KB`) vs **Google Top-N Greedy** **`9.32`** (`7` docs, `2/4` tópicos, `59.5 KB`) → **+31% de utilidad usando 11% menos espacio** |
| **Predictor de Transiciones (Wikispeedia / Clickstream)** | Predecir el próximo enlace dentro de grafos navegables conocidos (modo ruta A → B) | Pesos de transición local (`0`, `0.10`, `0.25`) en validación temporal | Top-5 Hit Rate, Ganancias/Pérdidas netas, IC 95% bootstrap | Reproducido exacto: `64.30%` base → `65.19%` (+7,535 rutas limpias) vs **`63.78%`** (lote duplicado 20×) |

### 3.2 Formulación exacta del entorno Q-Learning (MDP)

Para que sea defendible ante preguntas de la Semana 14–16 (MDP y recompensas):
- **Estado $s_t = (\text{topic\_bitmask}, \text{budget\_bin})$:** bitmask de clusters temáticos ya cubiertos en el paquete ($2^K$ combinaciones) × tramo de presupuesto restante en bytes (4 niveles: `75–100%`, `50–75%`, `25–50%`, `0–25%`). Espacio compacto y tabular ($16 \times 4 = 64$ estados para $K=4$), converge en <200 ms.
- **Acción $a_t \in \{0, \dots, K-1\}$:** seleccionar el cluster temático del cual extraer el siguiente documento no incluido con mejor relación relevancia/costo en bytes que quepa en el presupuesto restante.
- **Recompensa $r_t$:**
  $$r_t = w_{\text{rel}} \cdot \text{rel}(d) + w_{\text{topic}} \cdot \mathbb{I}[\text{cluster}(d) \notin \mathcal{C}_t] + w_{\text{src}} \cdot \mathbb{I}[\text{source}(d) \notin \mathcal{S}_t] - w_{\text{waste}} \cdot \frac{\text{bytes}(d)}{B_{\max}}$$
- **Retroalimentación offline real:** cuando el estudiante retorna con conexión (si dio consentimiento), abrir un documento descargado suma recompensa positiva; solicitar un documento ausente genera señal de oportunidad perdida; los pesos de recompensa se recalibran en el ciclo CT.

---

## 4. Diseño del Producto, Usuarios y Pantallas (UI en Inglés)

Se conservan los tres perfiles y el rigor de privacidad de `OFFGRID_MVP_v2.md`, adaptados a la experiencia de buscador académico inteligente.

### 4.1 Perfiles de usuario

| Perfil | Responsabilidades en la app | Restricciones |
|---|---|---|
| **Student** (sin cuenta obligatoria) | Buscar en lenguaje natural, definir presupuesto (MB / tiempo / idioma / fuentes), explorar mapa de subtemas, descargar paquete offline, leer sin Internet, tomar apuntes locales, encolar lecturas faltantes, activar/revocar telemetría | Sin acceso al panel MLOps ni a datos de terceros |
| **Academic Editor** (vía repositorio + carga PDF) | Mantener la colección curada offline de respaldo y subir separatas/PDFs versionados | Cambios auditados vía Pull Request (pasan CI) |
| **IT / MLOps Administrator** (acceso protegido) | Auditar lotes de telemetría, revisar cuarentena de Isolation Forest, comparar Champion vs Challenger, aprobar piloto o ejecutar rollback con motivo registrado | No ve apuntes ni texto libre de búsquedas; no puede saltarse las pruebas automáticas de CI |

### 4.2 Pantallas del MVP (interfaz 100% en inglés)

1. **`Explore` (Smart Academic Search):** barra de búsqueda libre (ej. *"Automation models applied in Peru"*), chips de presupuesto (`Max Storage: 5 / 25 / 100 MB`, `Study Time: 15 / 45 min`, `Sources: Wiki, arXiv, ALICIA, DOAJ`), opción de subir PDF propio y modo alternativo *"Guided Route (Start → Goal)"* sobre el grafo de Wikispeedia/Wikipedia.
2. **`Pack Planner` (AI Pack Preview):** muestra el paquete armado por Q-Learning frente a la comparación *Greedy Top-N* (cobertura de temas NMF, mapa 2D PCA, árbol jerárquico de subtemas, fuentes incluidas, tamaño medido en KB/MB, fijar o retirar documentos) y botón **`Download Offline Pack`**.
3. **`Offline Library` & `Reader`:** lista de paquetes con barra de progreso real, hash SHA-256 verificado, estado `Ready Offline`, lector limpio de artículos/abstracts/PDFs con apuntes locales en IndexedDB y enlaces rotulados `Saved` vs `Requires Internet` (que permiten guardar en `Pending Queue`).
4. **`Pending` & `Settings`:** cola de lecturas solicitadas sin red (`Download Now` al recuperar señal), uso real de almacenamiento, interruptor opt-in **desactivado por defecto** (*"Share anonymized usage signals"*), botón para purgar datos locales y versión activa del modelo/catálogo.
5. **`Admin MLOps Console` (ruta `/admin`):** cuatro pestañas con datos reales del backend:
   - `Telemetry & Quarantine`: eventos aceptados, duplicados bloqueados, anomalías aisladas por Isolation Forest.
   - `Champion vs Challenger`: tabla de métricas comparadas, ganancias/pérdidas netas, decisión automática (`BLOCK` / `WAIT` / `REJECT` / `PROPOSE PILOT`).
   - `Model Registry`: versiones inmutables (`v1.0`, `v1.1`, ...), hiperparámetros, SHA-256, botón de **Rollback** auditado.
   - `Pipelines`: estado de ejecuciones reales de GitHub Actions (CI, CD, CT, Monitoring) y botón para disparar un lote de prueba controlado.

---

## 5. Gobierno de Datos, Telemetría y Champion–Challenger

Se heredan íntegramente las reglas validadas de `OFFGRID_MVP_v2.md` y se integra Isolation Forest en la capa de validación:

### 5.1 Contrato de datos y privacidad

- **Entidades persistentes:** `Decision` (inmutable al confirmar paquete), `Pack` (archivos, bytes, SHA-256, ediciones manuales), `Event` (`event_id` único idempotente, `decision_id`, `seq`, `type`, `doc_id`, `origin`, `online`, `outcome`, `consent_version`), `Batch` (ventana, aceptados, excluidos por causa, puntaje Isolation Forest, huella), `Release` (versión inmutable de modelo + artefactos + compatibilidad + `previous_release_id`).
- **Anti-sesgo de realimentación:** los enlaces ausentes permanecen visibles en modo offline; un clic voluntario sobre un enlace no descargado se registra como necesidad insatisfecha (si hay consentimiento) para evitar que el modelo solo refuerce lo que ya descargó.
- **Privacidad por diseño:** sin cuentas estudiantiles, sin GPS, sin IP en entrenamiento, sin texto de apuntes ni búsquedas crudas en el servidor. Retención propuesta: 7 días en cola local no enviada y 30 días de eventos crudos en servidor antes de agregación.

### 5.2 Flujo Champion–Challenger y puerta de promoción

```mermaid
flowchart TD
    SYNC["Sincronización al volver Internet\n(cola opt-in idempotente)"] --> RULES["Filtro Determinístico\n(permiso, duplicados, esquema, entorno)"]
    RULES --> ISO["Isolation Forest\n(Puerta de Cuarentena de Sesiones)"]
    ISO -->|Sesiones anómalas / tóxicas| QUAR["Cuarentena + Alerta TI\n(No entra al entrenamiento)"]
    ISO -->|Lote limpio| FS["Feature Store Versionado\n(Parquet + SHA-256)"]
    FS --> CT["Pipeline CT\nReentrenamiento + Tuning"]
    CT --> GATE{"Puerta Champion vs Challenger\n(Integridad + Offline + Métrica >= +1pp\n+ Peor segmento >= -2pp + Bytes <= +1pp)"}
    GATE -->|No cumple / Empeora| KEEP["Conservar Champion Activo\nRegistrar causa de rechazo"]
    GATE -->|Cumple todo| PILOT["Promover a Piloto / Producción\nRegistro Inmutable en Model Registry"]
    PILOT --> MON["Monitoreo + Rollback 1-clic\n(El cliente offline conserva su última copia válida)"]
```

---

## 6. Arquitectura de Software, Stack y Despliegue en Producción

### 6.1 Stack tecnológico (gratuito, desplegable hoy y demostrable por QR)

| Capa | Tecnología | Justificación operativa |
|---|---|---|
| **Frontend + PWA Offline** | **React + Vite + TypeScript + Tailwind CSS + `vite-plugin-pwa`** | Interfaz profesional en inglés, Service Worker automático, instalable por HTTPS, almacenamiento offline real con **IndexedDB (`idb`) + Cache Storage** |
| **Backend API + Motor ML** | **FastAPI (Python 3.11) + Scikit-learn + NumPy + Pandas + PyArrow + `pypdf`** | Mismo lenguaje para API y entrenamiento ML; latencia de empaquetado <2 s; contenedor Docker ligero |
| **Base de Datos y Auditoría** | **Supabase (PostgreSQL)** (con fallback automático a **SQLite** en tests/CI) | Almacena decisiones, eventos con restricción `UNIQUE(event_id)`, lotes, auditoría de releases y logs de rollback |
| **Feature Store** | **Archivos Parquet versionados + manifiesto JSON con SHA-256** (`data/feature_store/`) | Portátil, trazable en Git/Releases, rápido de leer en FastAPI y GitHub Actions sin infraestructura pesada |
| **Model Registry** | **Registro versionado en PostgreSQL + artefactos serializados (`joblib`/JSON) en almacenamiento de releases / MLflow Tracking opcional** | Permite versionamiento inmutable, metadatos de hiperparámetros, comparación Champion–Challenger y rollback determinístico |
| **Despliegue Producción** | **Vercel** (`forless01`, ya autenticado — o Azure SWA) para Frontend PWA HTTPS + **Azure Container Apps (`Azure for Students`, ya autenticado)** para Backend FastAPI Dockerizado (`linux/amd64` vía `ghcr.io`) | Costo **$0** (grant mensual gratuito + `minReplicas=1` durante la exposición = **0 s cold start** y 1–2 GB RAM, superando a Render Free 512 MB / 60 s). Respaldo: Render o Google Cloud Run (`gcloud`) |
| **CI / CD / CT / Monitoring** | **GitHub Actions** + **Pytest** + **Playwright** | Pruebas unitarias, prueba E2E real con `context.setOffline(true)` en Playwright, pipeline de reentrenamiento y monitoreo programado |

### 6.2 Estructura del repositorio (Clean / Modular Architecture)

```text
offgrid/
├── .github/workflows/
│   ├── ci.yml                  # Lint + Pytest (ML, filtros, gate) + Playwright offline E2E
│   ├── cd.yml                  # Deploy automático a Cloudflare Pages y Render tras CI verde
│   ├── ct_retrain.yml          # Reentrenamiento automático (manual / nuevo lote) + Champion-Challenger
│   └── monitoring.yml          # Cron healthcheck de producción + verificación de versión/drift
├── backend/
│   ├── app/
│   │   ├── api/                # Endpoints: /search, /pack, /telemetry, /admin/*, /health
│   │   ├── connectors/         # wikipedia.py, arxiv.py, alicia.py, doaj.py, crossref.py, pdf_ingest.py
│   │   ├── ml/                 # tfidf_svd.py, nmf_topics.py, clustering.py, anomaly_gate.py, q_learning.py, wikispeedia.py
│   │   ├── mlops/              # feature_store.py, registry.py, champion_challenger.py, rollback.py
│   │   └── db/                 # models.py, repository.py (PostgreSQL / SQLite)
│   ├── tests/                  # test_connectors.py, test_ml_pipeline.py, test_telemetry_gate.py, test_champion_challenger.py
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── pages/              # ExplorePage, PlannerPage, LibraryPage, ReaderPage, PendingPage, SettingsPage, AdminPage
│   │   ├── offline/            # idbStore.ts, packVerifier.ts, syncQueue.ts
│   │   ├── components/         # TopicMap2D, SubtopicTree, PackComparisonCard, OfflineBadge
│   │   └── api/                # Typed client
│   ├── e2e/                    # offline.spec.ts (Playwright: descarga -> setOffline(true) -> recarga -> lectura)
│   └── package.json
├── ml_pipelines/
│   ├── build_feature_store.py  # Genera snapshots Parquet versionados + SHA-256
│   ├── train_candidate.py      # Entrena, optimiza hiperparámetros y evalúa Champion vs Challenger
│   └── simulate_batches.py     # Genera lote limpio y lote envenenado para pruebas en vivo
├── data/
│   ├── raw/                    # Wikispeedia + seeds (versionado liviano)
│   └── feature_store/          # Parquet + manifest.json
├── docs/
│   └── IT_OPERATIONS_REPORT.md # Informe técnico para equipo TI (8 puntos de la rúbrica)
└── docker-compose.yml
```

### 6.3 Los 4 pipelines automatizados (exigidos en la rúbrica)

| Pipeline | Archivo | Disparador | Qué verifica y produce |
|---|---|---|---|
| **CI** | `ci.yml` | Push / Pull Request | Ejecuta `pytest` (validación de datos, filtros de telemetría, Isolation Forest, Q-Learning vs Greedy, puerta Champion–Challenger), build de TypeScript y test E2E de **Playwright en modo offline real**. Si falla cualquier test, bloquea el merge. |
| **CD** | `cd.yml` | Merge aprobado en `main` | Construye imagen Docker, despliega Backend en Render y Frontend PWA en Cloudflare Pages, y ejecuta *smoke test* contra `/api/health` verificando versión desplegada. |
| **CT (MLOps)** | `ct_retrain.yml` | `workflow_dispatch` (demo en vivo) o nuevo lote de datos | Ejecuta `build_feature_store.py` → `anomaly_gate` (Isolation Forest) → `train_candidate.py` → `champion_challenger`. Publica reporte de métricas y solo promueve si supera todos los umbrales; de lo contrario conserva el Champion y registra la evidencia. |
| **Monitoring** | `monitoring.yml` | `schedule` (cron) + manual | Consulta latencia, disponibilidad de conectores, versión activa del modelo, tasa de eventos en cuarentena y registra estado en el panel `/admin`. |

---

## 7. Alineación con la Rúbrica (20/20 pts) y Guion de Exposición (22 min)

| Bloque de la rúbrica (`Indicaciones.md`) | Puntos | Cómo lo demostramos en vivo con evidencia |
|---|---:|---|
| **Funcionamiento de la app en inglés** | 3 | La docente escanea el QR en su celular, busca un tema libre (ej. *"Automation models applied in Peru"*), ve el paquete optimizado por Q-Learning, **activa modo avión**, cierra y reabre la PWA, lee artículos/tesis offline y marca un enlace faltante como pendiente. |
| **Dataset, entrenamiento, hiperparámetros y métricas** | 3 | Mostrar fuentes reales (Wikispeedia + Clickstream + ALICIA/arXiv/Wiki/DOAJ), Feature Store Parquet, resultados medidos de PCA/NMF/K-Means/Jerárquico/Isolation Forest/Q-Learning (+31% utilidad vs Greedy) y split temporal de Wikispeedia (`64.30%` → `65.19%`). |
| **Despliegue en producción** | 2 | URL HTTPS real (Cloudflare Pages + Render + Supabase), manifiesto PWA, Service Worker activo y versión visible del cliente y modelo. |
| **Pipelines automatizados de mantenimiento e IC** | 2 | Mostrar los 4 workflows reales en GitHub Actions (`CI`, `CD`, `CT`, `Monitoring`), Feature Store versionado y Model Registry en `/admin`. |
| **Pruebas en vivo de mantenimiento e IC** | 2 | **3 pruebas en vivo:** (1) PR con error bloqueado por CI, (2) corrección desplegada automáticamente, (3) disparo de CT con **lote contaminado/duplicado** bloqueado por Isolation Forest + Champion–Challenger y demostración de **Rollback** a versión estable. |
| **Informe técnico para equipo TI + Video** | 8 | Documento `docs/IT_OPERATIONS_REPORT.md` (herramientas 1, organización del código 1, despliegue inicial 1, flujos MLOps/CI 2) + URL pública del video grabado (3). |

---

## 8. Plan de Ejecución por Fases (Priorizado para Entrega Inminente)

Dado el plazo ajustado (exposición **miércoles 16 de diciembre, Puesto 1**), la construcción debe hacerse en **cortes verticales funcionales**, garantizando primero lo que más puntos vale en la rúbrica:

### Fase 1 — Núcleo ML, Feature Store y Puertas MLOps (Bloque crítico)
- [ ] Inicializar repositorio Git limpio + estructura `backend/`, `frontend/`, `ml_pipelines/`.
- [ ] Implementar conectores verificados (`wikipedia.py`, `arxiv.py`, `alicia.py`, `doaj.py` + carga de PDF) con caché de respaldo local para blindar la demo ante caídas de terceros.
- [ ] Implementar pipeline ML completo (`TF-IDF bilingüe` → `SVD/PCA` → `NMF` → `K-Means` + `Jerárquico` → `Q-Learning` bajo presupuesto MB) + motor histórico Wikispeedia + `Isolation Forest` para cuarentena de telemetría.
- [ ] Implementar `Feature Store` (Parquet + SHA-256), `Model Registry` y puerta `Champion–Challenger` + `Rollback` con suite completa de `pytest`.

### Fase 2 — Backend FastAPI + Persistencia + Contenedor Docker
- [ ] Exponer endpoints `/api/search`, `/api/pack/build`, `/api/ingest/pdf`, `/api/telemetry/sync` (idempotente), `/api/admin/overview`, `/api/admin/train`, `/api/admin/rollback` y `/api/health`.
- [ ] Conectar PostgreSQL (Supabase) con fallback SQLite para CI local.
- [ ] Empaquetar en `Dockerfile` y validar despliegue en Render.

### Fase 3 — Frontend PWA en Inglés + Offline Real (IndexedDB + Service Worker)
- [ ] Construir vistas en inglés: `Explore`, `Pack Planner` (con comparador RL vs Greedy + mapa 2D PCA + árbol de subtemas), `Offline Library`, `Reader` (apuntes + enlaces `Saved`/`Requires Internet`), `Pending`, `Settings` (opt-in telemetría) y `Admin MLOps Console`.
- [ ] Verificar modo avión real en navegador y teléfono físico + escribir test E2E de Playwright offline.
- [ ] Desplegar en Cloudflare Pages (HTTPS) y generar QR de producción.

### Fase 4 — Pipelines CI/CD/CT/Monitoring en GitHub Actions
- [ ] Configurar y ejecutar realmente `ci.yml`, `cd.yml`, `ct_retrain.yml` y `monitoring.yml`.
- [ ] Ejecutar un PR de prueba fallido (capturar evidencia de bloqueo), un PR corregido (evidencia de CD) y una corrida de CT con lote contaminado rechazado + rollback.

### Fase 5 — Informe Técnico TI y Video
- [ ] Completar `docs/IT_OPERATIONS_REPORT.md` con arquitectura, diagramas, instalación desde cero, comandos, evidencias reales de pipelines y URLs de producción.
- [ ] Grabar y subir el video de la exposición (3 puntos) y verificar acceso público de la URL.

---

## 9. Evidencia generada durante esta investigación

Todos los archivos de verificación descargados y ejecutados quedan disponibles en `try/offgrid_research/`:
- `try/offgrid_research/wikispeedia/` (`paths_finished.tsv`, `links.tsv`, `categories.tsv`, `offgrid_v2_test.cjs`)
- `try/offgrid_research/clickstream_es_sample.tsv` (muestra real de Noviembre 2026)
- `try/offgrid_research/sample_alicia_rich.json`, `sample_arxiv.xml`, `sample_doaj.json`, `sample_crossref.json`, `sample_wiki_en_article.json`
- `try/offgrid_research/academic_corpus_sample.json`
- `try/offgrid_research/verify_pipeline.py` y `try/offgrid_research/verify_clean_and_telemetry.py`
