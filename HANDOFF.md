# HANDOFF — Bitácora Viva de Continuidad Multi-Agente (`Quipu`)

> **INSTRUCCIÓN OBLIGATORIA PARA CUALQUIER AGENTE QUE TOME ESTE PROYECTO:**
> 1. **Lee este archivo COMPLETO** junto con `AGENTS.md` antes de editar o ejecutar comandos.
> 2. **No repitas investigación ya cerrada** (los 10 bucles previos están documentados en `docs/` y `OFFGRID_MASTER_PLAN.md`).
> 3. **Al terminar CADA unidad de trabajo**, actualiza este archivo (secciones *Estado actual*, *Último commit*, *Próximo paso atómico* y *Bitácora de relevo*) para que el siguiente agente pueda continuar sin perder contexto si se agota el rate limit.

---

## 1. Identidad y Coordenadas del Proyecto

| Campo | Valor actual |
|---|---|
| **Producto** | **`Quipu`** — *Predictive Offline Knowledge Engine* (SIS320 Unidad 2, UNA Puno, Grupo 5) |
| **Fecha crítica** | **Miércoles 16 de diciembre de 2026 — Puesto 1 (primeros en exponer)** |
| **Repositorio GitHub** | `https://github.com/ForLess01/quipu` (rama `main`, público, SSH `origin`) |
| **Último commit en `origin/main`** | `e4e2b88` (*chore: initialize Quipu repository with architecture docs, brand assets, and seed datasets*) — *(cambios locales pendientes de commit: hardening `.gitignore`, `AGENTS.md`, `HANDOFF.md`, `docs/16_*`)* |
| **Rama de entrega** | `feat/quipu-delivery` — copia consolidada de `f57f73b` con la auditoría de IDs externos saneada. Se conservó intacta la rama local `feat/frontend-block2`. |
| **Próximo paso atómico** | Verificar CI en GitHub para `feat/quipu-delivery`. `main` no tiene protección activa; la prueba de bloqueo de un PR defectuoso requiere configurar un check obligatorio. |
| **URL Producción Frontend (Vercel)** | *Pendiente (Bloque 4)* |
| **URL Producción Backend (Azure Container Apps)** | *Pendiente (Bloque 4)* |
| **Base de datos (Supabase `sa-east-1`)** | *Pendiente provisión en cupo libre activo (Bloque 4)* |

---

## 2. Reglas Duras Que Ningún Agente Puede Romper

1. **Toolchain estricto:** Frontend **SIEMPRE `pnpm`** (**NUNCA `npm` ni `yarn`**, prohibido `package-lock.json`); Backend **SIEMPRE `uv`** (**NUNCA `pip` directo**).
2. **Aviso obligatorio al usuario antes de editar docs normativos:** Ningún agente puede modificar `QUIPU_MASTER_GUIDE.md`, `AGENTS.md`, `OFFGRID_MASTER_PLAN.md`, `docs/01_*`–`docs/16_*`, `docs/datasets/*` ni `skills/*` sin informar primero al usuario (archivo, cambio y motivo) y recibir confirmación.
3. **Idioma de la App:** 100% **inglés** en toda la interfaz desplegada (3 pts de rúbrica). Contenido académico bilingüe (`EN` + `ES`).
4. **UX por roles (`skills/quipu-role-ux/SKILL.md`):** Estudiante ve flujo limpio de 3 toques **sin jerga ML**; gráficas ML/RL van en toggle **`AI Inspector`**; panel TI aislado en `/admin` con `X-Admin-Key`.
5. **Nunca subir basura local ni secretos:** `.atl/`, `.engram/`, `.sdd/`, `.claude/`, `.codex/`, `.cursor/`, `.gemini/`, `graphify-out/`, `try/`, `.env*` están en `.gitignore` y **NUNCA** se commitean ni pushean.
6. **Verificar antes de modificar:** Leer el archivo objetivo y contratos antes de editar; correr `uv run pytest` / `uv run ruff` / `pnpm build` tras cada cambio.
7. **Confirmación de Git:** Pedir confirmación explícita al usuario antes de `git commit` o `git push` (solo conventional commits, sin `Co-Authored-By`).
8. **Guardrails ML/APIs:** Respetar rate limits (`arXiv 1 req/3s Lock`, `CrossRef 3 req/s + mailto`, `DOAJ <= 1.5 req/s`, `ALICIA/LA Ref <= 1 req/s`) + caché TTL 30 min + Snapshot Fallback; nunca evadir retos anti-bot (`Anubis` / `SciELO 403`); nunca debilitar los umbrales de `docs/16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md`.

