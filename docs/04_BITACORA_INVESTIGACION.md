# 04 — Bitácora Cronológica de Investigación y Verificación

> **Propósito:** Registro auditable y honesto de cada bucle de investigación ejecutado el **15 de diciembre de 2026**, incluyendo pruebas exitosas, errores, bloqueos HTTP, gotchas de parseo y decisiones de arquitectura derivadas.

---

## Bucle 0 — Contexto del curso y evaluación inicial (13:45–15:35)

- **Acción:** Lectura íntegra de `Indicaciones y Contenido del Curso/Indicaciones.md` y `Silabo_SIS320_y_Contenido_Unidad_2.md`.
- **Confirmación crítica:** Equipo **Grupo 5**, exposición **Puesto 1 el miércoles 16 de diciembre de 2026**; app obligatoriamente **en inglés** (3 pts); 50% de la nota ligada a despliegue + MLOps + pruebas + informe TI.
- **Exploración paralela descartada:** Se evaluó inicialmente la propuesta COSMOS (Galaxy Zoo 2 / DECaLS) en `try/` antes de que el equipo consolidara el enfoque sobre **OFFGRID**.

---

## Bucle 1 — Revisión de `OFFGRID_MVP_v2.md` y descarga/reproducción de Wikispeedia (16:15–16:22)

- **Acción:** Lectura completa de `OFFGRID_MVP_v2.md` (387 líneas) y descarga del dataset Wikispeedia en `try/offgrid_research/wikispeedia/`.
- **Resultados HTTP:**
  - `paths_finished.tsv`: `200 OK` (`5,595,187 B`, `51,318` rutas).
  - `links.tsv`: `200 OK` (`3,106,529 B`, `119,882` aristas).
  - `categories.tsv`: `200 OK` (`283,754 B`, `5,204` asignaciones).
  - `paths_unfinished.tsv` y `articles.tsv`: **`404 Not Found`** en el mirror de GitHub (constancia registrada; no bloquea).
- **Reproducción exacta del anexo JS (`node offgrid_v2_test.cjs --historico`, Node v24.14.1):**
  - 15/15 comprobaciones de reglas de filtrado, puerta Champion–Challenger y rollback: **OK**.
  - Histórico: Base `4,854/7,549` (`64.30%`), +7,535 limpio `4,921/7,549` (`65.19%`, +166 ganancias / -99 pérdidas), lote duplicado 20× `4,815/7,549` (`63.78%`, +278 / -317).
- **Gotcha descubierto al perfilar con Pandas:** La línea 1 de `paths_finished.tsv` usa espacios como delimitadores mientras que las filas usan `\t`. Falla `pd.read_csv(..., sep="\t")` si no se usa `skiprows=1` con `names=[...]`.

---

## Bucle 2 — Pruebas en vivo de APIs académicas y Wikimedia Clickstream (16:17–16:26)

Se ejecutaron dos rondas de pruebas directas (`try/offgrid_research/api_probes_loop2.json` y muestras JSON/XML guardadas en disco):

| Fuente / Endpoint | HTTP / Estado | Latencia | Hallazgo concreto |
|---|---|---:|---|
| **Wikipedia Action API (EN & ES)** | `200 OK` | 0.60–0.72 s | Búsqueda + extracto limpio + enlaces internos + categorías sin key |
| **Wikipedia REST Summary (EN & ES)** | `200 OK` | 0.42–0.59 s | Resúmenes ligeros (1.7–2.4 KB) ideales para tarjetas rápidas |
| **ALICIA–CONCYTEC VuFind API** | `200 OK` | 0.34–0.37 s | **2,487** tesis para `automatizacion peru`; **32** tesis de **UNA Puno** (`RNAP_...`); abstracts de ~1,404 chars + taxonomía OCDE |
| **ALICIA Handle Redirect (PUCP DSpace)** | `200 OK` (bloqueo JS) | 1.66 s | Devuelve desafío anti-bot Anubis (`Making sure you're not a bot!`). **Decisión:** no hacer scraping de PDFs protegidos; usar metadatos + abstract de la API oficial y enlace externo |
| **LA Referencia VuFind API** | `200 OK` | 1.08 s | **48** registros regionales LatAm sin API key |
| **arXiv Atom API** | `200 OK` | 0.69 s | Abstracts, autores, categorías, links PDF sin API key |
| **arXiv HTML Full-Text** | `200 OK` | 0.28 s | Texto completo en HTML limpio (`153 KB`) — permite lectura completa offline sin parseo pesado de PDF |
| **arXiv PDF Directo** | `200 OK` | 0.72 s | Binario `%PDF-1.4` (`195 KB`) accesible directamente |
| **DOAJ API** | `200 OK` | 0.79 s | Revistas open-access revisadas por pares (EN y ES) con abstracts completos |
| **CrossRef REST API** | `200 OK` | 0.72 s | 1.8M+ DOIs; advertencia: muchos registros no incluyen `abstract` |
| **Wikimedia Clickstream 2026-11** | `200 OK` | 0.46 s | Publicado `03-Dec-2026`; `eswiki` = 42.0 MB, `enwiki` = 440.9 MB. En muestra de 50k filas `eswiki`: `42,847` `external`, `7,104` `link`, `49` `other` (filtrar `type == "link"`) |
| **OpenAlex API** (con y sin `mailto`) | **`429`** | 0.58–0.72 s | Cuota diaria anónima por IP agotada (`$0 remaining`). **Decisión:** conector opcional si se configura `OPENALEX_API_KEY` |
| **SciELO Search Web** | **`403`** | 0.44 s | Bloqueo WAF/anti-bot. `articlemeta.scielo.org` sí dio `200 OK` (solo IDs de revistas) |
| **Semantic Scholar API** | **`429`** | 0.63 s | Exige API key; descartado del camino crítico |
| **CORE API v3** | **`429`** | 10.52 s | Exige API key; descartado |
| **Europe PMC API** | **Timeout** | >15.75 s | Excedió timeout síncrono; descartado |

---

## Bucle 3 — Verificación experimental del pipeline ML/RL y límites de plataforma (16:20–16:27)

