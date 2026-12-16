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

---

## Ambigüedades pendientes de decisión del equipo

1. **¿Usar OpenAlex con API key gratuita o quedarse solo con los 6 conectores sin key?** Recomendación: arrancar con los 6 conectores sin key (`Wikipedia`, `arXiv`, `ALICIA`, `LA Referencia`, `DOAJ`, `CrossRef`) + PDF propio, y dejar el flag `OPENALEX_API_KEY` listo.
2. **¿Probar la PWA en Android, iOS o ambos durante la exposición?** Recomendación: llevar un Android verificado con la PWA ya instalada + QR en pantalla para que la docente la abra desde su propio teléfono.