---

## 3. Mapa Rápido de Documentos Clave (No re-investigar)

- **Guía maestra (enrutador puro + protocolo de cambios):** `QUIPU_MASTER_GUIDE.md`
- **Plan general y bitácora:** `OFFGRID_MASTER_PLAN.md` · `docs/04_BITACORA_INVESTIGACION.md`
- **Contratos API + SQL DDL + IndexedDB + Workflows YAML:** `docs/06_CONTRATOS_API_Y_BASE_DE_DATOS.md`
- **UI/UX por rol + Design Tokens Quipu #10 + Wireframes:** `docs/13_ARQUITECTURA_UI_UX.md` + `skills/quipu-role-ux/SKILL.md`
- **Arquitectura C4 del Sistema:** `docs/14_ARQUITECTURA_SISTEMA_APP.md`
- **Arquitectura Modelo ML/RL + Pipeline MLOps:** `docs/15_ARQUITECTURA_MODELO_ML_MLOPS.md`
- **Cuotas Deploy + Versiones Stack + Scorecard Métricas:** `docs/16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md`
- **Estrategia Integral de Pruebas (7 capas, 37 pruebas y filtros exactos):** `docs/17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md`
- **Hardware M5 Pro + CLIs autenticados (`gh`, `az`, `vercel`, `supabase`):** `docs/08_HARDWARE_CLIS_Y_ESTRATEGIA_DEPLOY.md`
- **Assets de marca definitivos (Propuesta 10):** `assets/brand/` (`quipu-icon-dark.svg`, `quipu-mark-light.svg`, `quipu-mark-dark.svg`, `icon-512.png`, `icon-192.png`, `apple-touch-icon.png`, `favicon-32.png`, `favicon.svg`)
- **Biblioteca científica y estado del arte (20 artículos verificados, mapeados a SIS320):** `docs/articulos/README.md` y `docs/articulos/01_*` a `08_*`
- **Datasets semilla y Feature Store verificados en disco:** `data/raw/wikispeedia/` (`8.6 MB`), `data/raw/scifact/scifact.zip` (`2.7 MB`), `data/raw/messirve_pe/messirve_pe_test.parquet` (`1.57 MB`, `5,458` consultas reales de Perú), `data/raw/nanoscidocs/` (`2.69 MB`, `1,848` papers CS EN+ES saneados tras purgar `362` filas defectuosas/alucinaciones LLM), `data/cache/clickstream-eswiki-2026-11.tsv.gz` (`42.0 MB`, gitignored) y Feature Store auditado con SHA-256 en `data/feature_store/` (`clickstream_es_2026_11.parquet` `1.17 MB`, `academic_seed_corpus.parquet` `156 KB`, `peru_guided_catalog.json` `76.7 KB`, `DATA_QUALITY_REPORT.json`, `PROMOTED_HF_QUALITY_AUDIT.json`, `manifest.json`)

---

## 4. Checklist Maestro de Ejecución (Estado Vivo)

### Fase 0 — Investigación, Arquitectura, Marca y Repo
- [x] 10 bucles de investigación verificada (datasets, APIs, rate limits, BEIR/SciFact, Bootstrap 95%, McNemar, cuotas cloud, hardware, CLIs)
- [x] Identidad **Quipu** + logo ganador Propuesta 10 exportado en `assets/brand/`
- [x] Skills instaladas (`fastapi`, `supabase-postgres-best-practices`, `multi-stage-dockerfile`, `playwright-best-practices`, `pwa-development`, `ui-ux-pro-max`, `mobile-native`, `github-actions` + locales `branch-pr`/`work-unit-commits`) + skill propia `skills/quipu-role-ux/SKILL.md`
- [x] Repositorio remoto `https://github.com/ForLess01/quipu` creado y commit inicial `e4e2b88` subido
- [x] `.gitignore` blindado contra `.atl/`/`graphify-out/`/`.env` + `AGENTS.md` + `HANDOFF.md` listos
- [x] **Auditoría empírica completa de calidad y servibilidad de todos los datasets y Feature Store (`Bucle 11`):** descargado dump completo `clickstream-eswiki-2026-11.tsv.gz` (`42.05 MB`, `3,030,701` filas, `0` malformadas → `60,209` aristas con `100%` de `12,209` transiciones Perú/académicas preservadas), cosechado Feature Store limpio `EN+ES` (`130` docs, `0` vacíos, `0` duplicados) + catálogo guiado de 15 artículos de Perú (`566–771` palabras, `8.4` enlaces internos promedio) + Isolation Forest validado en sesiones humanas reales de Wikispeedia (`ROC-AUC = 0.9984`, `40/40` ataques bloqueados, `2.0%` FP) + manifiesto SHA-256 (`data/feature_store/manifest.json`)