- **Experimento 1 (`try/offgrid_research/verify_pipeline.py`):**
  - Cosecha en vivo de 39 documentos (10 arXiv, 10 ALICIA, 8 Wikipedia, 8 DOAJ + 3 ruido inyectado) en **4.07 s**.
  - **Bug detectado:** sin *stopwords* bilingües, NMF separó por palabras funcionales (`and/the` vs `de/el/la`); además ALICIA devolvió 2 títulos duplicados.
  - **Resultado RL bajo presupuesto 60 KB:** Q-Learning obtuvo utilidad **`12.20`** (`10` docs, **`4/4` fuentes**, `52.8 KB`) frente a Greedy Relevance tipo Google **`9.32`** (`7` docs, `2/4` tópicos, `3/4` fuentes, `59.5 KB`) → **+31% utilidad usando 11% menos espacio**.
- **Experimento 2 (`try/offgrid_research/verify_clean_and_telemetry.py`):**
  - Deduplicación (`39 → 37` docs únicos) + *stopwords* combinados EN+ES → NMF generó tópicos temáticos coherentes (ML, automatización laboral en Perú, automatización industrial, outliers).
  - **Isolation Forest como Puerta de Cuarentena MLOps** (400 sesiones limpias vs 30 sesiones tóxicas/duplicadas/bot): **`ROC-AUC = 1.0000`**, capturó **30/30** sesiones tóxicas con solo **1/400** falsos positivos.
- **Verificación de límites de plataforma (búsqueda web 2025–2026):**
  - Documentados límites reales de PWA Chrome/Safari (regla de 7 días de WebKit en sitios no instalados), Render Free Tier (512 MB RAM, 15 min spin-down, 30–60 s cold start, DB expira en 30 días), Supabase (500 MB DB, pausa tras 7 días) y Cloudflare Pages (100k req/día, 0 cold start estático).

---

## Bucle 4 — Búsqueda y auditoría de Skills del ecosistema (`skills.sh`) (16:31–16:33)

- **Acción:** Lectura de `find-skills/SKILL.md` y ejecución de `npx skills find` para 8 dominios (`mlops`, `fastapi`, `pwa`, `playwright`, `scikit-learn`, `supabase`, `github actions`, `docker`).
- **Resultados verificados:** Identificadas 11 skills de alta confianza (`2.4K` a `521.4K` instalaciones, incluyendo oficiales de Supabase, Microsoft Playwright, Anthropic, FastAPI y GitHub), documentadas en `docs/05_SKILLS_Y_ESTANDARES.md`.
- **Filtro de calidad:** Las skills bajo la búsqueda `mlops` presentaron `<500` instalaciones, por lo que quedaron marcadas con cautela y sustituidas por referencias autoritativas (Chip Huyen, Google ML Rules y skills locales).

---

## Bucle 5 — Cierre estadístico (Bootstrap 95%), Tuning y Benchmark Multi-Dominio (16:31–16:35)

- **Bootstrap pareado de 2,000 remuestreos (`try/offgrid_research/run_bootstrap_and_tuning.py`, 4.97 s):**
  - Cerrada la brecha de `OFFGRID_MVP_v2.md`: `+1,000` rutas cruza cero (`[-0.013, +0.332] pp`), `+5,000` (`[+0.132, +0.848] pp`) y `+7,535` (`[+0.437, +1.258] pp`) son estadísticamente positivas en los 4 cuartiles, y el lote 20× duplicado (`[-1.166, +0.106] pp`, `-0.517 pp`) es rechazado automáticamente.
  - Tuning de K-Means (`k=5..25`): codo confirmado en **`k=20`** (`Silhouette = 0.9573`, `Davies-Bouldin = 0.1670`).
- **Benchmark multi-dominio en vivo (`try/offgrid_research/run_multi_domain_benchmark.py`, 12 s):**
  - Probados 3 dominios reales: *Automation Peru* (Q-Learning **`+8.3%`**, `5/5` temas, `4/4` fuentes), *Lake Titicaca Water / Puno* (NMF descubrió `bahía interior, puno`; Q-Learning `-2.1%` cuando Greedy ya cubría diversidad → ajuste identificado para ordenar colas por relevancia pura), y *Offline ML Education* (empate `0.0%`).
  - **Compresión real arXiv HTML (`2401.00001v1`):** `153,383 B` → `28,950 B` (**`81.1%` de ahorro** preservando 4,776 palabras íntegras).

---

## Bucle 6 — Auditoría de Hardware Local, CLIs de Deploy y Estrategia Azure vs Free Tier (16:37–16:40)

- **Hardware verificado:** Apple **M5 Pro (`arm64`)**, **15 cores**, **24 GB RAM**, **125 GB SSD libres**. Nota crítica: compilar contenedores nube como `linux/amd64` (vía GitHub Actions o `az acr build`).
- **CLIs verificados (sin exponer secretos):**
  - **Autenticados listos para usar:** `gh` (`ForLess01`, SSH), `az` (**`Azure for Students` activo**), `vercel` (`forless01`), `supabase` (1 cupo gratuito activo disponible en `sa-east-1` São Paulo), `gcloud`.
  - **Instalados sin sesión/daemon:** `render` (`unauthorized`), `docker` (`daemon detenido`).
  - **No instalados:** `wrangler`, `flyctl`, `railway`, `firebase`, `playwright` (se instala como `devDependency`).
- **Decisión de infraestructura actualizada:** **Vercel** (PWA HTTPS, 0 cold start) + **Azure Container Apps Consumption** (grant siempre gratuito + opción `minReplicas=1` durante la exposición = 0 s cold start, 1–2 GB RAM vs 512 MB / 60 s de Render) + **Supabase PostgreSQL (`sa-east-1`)** + **GitHub Actions**.

---

## Bucle 7 — Prueba Exacta de McNemar, Ajuste Q-Learning y Catálogo de 5 Temas de Demo (16:39–16:41)

