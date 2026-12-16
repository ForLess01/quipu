# Quipu (antes OFFGRID) — Documento Central del Proyecto (Hub de Arquitectura, Datos, ML y MLOps)

> **Identidad oficial del producto:** **`Quipu`** — *Predictive Offline Knowledge Engine*. Inspirado en el sistema andino de nudos que comprimía y transportaba conocimiento portátil sin papel ni conexión.

> **Objetivo.** Quipu prepara paquetes de estudio para leer sin conexión. La búsqueda libre se procesa en el dispositivo. Para ampliar la biblioteca, el estudiante selecciona explícitamente un tema del catálogo: solo su identificador llega al buscador federado. El sistema organiza resultados con aprendizaje no supervisado y selecciona lecturas con Q-Learning bajo un presupuesto de almacenamiento y tiempo.
>
> Este plan describe el producto previsto. Consultar [HANDOFF.md](HANDOFF.md) para saber qué está implementado y probado, y [QUIPU_MASTER_GUIDE.md](QUIPU_MASTER_GUIDE.md) para localizar la especificación vigente. `OFFGRID_MVP_v2.md` conserva el ensayo histórico.

> [!IMPORTANT]
> **Requisito obligatorio de rúbrica (SIS320):** La interfaz de usuario desplegada en producción debe operar **en inglés** (3/20 puntos de la evaluación en `Indicaciones.md`). El motor de búsqueda y el procesamiento de texto soportan consultas y documentos **bilingües (inglés y español)** para integrar investigación peruana (ALICIA–CONCYTEC, incluyendo tesis de la UNA Puno) junto con literatura internacional (arXiv, Wikipedia EN, DOAJ).

---

## Mapa completo de la documentación del proyecto

Referencias de diseño y evidencias por área:

### Documentos troncales de ingeniería y curso
| Documento | Qué resuelve |
|---|---|
| [docs/01_REQUISITOS_Y_RUBRICA.md](docs/01_REQUISITOS_Y_RUBRICA.md) | Mapeo 1-a-1 de `Indicaciones.md` y el sílabo (semanas 10–18), desglose 20/20 pts, checklist previo a la sustentación |
| [docs/02_PERFIL_CRITERIOS_Y_FLUJO_MLOPS.md](docs/02_PERFIL_CRITERIOS_Y_FLUJO_MLOPS.md) | Mentalidad y criterios de un ingeniero ML/MLOps senior (Chip Huyen + Google ML Rules), skills, flujo de 9 etapas y anti-patrones |
| [docs/03_CONSIDERACIONES_RIESGOS_Y_DEFENSA.md](docs/03_CONSIDERACIONES_RIESGOS_Y_DEFENSA.md) | Límites de PWA e infraestructura, matriz de riesgos y defensa |
| [docs/04_BITACORA_INVESTIGACION.md](docs/04_BITACORA_INVESTIGACION.md) | Registro cronológico de investigación y verificaciones |
| [docs/05_SKILLS_Y_ESTANDARES.md](docs/05_SKILLS_Y_ESTANDARES.md) | Inventario de skills y estándares |
| [docs/06_CONTRATOS_API_Y_BASE_DE_DATOS.md](docs/06_CONTRATOS_API_Y_BASE_DE_DATOS.md) | DDL SQL completo (Supabase/PostgreSQL), contratos REST FastAPI, esquema IndexedDB + SHA-256 y especificación de los 4 workflows CI/CD/CT/Monitoring |
| [docs/07_ARQUITECTURA_ML_Y_BENCHMARKS.md](docs/07_ARQUITECTURA_ML_Y_BENCHMARKS.md) | Curvas de tuning de hiperparámetros, **IC 95% bootstrap pareado (2,000 remuestreos)**, benchmark multi-dominio (incluyendo Lago Titicaca / Puno) y compresión arXiv HTML (81.1%) |
| [docs/08_HARDWARE_CLIS_Y_ESTRATEGIA_DEPLOY.md](docs/08_HARDWARE_CLIS_Y_ESTRATEGIA_DEPLOY.md) | Inventario local y estrategia de despliegue y costos |
| [docs/09_DESARROLLO_WEB_MOVIL_RESPONSIVE_Y_GRAFICAS.md](docs/09_DESARROLLO_WEB_MOVIL_RESPONSIVE_Y_GRAFICAS.md) | Guía Mobile-First PWA (`375px`–`1800px`), ergonomía táctil, estados UX completos, micro-interacciones y especificación de las **8 gráficas ML/MLOps** en Recharts/SVG |
| [docs/10_METODOS_CRITERIOS_Y_TEMAS_DEMO.md](docs/10_METODOS_CRITERIOS_Y_TEMAS_DEMO.md) | Fórmulas, complejidad, modos de fallo, **prueba exacta de McNemar** y catálogo pre-verificado de **5 temas de demo** con tesis reales de la **UNA Puno** |
| [docs/11_PRODUCTO_ESPERADO_PRD.md](docs/11_PRODUCTO_ESPERADO_PRD.md) | **PRD profesional de Quipu v1.0:** definición completa de los 5 módulos no-básicos, motor dual, estudio de lectura offline, consola MLOps y criterios de aceptación |
| [docs/12_LIMITACIONES_Y_RESTRICCIONES.md](docs/12_LIMITACIONES_Y_RESTRICCIONES.md) | **Limitaciones y fronteras explícitas:** rate limits verificados, ML/RAM sin PyTorch, PWA iOS/Android, costos Azure/Supabase, privacidad, licencias y exclusiones de v1.0 |
| [docs/13_ARQUITECTURA_UI_UX.md](docs/13_ARQUITECTURA_UI_UX.md) | **Arquitectura de UI/UX:** Sitemap, Design Tokens en 3 capas (alineados a Quipu #10), 4 User Journeys, Wireframes móvil `375px` / escritorio `1280px` y estado React/IndexedDB |
| [docs/14_ARQUITECTURA_SISTEMA_APP.md](docs/14_ARQUITECTURA_SISTEMA_APP.md) | **Arquitectura del Sistema (C4):** Contexto, Contenedores (Vercel + Azure Container Apps + Supabase), Clean Architecture backend/frontend, flujo anti-`429`, máquina offline y seguridad |
| [docs/15_ARQUITECTURA_MODELO_ML_MLOPS.md](docs/15_ARQUITECTURA_MODELO_ML_MLOPS.md) | **Arquitectura del Modelo ML/RL y MLOps:** Pipeline Online (`~240 ms`), Pipeline Offline CT + Isolation Forest + Champion–Challenger, contrato de artefactos y presupuesto RAM (`~170 MB`) |
| [docs/16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md](docs/16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md) | Cuotas, versiones de referencia y métricas ML |
| [docs/17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md](docs/17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md) | Criterios de aceptación, pruebas y orden de decisión de promoción |
| [HANDOFF.md](HANDOFF.md) | **Bitácora Viva Multi-Agente:** estado exacto, checklist vivo, reglas duras y protocolo de relevo cuando se agote el rate limit de un agente |

### Documentos dedicados por dataset y fuente externa
| Documento | Contenido verificado |
|---|---|
| [docs/datasets/01_wikispeedia.md](docs/datasets/01_wikispeedia.md) | Stanford SNAP (`51,318` rutas, `119,882` aristas), perfil estadístico, gotcha de encabezado y benchmark temporal reproducido |
| [docs/datasets/02_wikimedia_clickstream.md](docs/datasets/02_wikimedia_clickstream.md) | Dump real de Noviembre 2026 (`eswiki` 42 MB / `enwiki` 441 MB), filtro `type == "link"` y actualización mensual CT |
| [docs/datasets/03_wikipedia_api.md](docs/datasets/03_wikipedia_api.md) | Wikipedia Action API + REST API (EN & ES), texto plano completo, grafo de enlaces internos y atribución CC BY-SA 4.0 |
| [docs/datasets/04_alicia_concytec_y_la_referencia.md](docs/datasets/04_alicia_concytec_y_la_referencia.md) | ALICIA–CONCYTEC Perú (2,487 tesis + 32 tesis UNA Puno) y LA Referencia LatAm; taxonomía OCDE, duplicados y bloqueo anti-bot en Handles |
| [docs/datasets/05_arxiv_doaj_y_crossref.md](docs/datasets/05_arxiv_doaj_y_crossref.md) | arXiv (Atom + **HTML full-text 0.28 s** + PDF), DOAJ Open Access (EN/ES), CrossRef y carga de PDFs propios |
| [docs/datasets/06_fuentes_bloqueadas_y_alternativas.md](docs/datasets/06_fuentes_bloqueadas_y_alternativas.md) | Constancia honesta de OpenAlex (`429`), SciELO (`403`), Semantic Scholar (`429`), CORE (`429`), Europe PMC (timeout) y contingencias |
| [docs/datasets/07_auditoria_calidad_y_beir_scifact.md](docs/datasets/07_auditoria_calidad_y_beir_scifact.md) | Experimentos de recuperación sobre SciFact, NanoSCIDOCS y MESSIRVE/pe, calidad de Wikibooks y descartes |

---

## 1. Diferenciación frente a Google, Moodle, TikTok y Kiwix

Cuando el jurado pregunte *"¿Por qué no usar Google, Moodle o descargar PDFs manualmente?"*, la respuesta técnica se resume en cinco capacidades estructurales que esas herramientas no cubren juntas:

| Capacidad | Google Search | Moodle App | TikTok Offline | Kiwix (Wikipedia offline) | **Quipu (objetivo)** |
|---|---|---|---|---|---|
| Búsqueda libre en lenguaje natural | Sí (solo online) | No (solo cursos asignados) | No (feed de video) | Parcial (títulos locales) | Local; ampliación en línea por tema seleccionado |
| Funciona al 100% sin Internet (modo avión) | **No** (falla al abrir enlaces) | Sí (descarga manual) | Parcial (lotes fijos de video) | Sí | **Sí (PWA + IndexedDB + Cache Storage)** |
| Empaquetado predictivo bajo presupuesto (MB / tiempo) | **No** (lista plana de enlaces) | **No** (descarga curso entero) | **No** (secuencial) | **No** (descarga dumps de GB) | **Sí (Q-Learning maximiza relevancia + subtemas + fuentes dentro del tope en MB)** |
| Organización temática automática (cold-start) | **No** (ranking lineal) | Manual por docente | **No** | **No** | **Sí (TF-IDF + NMF + K-Means + Jerárquico)** |
| Captura de consultas fallidas sin red + mejora controlada | **No** | **No** | Opaco / propietario | **No** | **Sí (cola offline opt-in + Isolation Forest + Champion–Challenger + rollback)** |

**Ejemplo:** antes de viajar entre Puno e Ilave, el estudiante descarga un paquete de estudio con contenido, enlaces y hashes SHA-256. Sin red puede leer lo guardado, tomar notas y dejar en `Pending` las lecturas que faltan. Una actualización del modelo no invalida paquetes existentes.

---

## 2. Inventario Verificado de Datasets y Fuentes Externas

Las mediciones HTTP son históricas (15 de diciembre de 2026). Para disponibilidad, cuotas, tiempo de espera y respaldo prevalece `docs/12_*`. Una respuesta anterior no garantiza disponibilidad actual.

### 2.1 Datasets offline para entrenamiento, Feature Store y evaluación

| Dataset | Estado verificado | Tamaño | Contenido y esquema | Rol en Quipu |
|---|---|---|---|---|
| **Wikispeedia (Stanford SNAP)** | `data/raw/wikispeedia/` | 8.98 MB total | `51,318` rutas humanas, `119,882` aristas dirigidas, `5,204` asignaciones en 15 áreas | Validación temporal (`35,406` / `7,535` / `7,549`) y simulación de lotes duplicados |
| **Wikimedia Clickstream (Nov 2026)** | Verificado en vivo (`dumps.wikimedia.org/other/clickstream/2026-11/`, publicado 03-Dic-2026) | `eswiki`: **42.0 MB** (`tsv.gz`); `enwiki`: 440.9 MB | Columnas `prev`, `curr`, `type` (`link`/`external`/`other`), `n` (conteo real de clics mensuales) | Transiciones reales actuales entre artículos de Wikipedia para enriquecer el predictor de enlaces sin depender solo de 2009–2013 |
| **Corpus académico multifuente** | `data/feature_store/academic_seed_corpus.parquet` | 155,967 bytes | 130 documentos EN/ES en cinco temas | Respaldo de consultas curadas |
| **Catálogo Perú** | `data/feature_store/peru_guided_catalog.json` | 76,653 bytes | 15 artículos enlazados | Lectura y rutas guiadas |

### 2.2 Conectores de fuentes académicas en vivo (verificados por HTTP)

| Fuente | Endpoint probado | Estado HTTP y latencia | Auth / API Key | Campos verificados | Uso en Quipu |
|---|---|---|---|---|---|
| **ALICIA – CONCYTEC (Perú)** | `https://alicia.concytec.gob.pe/vufind/api/v1/search?lookfor=...&field[]=summary&field[]=subjects&field[]=urls&field[]=institutions` | **`200 OK` (0.34–0.37 s)** — 2,487 tesis (*automatizacion peru*) + **32 tesis UNA Puno** | **Ninguna** | `id`, `title`, `authors`, `subjects` (OCDE), `summary` (~1,400 chars), `institutions`, `urls` (nota: Handles DSpace pueden tener reto anti-bot; ver `04_alicia...md`) | **Conector estrella local:** tesis peruanas y de UNA Puno reales |
| **LA Referencia (LatAm)** | `https://www.lareferencia.info/vufind/api/v1/search?lookfor=...` | **`200 OK` (1.08 s)** — 48 registros LatAm | **Ninguna** | Metadatos VuFind de repositorios abiertos latinoamericanos | Cobertura académica regional complementaria |
| **Wikipedia Action & REST API (EN & ES)** | `https://{en,es}.wikipedia.org/w/api.php?action=query&prop=extracts\|links\|categories` | **`200 OK` (0.42–0.72 s)** | **Ninguna** | Texto plano completo, resúmenes REST, hipervínculos internos (grafo real), categorías, bytes exactos | Base conceptual + grafo navegable de artículos enciclopédicos |
| **arXiv API + HTML Full-Text** | `https://export.arxiv.org/api/query?search_query=all:...` y `https://arxiv.org/html/{id}` | **`200 OK` (0.28–0.69 s)** | **Ninguna** | Abstracts, categorías, **texto completo HTML ligero (~153 KB)** y PDF directo (~195 KB) | Artículos científicos en CS, IA, ingeniería y automatización |
| **DOAJ API** | `https://doaj.org/api/search/articles/{query}?pageSize=10` | **`200 OK` (0.79 s)** | **Ninguna** | `title`, `abstract`, `year`, `journal.language` (EN/ES), `link` open-access | Revistas científicas open-access revisadas por pares (incluye LatAm) |
| **CrossRef API** | `https://api.crossref.org/works?query=...&filter=has-abstract:true&mailto=...` | `200 OK` | Polite pool | DOI, título, resumen | Respaldo bibliográfico |
| **Wikibooks** | `https://{en,es}.wikibooks.org/w/api.php` | `200 OK` | Ninguna | Extractos EN/ES | Auxiliar: excluir índices sin texto útil |
| **OpenAlex API** | `https://api.openalex.org/works?search=...` | **`429 Too Many Requests`** sin API key (cuota compartida por IP agotada) | **Requiere API key gratuita** (`?api_key=...`) | Metadatos CC0, abstracts invertidos, filtro `country_code:PE`, estado Open Access | **Conector opcional:** se activa automáticamente si existe `OPENALEX_API_KEY` en entorno |
| **SciELO** | `search.scielo.org` (`403 Forbidden`) / `articlemeta.scielo.org` (`200 OK`, 0.81 s) | Web bloqueada por anti-bot; ArticleMeta activo | Ninguna | Identificadores de revistas y metadatos por colección (`collection=per`) | Cubierto indirectamente vía DOAJ/CrossRef y opcionalmente ArticleMeta (evitar scraping frágil) |
| **PDFs propios** | Carga explícita a `/api/ingest/pdf` | Flujo separado | N/A | Texto extraído y tamaño en bytes | Incorporar material de curso de hasta 10 MB; no adjuntar notas locales |

### 2.3 Hallazgos empíricos críticos detectados al probar los datos

1. **Contaminación por idioma en TF-IDF/NMF:** Al mezclar fuentes en inglés (arXiv, Wikipedia EN) y español (ALICIA–CONCYTEC), TF-IDF sin lista de *stopwords* bilingüe generó tópicos dominados por conectores (`and/the/of` vs `de/el/la`). **Solución verificada:** lista combinada `ENGLISH_STOP_WORDS | SPANISH_STOP_WORDS` + normalización ligera, logrando tópicos temáticos limpios (`machine learning`, `automatización de procesos`, `industrial automation`).
2. **Duplicados reales en ALICIA–CONCYTEC:** Una misma consulta devolvió tesis repetidas con distinto identificador interno pero título idéntico. **Solución verificada:** deduplicación determinística por hash de título normalizado + DOI/URL antes de vectorizar (`39 → 37` documentos únicos en la prueba).
3. **Documentos nuevos:** la falta de coocurrencias en textos recién recuperados motiva agruparlos por contenido. Evaluar cobertura temática y utilidad frente a Greedy por separado del acierto de navegación en Wikispeedia.

---

## 3. Arquitectura de Machine Learning (Unidad 2 — Cada Algoritmo Justificado)

Ningún algoritmo está incluido solo para "cumplir el sílabo". Cada técnica resuelve un cuello de botella medible dentro de dos flujos claros: **Flujo de Descubrimiento y Empaquetado** (tiempo de consulta) y **Flujo de Gobierno y Aprendizaje Continuo** (MLOps).

```mermaid
flowchart LR
    Q["Tema seleccionado (topic_id)"] --> HARV["7 conectores + respaldo"]
    LOCAL["Texto libre (solo dispositivo)"] --> LIB["Búsqueda en biblioteca local"]
    HARV --> DEDUP["Limpieza + Deduplicación\n+ Stopwords EN/ES"]
    DEDUP --> TFIDF["TF-IDF Bilingüe\n(Feature Store)"]
    TFIDF --> SVD["TruncatedSVD\nEspacio semántico + Mapa 2D"]
    TFIDF --> NMF["NMF\nTemas latentes interpretables"]
    SVD --> KM["K-Means + Clustering Jerárquico\nSubtemas y árbol conceptual"]
    KM --> RL["Q-Learning (RL)\nSelección bajo presupuesto MB"]
    WIKI["Grafo Wikispeedia / Clickstream"] --> ROUTE["Sugerencias de ruta guiada"]
    ROUTE --> PACK
    RL --> PACK["Paquete Offline Verificado\n(IndexedDB + SHA-256)"]
```

### 3.1 Mapa técnico de los modelos y evidencia experimental

| Técnica (Unidad 2) | Problema concreto | Configuración de referencia | Métrica | Evidencia experimental (no producción) |
|---|---|---|---|---|
| **Ranking híbrido** | Ordenar documentos nuevos por afinidad con el tema | BM25 / TF-IDF / TruncatedSVD: `0.80/0.15/0.05` | NDCG@5, MRR@5, Recall@10 | Ver `docs/datasets/07_*` por dominio y protocolo |
| **NMF** | Explicar subtemas con términos legibles | `K=3..5`, `init="nndsvda"` | Error de reconstrucción y top-4 sin palabras vacías | Ejemplos bilingües en `docs/10_*` |
| **K-Means** | Particionar textos proyectados mediante SVD sin centrar | `K=3..5` en línea; `k=20` en Wikispeedia | Silhouette, Davies-Bouldin | No comparar directamente el catálogo categorizado con resultados de búsqueda |
| **Clustering Jerárquico (Ward)** | Construir la jerarquía tema → subtema visible en la interfaz de estudio | `linkage` (`ward`/`average`), umbral de distancia | Silhouette Score, correlación cofenética | `Silhouette = 0.204–0.415` (supera a K-Means en estructura jerárquica de subtemas) |
| **Isolation Forest** | Detectar anomalías antes de reentrenar | 200 árboles, `contamination=0.01`, duración con `log1p` | ROC-AUC, recall y falsos positivos | Wikispeedia: AUC `0.9984`, 40/40 ataques simulados, 4/200 falsos positivos. No mide sesiones reales de Quipu |
| **Q-Learning** | Seleccionar lecturas bajo presupuesto | `docs/15_*` | Utilidad, cobertura, fuentes y bytes frente a Greedy | Resultados por tema en `docs/10_*`, incluidos empates y regresiones |
| **Predictor de Transiciones (Wikispeedia / Clickstream)** | Predecir el próximo enlace dentro de grafos navegables conocidos (modo ruta A → B) | Pesos de transición local (`0`, `0.10`, `0.25`) en validación temporal | Top-5 Hit Rate, Ganancias/Pérdidas netas, IC 95% bootstrap | Reproducido exacto: `64.30%` base → `65.19%` (+7,535 rutas limpias) vs **`63.78%`** (lote duplicado 20×) |

### 3.2 Formulación exacta del entorno Q-Learning (MDP)

Para que sea defendible ante preguntas de la Semana 14–16 (MDP y recompensas):
- **Estado aproximado:** máscara de subtemas cubiertos y tramo de presupuesto restante (cuatro niveles). Con `K=4` hay 64 combinaciones. El entorno mantiene además el saldo exacto, las fuentes y los documentos elegidos. Distintos paquetes pueden compartir estado; no se garantiza un óptimo global.
- **Acción:** elegir un grupo y tomar el documento aún no seleccionado de mayor relevancia que quepa en el saldo disponible. El costo se pondera en la recompensa, no dos veces en la cola.
- **Recompensa $r_t$:**
  $$r_t = w_{\text{rel}} \cdot \text{rel}(d) + w_{\text{topic}} \cdot \mathbb{I}[\text{cluster}(d) \notin \mathcal{C}_t] + w_{\text{src}} \cdot \mathbb{I}[\text{source}(d) \notin \mathcal{S}_t] - w_{\text{waste}} \cdot \frac{\text{bytes}(d)}{B_{\max}}$$
- **Retroalimentación offline real:** cuando el estudiante retorna con conexión (si dio consentimiento), abrir un documento descargado suma recompensa positiva; solicitar un documento ausente genera señal de oportunidad perdida; los pesos de recompensa se recalibran en el ciclo CT.

---

## 4. Diseño del Producto, Usuarios y Pantallas (UI en Inglés)

`AI Inspector` permite inspeccionar la recomendación sin obtener privilegios administrativos.

### 4.1 Perfiles de usuario

| Perfil | Responsabilidades en la app | Restricciones |
|---|---|---|
| **Student** (sin cuenta obligatoria) | Buscar en lenguaje natural, definir presupuesto (MB / tiempo / idioma / fuentes), explorar mapa de subtemas, descargar paquete offline, leer sin Internet, tomar apuntes locales, encolar lecturas faltantes, activar/revocar telemetría | Sin acceso al panel MLOps ni a datos de terceros |
| **Academic Editor** (vía repositorio + carga PDF) | Mantener la colección curada offline de respaldo y subir separatas/PDFs versionados | Cambios auditados vía Pull Request (pasan CI) |
| **IT / MLOps Administrator** (acceso protegido) | Auditar lotes de telemetría, revisar cuarentena de Isolation Forest, comparar Champion vs Challenger, aprobar piloto o ejecutar rollback con motivo registrado | No ve apuntes ni texto libre de búsquedas; no puede saltarse las pruebas automáticas de CI |

### 4.2 Pantallas del MVP (interfaz 100% en inglés)

1. **`Explore`:** búsqueda libre local, selección explícita de tema federado (`topic_id`), presupuesto, carga separada de PDF y ruta guiada entre artículos.
2. **`Pack Planner`:** lecturas, fuentes, subtemas, minutos y tamaño; permite fijar o retirar documentos y elegir `Download Offline Pack`. Comparador con Greedy, mapa 2D y análisis de tópicos solo con `AI Inspector` activado.
3. **`Offline Library` & `Reader`:** lista de paquetes con barra de progreso real, hash SHA-256 verificado, estado `Ready Offline`, lector limpio de artículos/abstracts/PDFs con apuntes locales en IndexedDB y enlaces rotulados `Saved` vs `Requires Internet` (que permiten guardar en `Pending Queue`).
4. **`Pending` & `Settings`:** cola de lecturas solicitadas sin red (`Download Now` al recuperar señal), uso real de almacenamiento, interruptor opt-in **desactivado por defecto** (*"Share anonymized usage signals"*), botón para purgar datos locales y versión activa del modelo/catálogo.
5. **`Admin MLOps Console` (ruta `/admin`):** cuatro pestañas con datos reales del backend:
   - `Telemetry & Quarantine`: eventos aceptados, duplicados bloqueados, anomalías aisladas por Isolation Forest.
   - `Champion vs Challenger`: tabla de métricas comparadas, ganancias/pérdidas netas, decisión automática (`BLOCK` / `WAIT` / `REJECT` / `PROPOSE PILOT`).
   - `Model Registry`: versiones inmutables (`v1.0`, `v1.1`, ...), hiperparámetros, SHA-256, botón de **Rollback** auditado.
   - `Pipelines`: estado de ejecuciones reales de GitHub Actions (CI, CD, CT, Monitoring) y botón para disparar un lote de prueba controlado.

---

## 5. Gobierno de Datos, Telemetría y Champion–Challenger

Los contratos vigentes están en `docs/06_*` y el orden de decisión en `docs/17_*`. El anexo v2 es un antecedente experimental.

### 5.1 Contrato de datos y privacidad

- **Telemetría:** separar recomendación original y paquete final. Deduplicar por `event_id`; conservar el orden con `local_seq` y medir intervalos con `elapsed_ms` relativo a la sesión efímera. `received_at` indica recepción, no lectura.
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
    GATE -->|Cumple todo| PILOT["PROPOSE_PILOT"]
    PILOT -->|Piloto sano y autorización auditada| PROD["PROMOTE"]
    PROD --> MON["Monitoreo + Rollback\n(El cliente offline conserva su última copia válida)"]
```

---

## 6. Arquitectura de Software, Stack y Despliegue en Producción

### 6.1 Stack tecnológico previsto

| Capa | Tecnología | Justificación operativa |
|---|---|---|
| **Frontend + PWA Offline** | **React + Vite + TypeScript + Tailwind CSS + `vite-plugin-pwa`** | Interfaz profesional en inglés, Service Worker automático, instalable por HTTPS, almacenamiento offline real con **IndexedDB (`idb`) + Cache Storage** |
| **Backend API + Motor ML** | **FastAPI (Python 3.11) + Scikit-learn + NumPy + Pandas + PyArrow + `pypdf`** | Mismo lenguaje para API y entrenamiento ML; latencia de empaquetado <2 s; contenedor Docker ligero |
| **Base de Datos y Auditoría** | **Supabase (PostgreSQL)** (con fallback automático a **SQLite** en tests/CI) | Almacena decisiones, eventos con restricción `UNIQUE(event_id)`, lotes, auditoría de releases y logs de rollback |
| **Feature Store** | **Archivos Parquet versionados + manifiesto JSON con SHA-256** (`data/feature_store/`) | Portátil, trazable en Git/Releases, rápido de leer en FastAPI y GitHub Actions sin infraestructura pesada |
| **Model Registry** | **Registro versionado en PostgreSQL + artefactos serializados (`joblib`/JSON) en almacenamiento de releases / MLflow Tracking opcional** | Permite versionamiento inmutable, metadatos de hiperparámetros, comparación Champion–Challenger y rollback determinístico |
| **Producción** | **Vercel** para la PWA y **Azure Container Apps** para el backend (`linux/amd64` vía GHCR) | Verificar latencia y consumo real contra las cuotas de `docs/16_*` |
| **CI / CD / CT / Monitoring** | **GitHub Actions** + **Pytest** + **Playwright** | Pruebas unitarias, prueba E2E real con `context.setOffline(true)` en Playwright, pipeline de reentrenamiento y monitoreo programado |

### 6.2 Estructura del repositorio (Clean / Modular Architecture)

```text
quipu/
├── .github/workflows/
│   ├── ci.yml                  # Lint + Pytest (ML, filtros, gate) + Playwright offline E2E
│   ├── cd.yml                  # Vercel y Azure Container Apps tras CI verde
│   ├── ct_retrain.yml          # Reentrenamiento automático (manual / nuevo lote) + Champion-Challenger
│   └── monitoring.yml          # Cron healthcheck de producción + verificación de versión/drift
├── backend/
│   ├── app/
│   │   ├── api/                # Endpoints: /search, /pack, /telemetry, /admin/*, /health
│   │   ├── services/           # Casos de uso y coordinación
│   │   ├── connectors/         # Siete fuentes, caché, límites y respaldo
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

### 6.3 Los cuatro pipelines propuestos para cubrir la rúbrica

| Pipeline | Archivo | Disparador | Qué verifica y produce |
|---|---|---|---|
| **CI** | `ci.yml` | Push / Pull Request | Ejecuta `pytest` (validación de datos, filtros de telemetría, Isolation Forest, Q-Learning vs Greedy, puerta Champion–Challenger), build de TypeScript y test E2E de **Playwright en modo offline real**. Si falla cualquier test, bloquea el merge. |
| **CD** | `cd.yml` | `main` con CI aprobada | Publica la imagen en GHCR, despliega en Azure Container Apps y Vercel, comprueba versión y salud. |
| **CT (MLOps)** | `ct_retrain.yml` | Manual o semanal | Filtra y valida el lote antes de entrenar. Registra evidencia y como máximo propone piloto; promover requiere una decisión posterior. |
| **Monitoring** | `monitoring.yml` | `schedule` (cron) + manual | Consulta latencia, disponibilidad de conectores, versión activa del modelo, tasa de eventos en cuarentena y registra estado en el panel `/admin`. |

---

## 7. Alineación con la Rúbrica (20/20 pts) y Guion de Exposición (22 min)

| Bloque de la rúbrica (`Indicaciones.md`) | Puntos | Cómo lo demostramos en vivo con evidencia |
|---|---:|---|
| **Funcionamiento de la app en inglés** | 3 | Escanear QR, seleccionar un tema, descargar, cerrar, reabrir en modo avión, buscar localmente, leer y guardar un enlace faltante en `Pending`. |
| **Dataset, entrenamiento, hiperparámetros y métricas** | 3 | Mostrar los datos, el experimento versionado, sus baselines y la decisión de promoción con sus límites. |
| **Despliegue en producción** | 2 | URL HTTPS real (Vercel + Azure Container Apps + Supabase), manifiesto PWA, Service Worker activo y versión visible del cliente y modelo. |
| **Pipelines automatizados de mantenimiento e IC** | 2 | Mostrar los 4 workflows reales en GitHub Actions (`CI`, `CD`, `CT`, `Monitoring`), Feature Store versionado y Model Registry en `/admin`. |
| **Pruebas en vivo de mantenimiento e IC** | 2 | **3 pruebas en vivo:** (1) PR con error bloqueado por CI, (2) corrección desplegada automáticamente, (3) disparo de CT con **lote contaminado/duplicado** bloqueado por Isolation Forest + Champion–Challenger y demostración de **Rollback** a versión estable. |
| **Informe técnico para equipo TI + Video** | 8 | Documento `docs/IT_OPERATIONS_REPORT.md` (herramientas 1, organización del código 1, despliegue inicial 1, flujos MLOps/CI 2) + URL pública del video grabado (3). |

---

## 8. Plan de ejecución por fases

Cada fase exige evidencias reproducibles y pruebas de regresión. El seguimiento operativo está en `HANDOFF.md`.

### Fase 1 — Núcleo ML, Feature Store y Puertas MLOps (Bloque crítico)
- [x] Inicializar el repositorio Git.
- [ ] Implementar los siete conectores con caché, límites y respaldo; separar la carga de PDF.
- [ ] Implementar ranking híbrido, reducción por SVD, NMF, agrupamiento, Q-Learning bajo presupuesto, navegación guiada y cuarentena.
- [ ] Implementar `Feature Store` (Parquet + SHA-256), `Model Registry` y puerta `Champion–Challenger` + `Rollback` con suite completa de `pytest`.

### Fase 2 — Backend FastAPI + Persistencia + Contenedor Docker
- [ ] Exponer los contratos de `docs/06_*`, incluidos `/api/search`, `/api/pack/plan`, `/api/pack/download` y `/api/admin/ct/run`.
- [ ] Conectar PostgreSQL (Supabase) con fallback SQLite para CI local.
- [ ] Empaquetar en `Dockerfile` y validar despliegue en Azure Container Apps.

### Fase 3 — Frontend PWA en Inglés + Offline Real (IndexedDB + Service Worker)
- [ ] Construir las vistas en inglés de `docs/13_*` con `AI Inspector` apagado por defecto y consola administrativa aislada.
- [ ] Verificar modo avión real en navegador y teléfono físico + escribir test E2E de Playwright offline.
- [ ] Desplegar en Vercel (HTTPS) y generar QR de producción.

### Fase 4 — Pipelines CI/CD/CT/Monitoring en GitHub Actions
- [ ] Configurar y ejecutar realmente `ci.yml`, `cd.yml`, `ct_retrain.yml` y `monitoring.yml`.
- [ ] Ejecutar un PR de prueba fallido (capturar evidencia de bloqueo), un PR corregido (evidencia de CD) y una corrida de CT con lote contaminado rechazado + rollback.

### Fase 5 — Informe Técnico TI y Video
- [ ] Completar `docs/IT_OPERATIONS_REPORT.md` con arquitectura, diagramas, instalación desde cero, comandos, evidencias reales de pipelines y URLs de producción.
- [ ] Grabar y subir el video de la exposición (3 puntos) y verificar acceso público de la URL.

---

## 9. Evidencia generada durante esta investigación

Los insumos locales están en `data/raw/` y `data/feature_store/`. El manifiesto de la semilla y `PROMOTED_HF_QUALITY_AUDIT.json` cubren archivos distintos. El anexo de `OFFGRID_MVP_v2.md` permite repetir el ensayo histórico de rutas. La carpeta experimental `try/` se retiró; sus referencias en la bitácora son de procedencia, no instrucciones de ejecución. No depender de `data/cache/` para repetir pruebas en un clon limpio.