### Bloque 1 — Backend FastAPI + ML/RL + Feature Store + Tests
- [x] Inicializar `backend/pyproject.toml` (`uv`) con arquitectura limpia (`api/`, `services/`, `ml/`, `mlops/`, `connectors/`, `db/`)
- [x] Implementar 7 conectores resilientes con rate limiter + caché TTL 30 min + Snapshot Cache de 5 consultas demo + ingesta PDF *(conectores `bab4af1`, ingesta editorial `backend/app/api/ingest.py`, generación `f0e7e07`, datos `5a197dd`: 32 archivos para los 5 temas; copia al runtime declarada y probada estáticamente, sin construir la imagen).*
- [x] Implementar pipeline ML/RL completo (BM25+TF-IDF+SVD, NMF, K-Means auto-K, Ward, Q-Learning MDP, Wikispeedia route model, Isolation Forest Quarantine Gate) *(`6e56c83`, `0a66fbb`; route model `a03aac5` + partición del anexo `15f155a`)*
- [ ] Implementar Feature Store Parquet + Model Registry + Champion–Challenger (Bootstrap 2,000 + McNemar) + Rollback + DB SQLite/Postgres *(Feature Store `d26cf32` + gate/registry/rollback `2300c92` + adaptador SQLite `backend/app/db/`; **falta el adaptador Postgres/Supabase** — `psycopg` declarado, sin uso)*
- [x] Implementar `ml_pipelines/` (`build_feature_store.py`, `train_candidate.py`, `simulate_batches.py`) + `Dockerfile` multi-stage (`linux/amd64`) *(`d39a16d`, `0bc3e6e`; `docker build` sin ejecutar)*
- [x] Suite `pytest` + `ruff` 100% verde cumpliendo todo el Scorecard de `docs/16_*` *(`401 passed, 1 xfailed` — el xfail estricto son 2 docs SciFact dañados en origen)*

### Bloque 2 — Frontend PWA Offline-First (100% Inglés)
- [x] Inicializar `frontend/` (Vite + React 19 + TS + Tailwind v4 + `vite-plugin-pwa` + `idb` + Recharts) copiando íconos de `assets/brand/` *(`e9f9da7`, versiones de `docs/16` resueltas exactas: TS 7.0.2, Vite 8.4.4, vite-plugin-pwa 2.0.0)*
- [x] Implementar 6 pantallas de Estudiante + toggle `AI Inspector` + `/admin` (4 pestañas) siguiendo `skills/quipu-role-ux/SKILL.md` *(`b661fe7` + `df0c08d`; `Add Course PDF` en Explore con guardado privado OPFS o `Confirm Upload` editorial `ff39355`; T-FE-05 verificado en Playwright)*
- [x] Implementar `idbStore.ts`, `sha256.ts`, descarga atómica, `localSearch.ts`, `Pending`, `Study Notes` y telemetría opt-in (`OFF` por defecto) *(`d5496d4` + `500c355`; el almacén vive en `src/offline/db.ts`)*
- [x] Playwright offline (`context.setOffline(true)`): 7/7 con API simulada y 2/2 con API local real. T-E2E-02 abre Peru, guarda la nota, recarga la cola sin red y recupera la descarga de Bolivia tras cambiar de versión.
- [x] Conectar las descargas guiadas con el catálogo verificado y la cola local. Una sugerencia requiere la decisión original de la sesión; guardar un enlace no concede acceso.