- **Script ejecutado:** `try/offgrid_research/run_loop7_verification.py` (16 s, resultados en `loop7_verification.json`).
- **Prueba exacta de McNemar (corrección por continuidad) sobre Wikispeedia:** `+1,000` ($p = 0.0973$, no significativo), `+5,000` ($p = 0.0129$), **`+7,535` limpio ($p = 0.000119$, altamente significativo)**, lote 20× duplicado (neto `-39`, rechazado).
- **5 consultas de demostración pre-verificadas en vivo (2.6–3.5 s c/u) con Q-Learning mejorado (colas internas por relevancia pura):**
  - *AI & Agriculture Altiplano (Quinoa/Frost)*: **2 tesis UNA Puno**, Q-Learning **`+15.9%`** (`5/5` vs `3/5` temas).
  - *Automation Models in Peru*: **2,487 tesis ALICIA**, Q-Learning **`+9.7%`** (`5/5` vs `4/5` temas).
  - *Solar Renewable Energy High Andes*: **6 de 8 tesis son UNA Puno**, Q-Learning **`+3.4%`** (`5/5` vs `4/5` temas).
  - *Lake Titicaca Water Quality (Puno)*: **3 tesis UNA Puno**, NMF descubre `bahía interior, puno`, `5/5` temas (`-1.0%` empate técnico).
  - *Offline ML for Rural Education*: **1 tesis UNA Puno**, `5/5` temas (`0.0%` empate).

---

## Bucle 8 — Instalación de Skills y Definición de Identidad de Marca (`Quipu`) (16:49–16:52)

### Checklist de cierre de preparación
- [x] **Nombre oficial definido:** **`Quipu`** (*Quipu — Predictive Offline Knowledge Engine*), reemplazando el nombre provisional `OFFGRID` en la capa de producto e identidad visual.
- [x] **Skills instaladas y verificadas en `~/.agents/skills/`:**
  - [x] `fastapi` (`fastapi/fastapi@fastapi`)
  - [x] `supabase-postgres-best-practices` (`supabase/agent-skills@supabase-postgres-best-practices`)
  - [x] `multi-stage-dockerfile` (`github/awesome-copilot@multi-stage-dockerfile`)
  - [x] `playwright-best-practices` (`currents-dev/playwright-best-practices-skill@playwright-best-practices`)
  - [x] `pwa-development` (`alinaqi/maggy@pwa-development`)
  - *(Nota: `PromptScript` reportó no soportar instalación global `-g`; las 5 skills quedaron instaladas y verificadas en `~/.agents/skills/*/SKILL.md`.)*
- [x] **Prompt oficial del logotipo definido:** símbolo geométrico minimalista inspirado en un quipu andino / grafo de nodos conectados (azul zafiro `#0F4C81` + verde azulado `#0F766E` sobre fondo blanco limpio, apto para ícono PWA 512×512 y favicon 32×32).
- [x] **Logotipos e íconos PWA finales de `Quipu` cerrados (ganador: Propuesta 10 — *Dark Squircle Tricolor*) en `assets/brand/`:**
  - [x] Descartados y eliminados todos los borradores previos (`proposals/`, `svg_proposals/`, `svg_minimal/`) para mantener el repositorio limpio.
  - [x] **Vectores definitivos (1.8 KB, fondo transparente real sin máscaras):** `assets/brand/quipu-icon-dark.svg`, `assets/brand/quipu-mark-light.svg`, `assets/brand/quipu-mark-dark.svg`, `assets/brand/favicon.svg`.
  - [x] **Pack PNG PWA exportado desde el SVG ganador:** `assets/brand/icon-512.png` (17 KB), `assets/brand/icon-192.png` (6.3 KB), `assets/brand/apple-touch-icon.png` (180×180), `assets/brand/favicon-32.png` (1.0 KB).

---

## Bucle 9 — Auditoría Final de Calidad de Datasets (BEIR/SciFact, Wikibooks, OULAD), PRD y Limitaciones (17:41–17:46)

- [x] **Benchmark objetivo de recuperación académica descargado y ejecutado (`BEIR / SciFact`, 2.81 MB, `try/offgrid_research/scifact.zip`):** `5,183` resúmenes científicos y `300` consultas de prueba con juicios humanos (`qrels`).
  - **Resultados reales (`run_scifact_ir_benchmark.py`, 3.83 s):** LSA/SVD solo (`NDCG@5 = 0.3371`), TF-IDF (`0.5417`), Okapi BM25 (`0.5531`), **Quipu Hybrid (`0.65 BM25 + 0.25 TF-IDF + 0.10 SVD`) = `0.5575` NDCG@5 y `0.5362` MRR@5** (+2.40 pp MRR sobre TF-IDF, <120 MB RAM).