### Bloque 3 — Pipelines CI/CD/CT/Monitoring (GitHub Actions) *(definiciones locales; ejecución remota pendiente)*
- [x] Crear `.github/workflows/ci.yml`, `cd.yml`, `ct_retrain.yml`, `monitoring.yml` y verificadores en `.github/scripts/`. `actionlint` y `shellcheck` sin errores. CT local de demo: limpio `WAIT`, contaminado `REJECT`, mismo Champion.
- [ ] Verificar ejecución verde real en GitHub Actions + prueba controlada de PR fallido bloqueado

### Bloque 4 — Despliegue en Producción Real ($0)
- [ ] Crear proyecto Supabase `sa-east-1` y aplicar DDL de `docs/06_*`
- [ ] Publicar imagen `linux/amd64` en `ghcr.io` y desplegar en **Azure Container Apps (`Azure for Students`)**
- [ ] Desplegar Frontend PWA en **Vercel (`forless01`)** apuntando a Azure Container Apps
- [ ] Verificar QR real en celular físico + modo avión (cierre y reapertura en frío) + `/admin` en vivo

### Bloque 5 — Entrega de Informe TI y Material para Equipo
- [ ] Generar `docs/IT_OPERATIONS_REPORT.md` con URLs, capturas/evidencias de pipelines, runbook de despliegue y rollback

---

## 5. Comandos de Arranque Rápido (actualizar al crear `backend/` y `frontend/`)

```bash
# Estado del repo
git status -s && git log -n 3 --oneline

# Backend (una vez creado Bloque 1)
# cd backend && uv run pytest && uv run ruff check .
# cd backend && uv run fastapi dev app/main.py

# Frontend (una vez creado Bloque 2 — SIEMPRE pnpm, NUNCA npm)
cd frontend && pnpm install --frozen-lockfile && pnpm exec tsc --noEmit && pnpm exec vitest run
# cd frontend && pnpm dev   # proxy /api -> http://localhost:8000
# cd frontend && pnpm exec playwright install chromium && pnpm e2e   # build + 7 gates Playwright
```

---

## 6. Bitácora de Relevo entre Agentes

| Fecha / Hora (PET) | Agente / Sesión | Trabajo completado | Próximo paso exacto |
|---|---|---|---|
| `2026-12-16` | Preparación de entrega | Push protection marcó dos auditorías históricas de LA Referencia. La rama de entrega conserva los recuentos y las exclusiones mediante SHA-256 sin publicar los IDs señalados ni reescribir la rama original. Verificación local: 87 pruebas de snapshots y Dockerfile aprobadas. | Ejecutar CI en GitHub sobre la rama de entrega. |
| `2026-12-16` | T-E2E-02 real | `backend/tests/e2e/serve_guided.py`, `frontend/e2e-real/guided.spec.ts`, `frontend/playwright*.config.ts`, `frontend/vite.config.ts`. Desde `frontend/`, con `dist/` y dependencias instaladas: `pnpm exec playwright test --config playwright.real.config.ts` (2/2) y `pnpm exec playwright test` (7/7). Ruff y TypeScript limpios. | Validar CI remoto tras autorización. La prueba de teléfono físico sigue pendiente. |
| `2026-12-16` | Bloque 3 local | Cuatro workflows y scripts de validación. `bash .github/scripts/test-smoke.sh` con PWA compilada y API simulada: límite de latencia, HTTP, BD y versión comprobados. CT local en dos registros temporales; ambos mantienen `ct-champion-6fc98e27`. | Autorizar commit y push para probar CI, protección de `main` y PR controlado. CD requiere un entorno `production` provisionado con registro persistente y release activo; no se ha desplegado. |
| `2026-12-16 09:16` | Agente 2 (Claude Code, coordinador) | `frontend/e2e/T-E2E-02.spec.ts`: el test navegaba al primer artículo del paquete (Agriculture), aunque solo Peru tiene el enlace Bolivia del fixture; ahora abre Peru desde Library y comprueba su encabezado antes del flujo offline. `pnpm exec playwright test e2e/T-E2E-02.spec.ts`: 1 passed; `pnpm e2e`: build/TypeScript correctos y 7/7 E2E. Ambas corridas usaron API simulada; no se probaron endpoints reales ni se tocaron workflows. | Ejecutar T-E2E-02 con API local real y validar cambio/recuperación de versión; luego continuar los cuatro workflows de Bloque 3. Push, ejecución remota y despliegue no autorizados. |
| `2026-12-16` | Recuperación de Pending | La verificación independiente confirmó en TypeScript los datos reales (9138 bytes esenciales; 13641 con Bolivia) y detectó el mensaje incorrecto ante una decisión vencida. `frontend/src/features/shared/pipeline.ts` y `search/ExplorePage.test.tsx`: volver a Guided Route sin perder la cola ni una decisión nueva. 16/16 pruebas específicas y 216 totales aprobadas; TypeScript y `git diff --check` sin errores. | T-E2E-02 en navegador tras autorización; sin compilación ni navegador en esta verificación. |
| `2026-12-16` | Lectura guiada | `backend/app/{api/public,services/route,services/pack}.py` y `backend/tests/api/test_public_route.py`: descarga real tras reinicio, enlaces y límites. `frontend/src/`: `api/client`, `features/{search/ExplorePage,reader/ReaderPage,pending/PendingPage}` y sus pruebas, `features/shared/{pipeline,usePackDownload}.ts` y `offline/packDownloader.ts`: cola local, decisión por sesión y verificación de archivos. Backend: 481 aprobadas y 1 xfail conocido; frontend: 214 aprobadas; Ruff y TypeScript sin errores. | Verificación independiente y actualización del grafo local por el coordinador. T-E2E-02 contra API real requiere autorización para compilar; sin decisión vigente se debe volver a elegir la sugerencia. |
| `2026-12-16` | Entrega de snapshots | `backend/Dockerfile` incluye `data/snapshots` en `/srv/data/snapshots`. `backend/tests/pipelines/test_dockerfile.py` y `test_build_snapshots.py` verifican la etapa final, el inventario auditado y 70 selecciones sin red. 87 pruebas específicas; suite backend: 477 aprobadas, 1 xfail conocido; Ruff limpio. No se construyó la imagen. | Definir IDs para enlaces reales de Reader → Pending. Pendientes: Postgres en Bloque 4 y ejecución remota de los workflows tras autorización. |
| `2026-12-15 19:16` | Agente 1 (Gemini 4 Neon) | Cerrados 10 bucles de investigación, 24 docs verificados, marca Quipu #10, 9 skills + `quipu-role-ux`, repo `ForLess01/quipu` (`e4e2b88`), `AGENTS.md`, `HANDOFF.md`, scorecard y versiones fijadas. | Confirmar commit de governance docs y arrancar **Bloque 1 (`backend/` + `ml_pipelines/` + `pytest`)**. |
| `2026-12-15 19:36` | Agente 1 (Gemini 4 Neon) | **Bucle 11 — Auditoría empírica de datasets y construcción del Feature Store (`data/feature_store/`):** escaneado dump completo Clickstream ES Nov 2026 (`3.03M` filas), corregidos 6 bugs reales de datos (`MediaWiki exlimit/exchars/pltitles`, `CrossRef filter=has-abstract:true` 20%→95%, `DOAJ` filtro idioma `EN+ES`, `Clickstream` retención 100% aristas Perú, `Isolation Forest` log-transform dwell-time FP `7.5%→2.0%`, fallback `LA Referencia` ante timeout real 5/5 de `ALICIA`). | Esperar confirmación del usuario para actualizar `docs/datasets/*` + `docs/12_*` con hallazgos reales y arrancar **Bloque 1 (`backend/` + `ml_pipelines/` + `pytest`)**. |
| `2026-12-15 19:53` | Agente 1 (Gemini 4 Neon) | **Promoción y saneamiento profundo de datasets HF (`data/raw/messirve_pe/` + `data/raw/nanoscidocs/`):** detectadas y purgadas **`362` filas defectuosas (`16.4%`)** en `NanoSCIDOCS` (`344` abstracts vacíos EN + **`355` alucinaciones/rechazos de LLM traductor** en ES), dejando `1,848` papers CS limpios (`0` vacíos, `0` mojibake, `0` `qrels` huérfanos) donde `Quipu Hybrid (0.80/0.15/0.05)` supera a TF-IDF y BM25 en EN (`0.3141`) y ES (`0.2820`). Verificado `MESSIRVE/pe` (`5,458` consultas Perú limpias, `0` nulos/mojibake). Actualizados `docs/datasets/07_*` y `docs/16_*`. | Arrancar **Bloque 1 (`backend/` con `uv` + `ml_pipelines/` + `Dockerfile` + `pytest`)**. |
| `2026-12-15 20:06` | Agente 1 (Gemini 4 Neon) | **Bucle 13 — Biblioteca científica de artículos (`docs/articulos/`):** recuperados y verificados 20 artículos científicos (13 vía skill `literature-search-arxiv` + 7 fundacionales con DOI oficial) y redactados `docs/articulos/README.md` + 8 guías (`01_*` a `08_*`) cubriendo cada eje del sílabo SIS320 (U1+U2), su aplicación en Quipu, proyectos derivables y defensa ante jurado. | Confirmar registro de `docs/articulos/` en `QUIPU_MASTER_GUIDE.md` y arrancar **Bloque 1 (`backend/` con `uv`)**. |
| `2026-12-15 20:10` | Agente 1 (Gemini 4 Neon) | **Bucle 14 — Estrategia de pruebas y sincronización documental:** creado `docs/17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md` (7 capas, 37 pruebas con filtros deterministas `PASS`/`BLOCK`/`REJECT`/`WAIT` + orden de cortocircuito de 8 compuertas Champion–Challenger); sincronizados `docs/06_*` (`pnpm`/Vercel/Azure/GHCR), `docs/15_*` (`0.80/0.15/0.05` + `log1p` dwell `contam=0.01`) y `QUIPU_MASTER_GUIDE.md` (0 enlaces rotos). | Arrancar **Bloque 1 (`backend/` con `uv` + `ml_pipelines/` + `Dockerfile` + `pytest`)**. |
| `2026-12-15 21:10` | Agente 2 (Claude Code, coordinador) | **Bucle 15 — Saneamiento documental cerrado:** verificados los cinco relevos delegados (24 archivos de `docs/` modificados, sin commit); PCA vs TruncatedSVD, `docs/06` (sin `query` en payload) y `docs/17` ya conciliados. Registrado en `docs/04_BITACORA_INVESTIGACION.md` (Bucle 15). | Arrancar **Bloque 1** con documento de feature `odd/tasks/backend-block1.md` (TDD, `uv`). Commit de docs pendiente de confirmación del usuario. |
| `2026-12-16 20:30` | Agente 2 (Claude Code, coordinador) | **Bloque 2 F5 (D1 decidido por el usuario):** `Add Course PDF` en Explore según `docs/13:97,140`: `Choose PDF` → `Save on This Device` (OPFS privado, sin red, sin almacén IndexedDB nuevo) o `Confirm Upload` editorial a `/api/ingest/pdf` con clave de editor solo en memoria; Library `My PDFs`; `/admin` conserva 4 pestañas (`ff39355`, verificador 0 bloqueantes). Frontend `210 passed`, build OK, Playwright `7 passed`. Checklist del Bloque 1 conciliado con el código. | Decidir push al remoto para el **Bloque 3** (Actions solo corre en GitHub). Pendientes de Bloque 1: adaptador Postgres, contenido de 5 snapshots demo, servir `links` + contrato de ID de enlace (T-E2E-02 con datos reales). |
| `2026-12-16 19:30` | Agente 2 (Claude Code, coordinador) | **Bloque 2 F4** (autorizado: build + Playwright): suite Playwright sobre el build de producción, API simulada con `context.route` como en el job CI de `docs/06:203`; T-FE-02, T-FE-05 (375×812 y 1280×800) y T-E2E-01..04 en verde (`7 passed`), reapertura offline con perfil persistente y lectura en 32–37 ms. Arreglos: panel de descarga fijo tapaba el toggle del inspector en móvil, `Not valid` tras `Integrity Mismatch`, evento `pack_verified` con consentimiento (`25469af`); `workbox-window 7.4.1` agregado como peer de `vite-plugin-pwa` (`dcf4e39`). Frontend `165 passed`. | Decidir **D1** (`Add Course PDF`) y el contrato de IDs de enlace para que el backend sirva `links` (T-E2E-02 con datos reales). Luego Bloque 3 (GitHub Actions). |
| `2026-12-16 18:30` | Agente 2 (Claude Code, coordinador) | **Bloque 2 F0–F3** en `feat/frontend-block2` (sin push): CORS backend por orígenes exactos (`1ddb28c`, verificador 6/6); scaffold PWA + tokens + navegación (`e9f9da7`); núcleo offline IndexedDB por entorno, descarga atómica SHA-256 idéntica al backend, búsqueda/notas locales, Pending, telemetría opt-in + cliente API tipado (`d5496d4`, verificador: 1 bloqueante revocación en vuelo → `500c355`); pantallas Estudiante + AI Inspector + `/admin` (`b661fe7`, verificador 0 bloqueantes; enlaces en línea → diálogo `df0c08d`). Frontend `163 passed`, `tsc` limpio; backend `401 passed, 1 xfailed`. | Decidir **D1** (`Add Course PDF`: importación local vs subida editorial con clave admin) y **D2** (`pnpm build` + Playwright E2E vs regla "no build"); contrato de IDs de enlace para T-E2E-02. Ver `odd/tasks/frontend-block2.md`. |
| `2026-12-16 13:00` | Agente 2 (Claude Code, coordinador) | **Bloque 1 cierre de datos y runtime:** mojibake SciFact de origen (idéntico en BEIR y AllenAI) → overlay auditado `scifact_repairs.json` repara 6/8 al cargar, 2 irrecuperables como `xfail` estricto + test que fija el residuo (`1683090`); datasets de evaluación y Feature Store commiteados con atribución `data/README.md` (`e4ae880`); auditoría de licencias vía APIs CrossRef/LA Referencia → 14 docs sin licencia CC retirados, corpus semilla 116 docs (`LICENSE_AUDIT.json`, `8a119f0`); fix del re-sellado del manifest (`5a5bbc9`); backend vuelto a **Python 3.11** según `docs/16:20` (numpy 2.4.6 / scipy 1.17.1 / scikit-learn 1.9.1 como rangos, resto `==inventario`), métricas idénticas; suite `378 passed, 1 xfailed`. Sin ediciones normativas. | Push/PR de `feat/backend-block1` (el usuario decidió no subir todavía); `docker build` sin verificar. Fila 5 ya cubierta (15 casos); FP de Isolation Forest: variación de muestreo del protocolo, documentada en `docs/04`. |
| `2026-12-15 23:30` | Agente 2 (Claude Code, coordinador) | **Bloque 1 T9–T10:** modelo de rutas guiadas (`app/ml/route.py` + `GET /api/route/suggest`, commit `a03aac5`) reproduce el anexo exacto (split 35406/7535/7549, top-5 4854/7549); Silhouette Wikispeedia k=20 = **0.9573 recuperado** (vectores de categorías + K-Means del anexo). `ml_pipelines/` (feature store, CT, lotes simulados) + `backend/Dockerfile` + `.dockerignore`: CT limpio 4854→4921 (166/99, +0.89 pp) → `WAIT`; envenenado → `REJECT`. Suite 368 passed, 1 xfailed (mojibake SciFact). | Commit T10 (pendiente de confirmación) → T11 scorecard; `docker build` sin verificar; corrección de `docs/07:14`, `docs/16:61` y `docs/04:197` pendiente de aprobación. |
| `2026-12-15 21:55` | Agente 2 (Claude Code, coordinador) | **Bloque 1, T1–T6** en `feat/backend-block1` (sin push): scaffold `uv` Python 3.12 (`numpy 2.5.5` exige ≥3.12, contradice Python 3.11 de `docs/16`), Feature Store + calidad de datos, ranking híbrido (SciFact NDCG@5 `0.652`), NMF/SVD/clustering, Isolation Forest, Q-Learning, gate Champion–Challenger + registro + rollback, 7 conectores. `uv run pytest`: 198 passed, 2 xfailed (SciFact mojibake 5 docs; Wikispeedia k=20 Silhouette `0.2405` < `0.90`). GPT-6.2 sin cuota → subagentes Claude Sonnet. Detalle y decisiones abiertas: `odd/tasks/backend-block1.md`. | T7 adaptador SQLite del registro/DB → T8 API FastAPI + seguridad → T9 route model → T10 `ml_pipelines/` + `Dockerfile`. Decisiones de usuario pendientes: mojibake SciFact, criterio k=20, fallback ALICIA, traducciones ES, Python 3.12 en `docs/16`, commit de `data/`. |