- [x] **Wikibooks API (EN & ES) verificado `HTTP 200` (0.72–0.94 s):** libros universitarios completos CC BY-SA reutilizando el cliente MediaWiki de Wikipedia.
- [x] **OULAD y Redalyc auditados y descartados con fundamento:** OULAD contiene IDs anónimos de Moodle sin texto ni títulos legibles; Redalyc devuelve HTML sin API JSON estable.
- [x] **Producto esperado y restricciones congelados:** redactados `docs/11_PRODUCTO_ESPERADO_PRD.md`, `docs/12_LIMITACIONES_Y_RESTRICCIONES.md` y `docs/datasets/07_auditoria_calidad_y_beir_scifact.md`. **Veredicto final: NO se requieren más datasets ni más rondas de exploración documental; fase de investigación 100% cerrada.**
- [x] **Rate limits de las 7 APIs activas auditados (políticas oficiales + cabeceras HTTP reales, 17:49):** confirmado `CrossRef Polite` (`x-rate-limit-limit: 3/1s`, `x-concurrency-limit: 3`), `arXiv` (`1 req / 3 s`, 1 conexión), `DOAJ` (`~2 req/s` tras Cloudflare), `Wikipedia/Wikibooks` (`User-Agent` obligatorio + batching `titles=A|B`) y constancia explícita de que `ALICIA` y `LA Referencia` no publican cabeceras `X-RateLimit` (se impone tope conservador `≤ 1 req/s` + caché TTL 30 min). Documentado en `docs/12_LIMITACIONES_Y_RESTRICCIONES.md`.
- [x] **Los 3 planos formales de arquitectura completados (17:58):**
  - [x] `docs/13_ARQUITECTURA_UI_UX.md` (Sitemap, Design Tokens 3 capas alineados a Quipu #10, 4 User Journeys, wireframes 375 px / 1280 px, árbol de estado React + IndexedDB).
  - [x] `docs/14_ARQUITECTURA_SISTEMA_APP.md` (Modelo C4 Contexto/Contenedores/Componentes Clean Architecture, secuencia anti-`429`, máquina de estados offline, seguridad CORS/`X-Admin-Key`).
  - [x] `docs/15_ARQUITECTURA_MODELO_ML_MLOPS.md` (Pipeline Online ~240 ms, Pipeline Offline CT + Isolation Forest + Champion–Challenger, contrato JSON de Feature Store/Model Registry y presupuesto RAM ~170 MB).
- [x] **Rediseño UX por roles + Skills de usabilidad instaladas y skill propia creada (18:11):**
  - [x] Instaladas `ui-ux-pro-max` (`514.7K`) y `mobile-native` (`201.3K`) en `~/.agents/skills/`.
  - [x] Creada skill propia LLM-first `skills/quipu-role-ux/SKILL.md` (con `references/role-views.md` y registro en `AGENTS.md`) aplicando **Progressive Disclosure por rol**: Student (3 toques, cero jerga ML), Evaluator (`AI Inspector` desplegable bajo demanda), Academic Editor (`+ Add Course PDF` + Git PR) e IT Admin (`/admin` aislado).
  - [x] Actualizados `docs/13_ARQUITECTURA_UI_UX.md` y `docs/05_SKILLS_Y_ESTANDARES.md`.
- [x] **Inicialización del repositorio y limpieza de espacio de trabajo (19:05):**
  - [x] Datasets limpios trasladados a `data/raw/wikispeedia/` y `data/raw/scifact/scifact.zip`; carpeta temporal `try/` eliminada completamente.
  - [x] `.gitignore` configurado (excluyendo `.env`, `graphify-out/`, `.DS_Store`, `try/`, `node_modules/`, `.venv/`).
  - [x] Repositorio Git inicializado en rama `main` y remoto público creado en GitHub (`https://github.com/ForLess01/quipu`).
- [x] **Bucle 10 — Cuotas Cloud, Versiones Fijadas, Scorecard ML, Reglas Git/Agentes y Relevo Multi-Agente (19:15):**
  - [x] Verificadas cuotas reales 2026 de **Vercel Hobby** (`100 GB/mes`, `1M CDN reqs`), **Azure Container Apps** (`180k vCPU-s`, `360k GiB-s`, `2M reqs/mes` siempre gratis), **Supabase Free** (`500 MB`, pausa 7 días) y **GitHub Actions + GHCR** (público: minutos ilimitados y sin rate limit de pull).
  - [x] Consultadas versiones exactas vigentes en npm (`react 19.3.1`, `vite 8.4.4`, `tailwindcss 4.3.5`, `vite-plugin-pwa 2.0.0`, `idb 8.0.4`, `recharts 3.11.3`, `@playwright/test 1.66.0`) y PyPI (`fastapi 0.168.1`, `scikit-learn 1.10.0`, `httpx 0.29.0`, `pypdf 7.4.0`, `psycopg 3.3.10`, `pytest 9.2.0`, `ruff 0.17.7`) — congeladas por lockfiles `uv.lock` y `pnpm-lock.yaml`.
  - [x] Endurecido `.gitignore` contra artefactos locales de agentes (`.atl/`, `.engram/`, `.sdd/`, `.claude/`, `.codex/`, `.cursor/`, `.gemini/`, `graphify-out/`, `.env*`) y reforzado `AGENTS.md` con reglas de *verificar antes de modificar*, confirmación de Git y umbrales ML.
  - [x] Creados `docs/16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md` y la bitácora viva de relevo multi-agente `HANDOFF.md` en la raíz del repositorio.
  - [x] Creada guía maestra enrutadora pura `QUIPU_MASTER_GUIDE.md` (sin duplicar contenido: mapa *"si buscas X → consulta Y"*, protocolo de actualización y **regla obligatoria de avisar al usuario antes de editar docs normativos**) + regla estricta de toolchain (**SIEMPRE `pnpm` / NUNCA `npm`**, **SIEMPRE `uv` / NUNCA `pip` directo**) en `AGENTS.md`, `HANDOFF.md` y `.gitignore` (`package-lock.json` y `yarn.lock` bloqueados).
- [x] **Bucle 11 — Descarga Total y Auditoría Empírica de Calidad/Servibilidad de Datasets (`19:25–19:36`):**
  - [x] **Wikimedia Clickstream ES Nov 2026 (`data/cache/clickstream-eswiki-2026-11.tsv.gz`, 42.05 MB):** escaneado íntegro (`3,030,701` filas, `0` malformadas, `52.17%` enlaces internos `link`). Se detectó y corrigió un bug de truncamiento (`head(60000)` eliminaba `11,856` de `12,209` aristas Perú/académicas); ahora `data/feature_store/clickstream_es_2026_11.parquet` (`1.17 MB`, `60,209` aristas) conserva el **100% (`12,209/12,209`)** de las transiciones Perú/Altiplano/académicas + top `48,000` generales.
  - [x] **Catálogo guiado Perú 15 artículos (`data/feature_store/peru_guided_catalog.json`, 76.7 KB):** se detectaron y corrigieron tres límites reales de MediaWiki API (`exlimit=1` al agrupar títulos sin `exintro=1`, tope servidor `exchars <= 1200` y truncamiento alfabético de `pllimit=500`). Al consultar artículo por artículo sin `exchars` y filtrar con `pltitles=`, los 15 artículos quedaron completos (`566–771` palabras, mediana `727`, promedio **`8.4`** enlaces internos en catálogo; `Peru` enlaza a `12/14` artículos).
  - [x] **Corpus semilla académico multi-fuente (`data/feature_store/academic_seed_corpus.parquet`, 156 KB):** `130` documentos limpios `EN+ES` (`91 EN`, `39 ES`, `0` vacíos, `0` duplicados) en los 5 dominios demo (`23–31` docs/dominio). Hallazgos y correcciones empíricas:
    - **CrossRef:** sin filtro solo `20%` traía abstract usable; con **`&filter=has-abstract:true`** subió a **`95%`** (`19/20`, mediana `185` palabras).
    - **ALICIA–CONCYTEC (Perú):** dio `HTTP 200` a las `16:39`, pero presentó **5/5 timeouts consecutivos** entre `19:26` y `19:34` (incluso por IPv4), demostrando inestabilidad intermitente real de servidor estatal. **Solución verificada:** **LA Referencia** respondió `100%` estable (`22` docs limpios, mediana `256` palabras) e indexa directamente **292 tesis de la UNA Puno** y **176 registros del Lago Titicaca (ANA Perú)**, actuando como respaldo natural sin caída junto al Snapshot Cache.
    - **arXiv HTML full-text:** sonda en 5 papers cosechados dio **`4/5` (`80%`) HTML completo (`89–202 KB`)** y `1/5` (`2017`) `HTTP 404` con fallback limpio a abstract Atom.
    - **DOAJ:** `100%` abstracts válidos (`mediana 228` palabras), pero devolvió `1` registro en ruso (`ru`); se agregó filtro explícito `lang in {"en", "es"}`.
    - **Wikibooks EN:** solo `3` capítulos útiles (`>=15` palabras, mediana `853` palabras) en las 5 consultas por presencia de páginas TOC/índice → clasificado honestamente como **fuente auxiliar condicional**, no troncal.
  - [x] **Wikispeedia + Isolation Forest en sesiones humanas reales:** evaluado sobre sesiones reales agrupadas por `hashedIpAddress` (`6,883` sesiones humanas válidas; `300` train / `200` held-out reales + `40` ataques realistas de replay/bot/enlaces forjados). En la primera corrida el dwell-time crudo de cola pesada generó `7.5%` FP sobre humanos lentos; aplicando `log1p` + tope de lectura lenta (`180 s/paso`) + `contamination=0.01`, alcanzó **`ROC-AUC = 0.9984`**, **`PR-AUC = 0.9918`**, **`40/40` (`100%`) ataques bloqueados** y **`4/200` (`2.0%`) FP**, superando todas las puertas de CI.
  - [x] **BEIR / SciFact (`data/raw/scifact/scifact.zip`, 2.7 MB):** auditado íntegramente (`5,183` docs, **`0` vacíos/cortos `<15` palabras**, mediana `204` palabras, p95 `356`, `339` pares `qrels` test).
  - [x] Generados `data/feature_store/DATA_QUALITY_REPORT.json` y `data/feature_store/manifest.json` con checksums SHA-256 deterministas.
  - [x] Actualizados (con aprobación explícita del usuario) los 7 documentos normativos (`docs/datasets/01_*`–`05_*`, `07_*` y `docs/12_*`) eliminando rutas obsoletas de `try/` e incorporando los 6 hallazgos empíricos.
- [x] **Bucle 12 — Auditoría Ampliada en HuggingFace, GitHub, Kaggle y Datos Abiertos Perú (`19:41–19:48`):**
  - [x] **Candidatos evaluados empíricamente y recomendados para incorporar (`4.26 MB` en total, descargados en `data/cache/extra_audit/`):**
    1. **`spanish-ir/messirve` (config `pe`, split `test` — HuggingFace, `1.57 MB`, `CC BY-NC 4.0`):** **`5,458` consultas reales de usuarios del Perú** en español + `3,784` pasajes de Wikipedia ES (`mediana 69` palabras, solo `0.5%` cortos `<15` pal.). Benchmark en 500 consultas peruanas (`0.88 s`): `TF-IDF NDCG@5 = 0.4868` vs `BM25 = 0.5781` vs **`Quipu Hybrid (0.80/0.15/0.05) = 0.5686`** (`+8.18 pp` sobre TF-IDF).
    2. **`lightonai/nanobeir-multilingual` (`NanoSCIDOCS_en` + `NanoSCIDOCS_es` + `qrels` — HuggingFace, `2.69 MB`, `Apache-2.0`):** recuperación científica de **Ciencias de la Computación / Ingeniería** en inglés y español (`2,210` papers, `50` consultas con `qrels`; gotcha honesto: `15.9%` del corpus original SCIDOCS solo trae título). En `NanoSCIDOCS_es`, **`Quipu Hybrid (0.80/0.15/0.05)` (`NDCG@5 = 0.2710`, `MRR@5 = 0.5040`) supera tanto a `TF-IDF` (`0.2637` / `0.4580`) como a `BM25` (`0.2610` / `0.4667`)**, y en `BEIR/SciFact` (`title+text`) alcanza **`NDCG@5 = 0.6443`**.
  - [x] **Candidatos auditados y descartados con evidencia:**
    - `confiwent/Real-world-bandwidth-traces` (GitHub, `MIT`, 3G HSDPA Noruega): auditados `20` trazas `cooked_3gp` + `12` `traces_3gp` — ambos vienen pre-filtrados por Pensieve ABR con **`0` cortes `<0.1 Mbps`**, por lo que no sirven para predecir desconexiones rurales (aunque confirman empíricamente presupuestos realistas de `5–25 MB` en 60 s en 3G).
    - `MTEB-BR/scielo-clustering` (`2.3 MB`): textos en **portugués**, no español.
    - `elifepathways/sciencebeam-dataset-scielo-preprints` (`598.5 MB`) y `eduagarcia/scielo_abstracts` (`1.6 GB`, sin licencia): demasiado pesados o formato OCR/JATS PDF.
    - `junaid1993/bot_detection_advanced` (`126 MB`): clasificación de texto SMS/Twitter (`"y r u always l8"`), no telemetría de sesiones de navegación.
    - `BEIR/scidocs.zip` completo (`135.9 MB`): reemplazado limpiamente por `NanoSCIDOCS_en/es` (`2.69 MB`).
    - `mteb/SpanishPassageRetrievalS2S` (`70 KB`): muestra mínima pediátrica, superada ampliamente por `messirve/pe`.
    - `aubokani/Bandwidth-Dataset` (GitHub): sin licencia (`None`) y trazas 2008/2015.
    - `Kaggle`: sin CLI/token configurado (rompería CI sin secretos) y datasets equivalentes de menor ajuste o >1.5 GB.
    - `datosabiertos.gob.pe` API CKAN v3: devolvió `HTTP 404`.
  - [x] **Promoción y auditoría profunda de calidad/cantidad (`19:50–19:53`):**
    - Promovidos a `data/raw/messirve_pe/` (`1.57 MB`) y `data/raw/nanoscidocs/` (`2.69 MB`) con auditoría en `data/feature_store/PROMOTED_HF_QUALITY_AUDIT.json`.
    - **Hallazgo crítico de calidad en `NanoSCIDOCS`:** `362/2210` filas (`16.4%`) eran defectuosas (`344` abstracts EN vacíos que generaron `355` alucinaciones/rechazos de LLM traductor en ES tipo *"Sure, please provide the English document text..."* + avisos JSTOR). Purgadas las `362` filas y resincronizados los `qrels` → `1,848` papers CS limpios (`0` vacíos, `0` mojibake, `0` artefactos LLM, `0` `qrels` huérfanos, `50` queries, `229` `qrels`), subiendo `Quipu Hybrid (0.80/0.15/0.05)` a **`NDCG@5 = 0.3141` (EN)** y **`0.2820` (ES)** (superando a TF-IDF y BM25 en ambos idiomas).
    - **Verificación `MESSIRVE/pe`:** `5,458` consultas únicas peruanas, `3,784` pasajes únicos Wikipedia ES (`1:1`), `0` nulos, `0` mojibake, solo `27` (`0.49%`) pasajes `<15` palabras.
    - Actualizados `docs/datasets/07_auditoria_calidad_y_beir_scifact.md` y `docs/16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md` con los resultados saneados.
- [x] **Bucle 13 — Biblioteca Científica de Artículos para Quipu y Sílabo SIS320 (`19:57–20:06`):**
  - [x] Recuperados y verificados **13 preprints de arXiv** mediante la skill oficial `literature-search-arxiv` (respetando 1 req/3 s y registrando aviso de términos en `.licenses/literature_search_arxiv_LICENSE.txt`) + **7 artículos fundacionales con DOI verificado** (WWW, Nature, IEEE ICDM, Machine Learning, NeurIPS, IJMC, LA-WEB).
  - [x] Generados `docs/articulos/README.md` y 8 documentos temáticos (`docs/articulos/01_*` a `08_*`) vinculando fundamentos matemáticos, semanas exactas del sílabo SIS320 (Unidades 1 y 2), implementación en Quipu, proyectos derivables y respuestas de defensa.
- [x] **Bucle 14 — Matriz Integral de Pruebas, Criterios de Filtro y Sincronización Documental (`20:07–20:10`):**
  - [x] Creado `docs/17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md` con **7 capas** y **37 pruebas deterministas** (`T-DATA-01..06`, `T-ML-01..10`, `T-API-01..07`, `T-SEC-01..05`, `T-FE-01..05`, `T-E2E-01..04`, `T-OPS-01..05`), especificando herramienta exacta, criterio binario de filtro (`PASS`/`BLOCK`/`REJECT`/`WAIT`), pipeline que bloquea y orden de cortocircuito de los 8 filtros Champion–Challenger.
  - [x] Sincronizados `docs/06_CONTRATOS_API_Y_BASE_DE_DATOS.md` (reemplazados `npm`/Render/Cloudflare por `pnpm`/Vercel/Azure Container Apps/`ghcr.io`), `docs/15_ARQUITECTURA_MODELO_ML_MLOPS.md` (pesos `0.80/0.15/0.05` y `Isolation Forest` `contamination=0.01` + `log1p` dwell-time) y `QUIPU_MASTER_GUIDE.md` (indexando `docs/17_*` y `docs/articulos/*`, verificado con `0` enlaces rotos).
- [x] **Bucle 15 — Saneamiento documental aprobado por el usuario (`20:17–20:54`):**
  - [x] Auditoría previa: 42 Markdown del proyecto, 73 enlaces locales válidos, 9 digests SHA-256 coincidentes; anexo v2 de Wikispeedia reproducido en memoria (15 checks).
  - [x] Cinco ejecutores delegados, cada uno con superficie de edición disjunta: `docs/01,02,03,05,08` (rúbrica oficial vs. decisiones internas; stack Vercel + Azure Container Apps + GHCR + Supabase); `docs/06,12,14` (búsqueda libre y ranking en dispositivo, federación solo por cinco `topic_id` curados, telemetría opt-in con `session_token`/`elapsed_ms`/`local_seq`); `docs/07,10,15,16` + `docs/datasets/01` (evidencia histórica no recuperada `166/102` separada del anexo reproducido `166/99` → `WAIT`, duplicado artificial `278/317` → `REJECT`; TruncatedSVD sin centrar ≠ PCA); `docs/09,11,13` (criterio medible: cada documento empaquetado abre en `<300 ms` tras reapertura offline en frío); `docs/articulos/*` + `docs/datasets/02–07`.
  - [x] Coordinador: `AGENTS.md`, `QUIPU_MASTER_GUIDE.md`, `OFFGRID_MASTER_PLAN.md` y `docs/17` (42 IDs de prueba, gate ordenado, `elapsed_ms` offline).
  - [ ] Pendiente: medir latencia/memoria reales y una evaluación fresca (las cifras actuales son estimaciones o históricas); la etiqueta de UI `PCA 2D` en `skills/quipu-role-ux/SKILL.md` describe una proyección TruncatedSVD y requiere aprobación para corregirse.
- [x] **Bloque 1 — Backend FastAPI + ML/RL + Feature Store + pipelines (`2026-12-15`, rama `feat/backend-block1`):**
  - [x] Commits `3559095` → `0bc3e6e` (scaffold `uv`/Python 3.12, Feature Store, ML, anomalías, empaquetador RL, gate/registry, conectores, SQLite, API, rutas guiadas, `ml_pipelines/`, `Dockerfile`). Suite `368 passed, 1 xfailed`; `ruff` limpio.
  - [x] Scorecard medido: SciFact NDCG@5 `0.6518` (> TF-IDF `0.6261`); NanoSCIDOCS_es Hybrid `0.2797` > TF-IDF `0.2540`, MRR@5 `0.4913` ≥ BM25 `0.4730`; MESSIRVE/pe `0.6161` > `0.6109`; Isolation Forest AUC `1.0`, recall `40/40`, FP `1.0%` (semilla 42); empaquetador RL cobertura = Greedy en 20/40/100 KB, `< 500 ms`.
  - [x] **Recuperado el Silhouette Wikispeedia `k=20` = `0.9573`:** el anexo agrupa vectores one-hot de categoría superior (`categories.tsv`), no la bolsa de enlaces (`0.24`). sklearn `KMeans` alcanza el mismo Silhouette con otra partición (→ `4,918`, `166/102`, la cifra "no recuperada"); el port exacto del K-Means del anexo reproduce `4,921` (`166/99`, IC95 `[+0.46, +1.30]` pp, McNemar exacta `p=4.6e-5`) → `WAIT`; lote duplicado `4,815` (`278/317`) → `REJECT`.
  - [x] Fila 5 del scorecard cubierta tal como está escrita: `5` temas × `3` presupuestos de punta a punta (`/api/search` → `/api/pack/plan`), cobertura RL = Greedy `5/5` en los `15` casos, `43–80 ms`.
  - [ ] Mojibake SciFact: el daño está en origen (idéntico en BEIR y en el release de AllenAI); `6/8` docs reparados al cargar con `backend/app/mlops/scifact_repairs.json` (cp1252 + Semantic Scholar + `©` por contexto; archivo crudo intacto, NDCG@5 sin cambio `0.6518`); `12207167` y `36271512` quedan como `xfail` estricto (OCR de escaneos sin fuente limpia ni PDF abierto, fuera de `qrels`). Pendiente de decisión: `docs/07:14` y `docs/16` (fila 3) marcan `0.9573` como no recuperado; `docs/16` dice Python 3.11 (requiere 3.12 por `numpy 2.5.5`); `docker build` no ejecutado; FP de Isolation Forest: la variación viene de la muestra de sesiones del propio protocolo (20 muestras: FP medio `1.23%`, máx `4.0%`, `4/20` > 2%; con 20 semillas del bosque sobre la misma muestra, máx `2.0%`; `max_samples=1.0` no lo corrige → `3/20`), no del detector; el gate de CI corre el protocolo documentado con muestra fija.

- [x] **Bloque 2 — Frontend PWA offline-first (`2026-12-16`, rama `feat/frontend-block2`, sin push):**
  - [x] CORS del backend por orígenes exactos configurables (`QUIPU_CORS_ORIGINS`, sin comodines ni credenciales; `docs/14:157`) — `1ddb28c`, verificador independiente 6/6.
  - [x] `frontend/` con pnpm (Node 24): versiones de `docs/16 §2.2` resueltas exactas, `pnpm-lock.yaml` + `pnpm-workspace.yaml` versionados; tokens de `docs/13`, navegación inferior/lateral sin `/admin`, estado `Offline · Local Library` (`e9f9da7`).
  - [x] Núcleo offline: IndexedDB `offgrid_db_v1__<env>` con los 6 almacenes de `docs/06:182-187`; descarga atómica (cuota ×0.85, tope 25 MB, `ready` en una sola transacción tras verificar el 100%); `manifest_sha256` idéntico al backend incluido el escape ASCII de `json.dumps`; búsqueda y notas solo en dispositivo; telemetría `OFF` por defecto (`d5496d4`). Hallazgo del verificador: una revocación durante una sincronización en vuelo que fallaba reescribía el outbox → corregido con generación de consentimiento (`500c355`).
  - [x] Pantallas Explore/Planner/Library/Reader/Pending/Settings, `AI Inspector` y `/admin` (4 pestañas; clave solo en memoria) (`b661fe7`); enlaces en línea del Reader pasan por el diálogo `Requires Internet` (`df0c08d`). Suite frontend `163 passed`, `tsc` limpio; T-FE-03 y T-FE-04 cubiertas en jsdom.
  - [x] Puertas Playwright sobre el build de producción (autorizado por el usuario): T-FE-02, T-FE-05 y T-E2E-01..04 `7 passed`; reapertura offline con perfil persistente, cada documento legible en 32–37 ms (presupuesto 300 ms); descarga interrumpida y cuota insuficiente conservan el paquete previo (`25469af`, `dcf4e39`).
  - [x] D1 decidido por el usuario: `Add Course PDF` en Explore (`docs/13:97,140`) con guardado privado en el dispositivo (OPFS, sin red; `docs/14:158` "privados solo locales") o `Confirm Upload` editorial con clave en memoria; sin quinta pestaña en `/admin` ni dependencia nueva (`ff39355`, verificador 0 bloqueantes).
  - [ ] Pendiente: T-E2E-02 con datos reales requiere que el backend sirva enlaces (hoy `links=()`) y un contrato de ID de enlace (56/75 títulos tienen espacios o acentos).

---

### 2026-12-16 — Entrega de snapshots de demostración

- `f0e7e07` y `5a197dd` ya aportaban el generador y los datos auditados. El `Dockerfile` no copiaba los respaldos a la etapa final; ahora declara `/srv/data/snapshots` bajo la raíz de datos configurada.
- `backend/tests/pipelines/test_dockerfile.py` detectó la omisión antes del cambio. `test_build_snapshots.py` coteja 32 archivos con el informe y la auditoría, y prueba las 70 combinaciones de 5 temas, 2 idiomas y 7 fuentes con los conectores caídos. Las selecciones sin archivo quedan no disponibles, sin sustituir otra fuente, idioma o tema.
- Resultado local: 87 pruebas específicas aprobadas; backend completo 477 aprobadas y 1 xfail conocido de SciFact. Ruff sin errores. Se verificó la declaración de empaquetado, no la imagen compilada ni un despliegue.

---

### 2026-12-16 — Lectura guiada y descargas desde Pending

- La decisión de ruta usaba UUID con guiones y los artículos no estaban en el almacén de búsqueda. `backend/app/services/{route,pack}.py` y `backend/app/api/public.py` usan el formato hexadecimal de 32 caracteres y resuelven solo los IDs autorizados en el catálogo verificado, sin habilitarlos para la planificación general.
- `backend/tests/api/test_public_route.py` comprobó Peru → Lake_Titicaca y Bolivia con documentos reales, incluso al reabrir SQLite. Se verificaron atribución, enlaces, tamaño, SHA-256, manifiesto y rechazo de decisiones, versiones, límites o destinos no válidos.
- En `frontend/src/`, `api/client.ts` ordena copias de los conjuntos. `features/search/ExplorePage.tsx`, `features/reader/ReaderPage.tsx`, `features/pending/PendingPage.tsx`, sus pruebas y las de `client`, `features/shared/{pipeline,usePackDownload}.ts` y `offline/packDownloader.ts` vinculan la sugerencia al paquete y la entrada de cola del entorno. La cola persiste sin conexión; la autorización solo dura la sesión de la pestaña. Sin ella, se requiere seleccionar de nuevo la sugerencia. Una respuesta incompleta o alterada no confirma la descarga.
- Pruebas locales: 62 específicas de API y 64 de cliente; suites completas de 481 aprobadas y 1 xfail conocido de SciFact en backend, 214 aprobadas en frontend. Ruff y TypeScript sin errores. Próximo paso: verificación independiente y, con autorización para compilar, repetir T-E2E-02 contra la API real. No se ejecutaron compilaciones ni Playwright.

---

### 2026-12-16 — Recuperación de decisiones guiadas vencidas

- La verificación independiente confirmó con TypeScript las respuestas reales (9138 bytes esenciales; 13641 con Bolivia) y detectó que `404 decision_not_found` sugería volver a una búsqueda temática. Sin compilación ni navegador.
- `frontend/src/features/shared/pipeline.ts` invalida solo la decisión vencida de Pending y pide volver a Guided Route. `frontend/src/features/search/ExplorePage.test.tsx` comprobó que no se repite la solicitud, no se pierde la cola ni una decisión posterior y se propagan otros errores. Dos fallos iniciales; luego 16 pruebas específicas y 216 totales aprobadas, TypeScript sin errores. Pendiente T-E2E-02 en navegador con autorización para compilar.

---

### 2026-12-16 — Corrección de selección de artículo en T-E2E-02

- La ejecución base de `pnpm e2e` reprodujo un timeout al buscar el enlace Bolivia: `downloadPeruPack()` abría el artículo predeterminado Agriculture, mientras el fixture contiene el enlace únicamente en Peru.
- `frontend/e2e/T-E2E-02.spec.ts` ahora navega por Library al artículo Peru y valida el encabezado antes de comprobar notas offline y Pending. La prueba focalizada pasó (`1 passed`) y `pnpm e2e` pasó build, TypeScript y las 7 pruebas E2E (`7 passed`).
- La API sigue simulada en esta configuración; la ejecución contra el backend local real y el cambio/recuperación de versión siguen pendientes. No se modificaron lógica de producto ni workflows.

---

### 2026-12-16 — Bloque 3: automatización local

- `.github/workflows/ci.yml` ejecuta backend, frontend y las dos suites de navegador. `cd.yml` exige CI verde de un push propio a `main`, valida SHA, publica la imagen `linux/amd64` por digest, prepara la PWA con proxy `/api` y comprueba la entrega antes de promoverla. Se prevé recuperar la imagen anterior y revertir la PWA ante fallo posterior a la promoción.
- `ct_retrain.yml`: ejecución local de los dos lotes en registros SQLite de demo separados, integridad `1.0`. `clean` → `WAIT` (regla 7); `poisoned` → `REJECT` (regla 2). `.github/scripts/check-gate.sh` confirmó `ct-champion-6fc98e27` activo en ambos y rechazó un informe del lote incorrecto.
- `monitoring.yml` cada seis horas y manual. `.github/scripts/test-smoke.sh` validó `smoke.sh` con la PWA local y respuestas simuladas: 2,999 s aceptados; 3 s, HTTP 503, `db_ok: false` y release discrepante rechazados. `actionlint` y `shellcheck` sin errores.
- Pendiente remoto: fijar variables de repositorio `API_URL` y `WEB_URL` (orígenes HTTPS sin barra final). En `production`: `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_CONTAINER_APP`, `AZURE_RESOURCE_GROUP`, `VERCEL_PROJECT_ID`, `VERCEL_ORG_ID` y secreto `VERCEL_TOKEN`; configurar OIDC, acceso a la imagen, revisión única, registro persistente y versión activa compatible con el cliente. El chequeo `db_ok` del adaptador SQLite no demuestra conectividad con Supabase. Sin publicación, despliegue ni prueba remota de bloqueo de PR.

---

### 2026-12-16 — T-E2E-02 con FastAPI local

- Se reutilizó la PWA compilada. `frontend/playwright.real.config.ts` levanta la vista previa en `127.0.0.1:14765` y `backend/tests/e2e/serve_guided.py` en `127.0.0.1:18765`, con SQLite temporal y cambios de versión exclusivos de prueba. Los puertos dedicados evitan colisiones con el servidor de desarrollo.
- `frontend/e2e-real/guided.spec.ts`: 2/2 en Chromium (6,6 s). Peru → Lake Titicaca, nota y cola de Bolivia persistentes tras recargar sin solicitudes a `/api`, descarga explícita al reconectar. Tras cambiar la versión, `404 decision_not_found`, cola intacta, sin reintento automático ni planificación general, descarga exitosa al volver a elegir la sugerencia.
- Suite simulada: 7/7 (6,8 s); lecturas en 31,5–49,8 ms en Chromium local. Ruff y TypeScript sin errores. La medición no sustituye la prueba física en modo avión.

---

### 2026-12-16 — Auditoría publicable

- La protección de GitHub identificó posibles credenciales en IDs de registros de LA Referencia. Se sustituyeron los 34 identificadores de ese formato por huellas SHA-256 en las auditorías y, para 17 filas conservadas, en `doc_id` del corpus académico. El corpus mantiene 116 filas con los mismos textos, URLs y licencias. Se regeneró el manifiesto del Feature Store y se verificó integridad `1.0`; los snapshots publicados no cambiaron.
- `backend/tests/pipelines/test_build_snapshots.py` comprueba exclusiones tanto por ID como por huella. Las 87 pruebas focalizadas de snapshots y Dockerfile pasaron. La rama de entrega consolida el estado probado sobre el `main` remoto; se conserva el historial original en local.
- GitHub aceptó la rama `feat/quipu-delivery`. La primera corrida de CI (`49824316504`) falló en `Set up job`: `astral-sh/setup-uv@v10` no existe en el repositorio de la acción. Se verificó el tag `v7`, se aplicó en CI y CT, y CI quedó fijada a Ubuntu 24.04 para la instalación de Chromium.

---

## Ambigüedades pendientes de decisión del equipo

1. **¿Usar OpenAlex con API key gratuita o quedarse solo con los 6 conectores sin key?** Recomendación: arrancar con los 6 conectores sin key (`Wikipedia`, `arXiv`, `ALICIA`, `LA Referencia`, `DOAJ`, `CrossRef`) + PDF propio, y dejar el flag `OPENALEX_API_KEY` listo.
2. **¿Probar la PWA en Android, iOS o ambos durante la exposición?** Recomendación: llevar un Android verificado con la PWA ya instalada + QR en pantalla para que la docente la abra desde su propio teléfono.
