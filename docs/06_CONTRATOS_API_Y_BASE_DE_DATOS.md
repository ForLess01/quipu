# 06 — Contratos de API, Esquema PostgreSQL, IndexedDB y Pipelines YAML

> **Propósito:** Especificación exacta de implementación para eliminar ambigüedades entre Backend (FastAPI), Base de Datos (Supabase PostgreSQL), Cliente Offline (PWA IndexedDB) y GitHub Actions.
> **Decisión:** El texto libre y su ranking nunca salen del dispositivo. La búsqueda federada empieza únicamente al elegir un tema del catálogo cerrado; la planificación y descarga resuelven referencias del catálogo, no contenido enviado por el estudiante.

---

## 1. Esquema Relacional PostgreSQL / Supabase (DDL)

Compatible 100% con **Supabase PostgreSQL** en producción y adaptable a **SQLite** en pruebas locales de CI.

```sql
-- 1. Registro de versiones: artefactos y evidencia inmutables; estado de rollout mutable
CREATE TABLE model_releases (
    release_id          TEXT NOT NULL,                 -- ej. 'v1.0.0', 'v1.1.0-cand'
    parent_release_id   TEXT,
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    status              TEXT NOT NULL CHECK (status IN ('candidate', 'waiting', 'rejected', 'pilot', 'active', 'archived', 'rolled_back')),
    catalog_version     TEXT NOT NULL,
    feature_store_sha   TEXT NOT NULL,
    artifact_sha256     TEXT NOT NULL,
    min_client_version  TEXT NOT NULL,
    hyperparameters     JSONB NOT NULL,
    metrics             JSONB NOT NULL,                -- top5, ci95_lo, ci95_hi, worst_seg, rl_utility, iso_auc
    gate_decision       TEXT NOT NULL CHECK (gate_decision IN ('BLOCK', 'WAIT', 'REJECT', 'PROPOSE_PILOT', 'PROMOTE')),
    decision_reason     TEXT NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    promoted_at         TIMESTAMPTZ,
    PRIMARY KEY (environment, release_id),
    FOREIGN KEY (environment, parent_release_id) REFERENCES model_releases (environment, release_id)
);
-- La única fila active de cada entorno es su puntero de servicio.
CREATE UNIQUE INDEX uq_model_active ON model_releases (environment) WHERE status = 'active';

-- 2. Decisiones inmutables de recomendación (una por planificación confirmada)
CREATE TABLE decisions (
    decision_id         UUID NOT NULL,
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    client_version      TEXT NOT NULL,
    release_id          TEXT NOT NULL,
    catalog_version     TEXT NOT NULL,
    mode                TEXT NOT NULL CHECK (mode IN ('topic_search', 'guided_route')),
    budget_bytes        BIGINT NOT NULL CHECK (budget_bytes BETWEEN 1 AND 25000000),
    essential_doc_ids   JSONB NOT NULL,                -- lista fija antes de predecir
    recommended_doc_ids JSONB NOT NULL,                -- lista original del modelo (sin ediciones manuales)
    strategy            TEXT NOT NULL CHECK (strategy IN ('q_learning', 'greedy', 'wikispeedia_hybrid')),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (environment, decision_id),
    FOREIGN KEY (environment, release_id) REFERENCES model_releases (environment, release_id)
);

-- 3. Paquetes confirmados por el estudiante (diferencia recomendado vs descargado)
CREATE TABLE packs (
    pack_id             UUID NOT NULL,
    decision_id         UUID NOT NULL,
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    final_doc_ids       JSONB NOT NULL,
    manual_pins         JSONB NOT NULL DEFAULT '[]',
    manual_removals     JSONB NOT NULL DEFAULT '[]',
    total_bytes         BIGINT NOT NULL CHECK (total_bytes BETWEEN 0 AND 25000000),
    manifest_sha256     TEXT NOT NULL,
    integrity_verified  BOOLEAN NOT NULL DEFAULT FALSE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (environment, pack_id),
    FOREIGN KEY (environment, decision_id) REFERENCES decisions (environment, decision_id)
);

-- 4. Lotes de ingesta y entrenamiento continuo (CT), con contadores previos a dedup
CREATE TABLE telemetry_batches (
    batch_id            UUID NOT NULL,
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    window_start        TIMESTAMPTZ NOT NULL,
    window_end          TIMESTAMPTZ NOT NULL CHECK (window_end > window_start),
    received_count      BIGINT NOT NULL DEFAULT 0 CHECK (received_count >= 0),
    accepted_count      BIGINT NOT NULL DEFAULT 0 CHECK (accepted_count >= 0),
    duplicate_count     BIGINT NOT NULL DEFAULT 0 CHECK (duplicate_count >= 0),
    rule_excluded_count BIGINT NOT NULL DEFAULT 0 CHECK (rule_excluded_count >= 0),
    iforest_quarantined BIGINT NOT NULL DEFAULT 0 CHECK (iforest_quarantined >= 0),
    snapshot_sha256     TEXT,
    candidate_release   TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (environment, batch_id),
    UNIQUE (environment, window_start),
    FOREIGN KEY (environment, candidate_release) REFERENCES model_releases (environment, release_id),
    CHECK (snapshot_sha256 IS NULL OR
        received_count = accepted_count + duplicate_count + rule_excluded_count + iforest_quarantined)
);

-- 5. Telemetría opt-in: un evento por ID y por posición de sesión en cada entorno
CREATE TABLE telemetry_events (
    event_id            UUID NOT NULL,
    decision_id         UUID NOT NULL,
    batch_id            UUID NOT NULL,
    session_token       UUID NOT NULL,                 -- aleatorio por sesión, no credencial
    local_seq           BIGINT NOT NULL CHECK (local_seq >= 1),
    elapsed_ms          BIGINT NOT NULL CHECK (elapsed_ms >= 0),
    event_type          TEXT NOT NULL CHECK (event_type IN ('open_attempt', 'pending_add', 'pack_verified', 'sync_retry')),
    doc_id              TEXT NOT NULL,
    interaction_origin  TEXT NOT NULL CHECK (interaction_origin IN ('article_link', 'suggested_list', 'search_local', 'pending_queue')),
    is_online           BOOLEAN NOT NULL,
    outcome             TEXT NOT NULL CHECK (outcome IN ('opened_local', 'opened_network', 'missing_offline', 'integrity_error')),
    consent_version     TEXT NOT NULL,
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    quarantine_status   TEXT NOT NULL DEFAULT 'pending' CHECK (quarantine_status IN ('pending', 'accepted', 'excluded_rule', 'quarantined_iforest')),
    exclusion_reason    TEXT,
    received_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (environment, event_id),
    UNIQUE (environment, session_token, local_seq),
    FOREIGN KEY (environment, decision_id) REFERENCES decisions (environment, decision_id),
    FOREIGN KEY (environment, batch_id) REFERENCES telemetry_batches (environment, batch_id)
);
CREATE INDEX idx_events_decision ON telemetry_events (environment, decision_id);
CREATE INDEX idx_events_batch_status ON telemetry_events (environment, batch_id, quarantine_status);

-- 6. Bitácora auditable de acciones administrativas (promoción / rollback)
CREATE TABLE admin_audit_log (
    audit_id            BIGSERIAL PRIMARY KEY,
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    actor               TEXT NOT NULL,
    action              TEXT NOT NULL CHECK (action IN ('trigger_ct', 'propose_pilot', 'activate_pilot', 'promote', 'rollback', 'inject_test_batch')),
    from_release_id     TEXT,
    to_release_id       TEXT,
    reason              TEXT NOT NULL,
    evidence_sha256     TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    FOREIGN KEY (environment, from_release_id) REFERENCES model_releases (environment, release_id),
    FOREIGN KEY (environment, to_release_id) REFERENCES model_releases (environment, release_id)
);
```

### 1.1 ACL y puntero activo

- **Entorno confiable:** el despliegue fija `demo`, `pilot` o `prod`; la autorización de la operación se resuelve antes de leer o escribir. Un `env` de la petición solo puede confirmar ese ámbito, jamás seleccionarlo por sí mismo. Estudiante: catálogo y operaciones propias; editor autenticado: ingesta editorial; operadores y CI/CT: permisos explícitos por operación y entorno. `X-Admin-Key` es propia del entorno y se resuelve a un actor y permisos; no se expone a clientes públicos. Los IDs ajenos o inexistentes no se distinguen en la respuesta.
- **Aislamiento de extremo a extremo:** predicado de entorno y autorización del recurso en todas las lecturas y escrituras, incluidos health, manifest, cachés, snapshots, outbox, descargas, artefactos, lotes, métricas, auditoría y rollback. En Supabase: acceso directo del navegador a estas tablas denegado; RLS con `USING` y `WITH CHECK` por entorno, roles de aplicación/worker sin `BYPASSRLS` ni propiedad de tablas y privilegios mínimos por operación. Las claves foráneas compuestas impiden referencias cruzadas. Los lotes sintéticos/envenenados se admiten solo en `demo`, nunca como evidencia de `pilot` ni `prod`.
- **Un solo activo:** la fila `active` es la fuente de verdad por entorno. Bootstrap crea el primer activo antes de servir tráfico; sin activo, se falla cerrado. Activación, promoción y rollback bloquean la fila activa del entorno, comparan `expected_active_release`, validan permisos y destino, cambian estados y escriben auditoría en **una transacción**. Con conflicto se devuelve `409`, sin cambios parciales. El paso entre entornos copia solo el artefacto verificado y la atestación de gate por digest a un registro del destino; no copia sesiones, lotes, datos ni punteros. Cada acción exitosa registra actor, entorno, origen, destino, motivo, fecha y digest de evidencia.

---

## 2. Contratos de API REST (FastAPI)

| Método | Ruta | Uso | Entrada clave | Salida clave |
|---|---|---|---|---|
| `GET` | `/api/health` | Estado operativo de Azure Container Apps | — | `{ status, app_version, active_release, catalog_version, db_ok, connectors_mode }` |
| `POST` | `/api/search` | Recupera y ordena resultados del **tema curado**, no de la consulta libre | `{ topic_id, languages: ["en","es"], sources: ["wikipedia","arxiv"], max_results: 24 }` | `{ topic_id, source_mode: "live"\|"partial_fallback"\|"cached_fallback", source_status: [...], docs: [...], nmf_topics: [...], clusters: [...], hierarchy_tree: {...}, svd_2d: [...] }` |
| `POST` | `/api/pack/plan` | Planifica con **Q-Learning** y compara con **Greedy** | `{ doc_ids, budget_bytes, study_minutes, pinned_ids, removed_ids }` | `{ decision_id, release_id, rl_pack: {...}, greedy_baseline: {...}, metrics_comparison: { rl_utility, greedy_utility, topics_cov, sources_cov, bytes_saved } }` |
| `POST` | `/api/pack/download` | Empaqueta contenido completo limpio + hashes SHA-256 por archivo | `{ decision_id, doc_ids, include_arxiv_html: true }` | `{ pack_id, manifest_sha256, total_bytes, files: [{ doc_id, title, source, lang, content_md, links, sha256, bytes, attribution_url }] }` |
| `POST` | `/api/ingest/pdf` | Ingesta explícita de material editorial autorizado (≤ 10 MB); no recibe PDFs privados de estudiantes | `multipart/form-data` (`file`), ACL editorial | `{ doc_id, title, word_count, bytes, preview, sha256 }` |
| `GET` | `/api/route/suggest` | Ruta guiada con IDs del catálogo de navegación (Wikispeedia / Clickstream) | `?start=Peru&goal=Lake_Titicaca&k=5` | `{ decision_id, release_id, essentials, suggestions: [{ id, reason, score_norm, bytes }] }` |
| `POST` | `/api/telemetry/sync` | Sincronización idempotente de eventos opt-in, hasta 500 por petición | `{ consent_version, events: [...] }` | `{ results: [{ event_id, status: "accepted"\|"already_received"\|"rejected_permanent"\|"quarantined", reason }] }` |
| `GET` | `/api/manifest/latest` | Consulta de versión activa para actualización segura sin cortar lectura | `?client_version=1.0.0&env=prod` | `{ release_id, parent_release_id, catalog_version, artifact_sha256, compatible }` |
| `GET` | `/api/admin/overview` | Panel TI del entorno autorizado | Header `X-Admin-Key` | `{ active_release, candidate_release, rollback_target, batches, releases, quarantine_stats, pipelines }` |
| `POST` | `/api/admin/ct/run` | Ejecuta CT; `poisoned_batch` solo en `demo` | `{ mode: "clean_batch"\|"poisoned_batch" }` | `{ batch_summary, iforest_report, champion_vs_challenger, gate_decision, new_release_id }` |
| `POST` | `/api/admin/rollout` | Activa un candidato en `pilot` o promueve en `prod`, según ACL y evidencia | `{ target_release_id, expected_active_release, reason }` | `{ previous_active, new_active, audit_id }` |
| `POST` | `/api/admin/rollback` | Restaura una versión previa verificada del mismo entorno | `{ target_release_id, expected_active_release, reason }` | `{ previous_active, new_active, audit_id }` |

### 2.1 Validación y degradación de búsqueda y paquetes

- **Búsqueda federada:** los únicos campos son `topic_id`, `languages`, `sources` y `max_results`, todos requeridos. `topic_id` acepta exactamente `automation_peru`, `lake_titicaca_water`, `quinoa_frost_altiplano`, `solar_andes`, `offline_ml_education`. `languages` es una lista no vacía y sin repetidos de `en`/`es`; `sources`, de `wikipedia`, `wikibooks`, `arxiv`, `alicia`, `la_referencia`, `doaj`, `crossref`; `max_results` es un entero entre 1 y 40. Un campo extra o valor fuera del dominio devuelve `422` sin repetir la entrada ni invocar conectores. La PWA no envía texto libre, tokens o hashes de la consulta, vectores ni ranking local, ni los usa para inferir el tema enviado. El servidor deriva términos EN/ES por conector solo del catálogo `topic_id`; la caché usa entorno, versión de catálogo y los cuatro campos validados, nunca derivados de texto libre.
- **Fallos por fuente:** `source_status` informa `{ source, status: "live"|"ttl_cache"|"snapshot"|"unavailable" }` para cada fuente pedida. Con resultados útiles vivos o de caché TTL y sin degradación, `source_mode = "live"`; si coexisten con fuentes en snapshot o no disponibles, `partial_fallback`. Si solo hay resultados de snapshot, `cached_fallback`. Una fuente que responde sin coincidencias no se considera caída; si todas las fuentes utilizables responden sin coincidencias y no hay fallos, se devuelve `200` con `docs: []`. Ante fallos sin resultados vivos, TTL ni snapshot, `503`; la PWA mantiene la búsqueda local. Nunca se sustituyen tema, idioma ni fuentes de la selección.
- **Paquetes:** `doc_ids`, `pinned_ids` y `removed_ids` son conjuntos de IDs canónicos serializados en orden estable por ID, no por relevancia local. Pins y descartes son disjuntos y están dentro de `doc_ids`. No se aceptan objetos `docs`, textos, notas, puntuaciones ni IDs de PDFs privados. El servidor valida pertenencia al conjunto elegible del entorno, resuelve metadatos y tamaño desde fuentes propias y vincula la decisión con release/catálogo. El ID de decisión es opaco, no enumerable y funciona como capacidad para las operaciones del estudiante sobre esa decisión; no se registra en logs. `download` acepta solo IDs elegibles para esa decisión. `1 ≤ budget_bytes ≤ 25 000 000` y `total_bytes ≤ budget_bytes` sobre los archivos finales, incluyendo HTML opcional; aplicar también cualquier tope configurado menor. Si los esenciales no caben o el tamaño real excede el límite, `413` sin confirmar paquete ni alterar descargas anteriores.

### 2.2 Telemetría: reloj local, deduplicación y CT

- **Opt-in (`OFF`):** sin consentimiento vigente no se crea sesión de telemetría, no se escriben eventos en outbox ni se envían; revocar detiene el envío y purga pendientes. Cada evento contiene `event_id`, `decision_id`, `session_token`, `local_seq`, `elapsed_ms`, `event_type`, `doc_id`, `interaction_origin`, `is_online`, `outcome`. `session_token` es un UUID aleatorio nuevo por sesión, no una identidad de usuario ni autorización; el outbox conserva la sesión y evento originales tras la desconexión, recarga y reintento. No se recogen notas, texto libre, GPS, IP ni hora de pared del dispositivo en payloads, logs o datos de entrenamiento.
- **Orden:** al capturar un evento, `elapsed_ms` es el tiempo relativo no decreciente desde el inicio de esa sesión medido con reloj monotónico local; `local_seq` crece estrictamente dentro de la sesión y desempata. Si se pierde el origen monotónico, se inicia otra sesión, sin renumerar la cola. Procesar por `local_seq` dentro de cada sesión y validar que `elapsed_ms` no retrocede aunque los lotes lleguen desordenados. `received_at` lo fija el servidor al recibir por primera vez y solo sirve para recepción y ventanas de ingesta, nunca para ordenar interacciones ni calcular permanencia.
- **Contabilidad:** tras validar ámbito, esquema y consentimiento, contar cada intento de evento en `received_count` **antes** de deduplicar, incluidos reintentos en la misma petición. En la misma transacción asignar el intento a la ventana de recepción y resolver los dos índices únicos; incrementar `duplicate_count` ante colisión, sin insertar otra fila ni actualizar la original. Una repetición idéntica devuelve `already_received`; una colisión con datos distintos se rechaza permanentemente. Al cerrar la ventana, registrar las exclusiones por reglas y la cuarentena; el snapshot contiene solo eventos únicos `accepted`. `accepted` en la respuesta de sync confirma recepción, no admisión al entrenamiento. CT usa snapshots cerrados y no usa el volumen anterior a deduplicación como evidencia estadística de decisiones válidas.

### 2.3 Salud, manifest y promoción

- **Salud:** `status` es `ok` o `unavailable`; `db_ok` refleja acceso a la base, `app_version` es la versión del servicio y `connectors_mode` el estado operativo agregado (`live`, `degraded` o `snapshot`), no el `source_mode` de un resultado. `200` exige DB accesible y un activo servible; de lo contrario `503`. `active_release` y `catalog_version` proceden de esa misma fila activa, o son `null` si no se pudo resolver.
- **Manifest del modelo:** `release_id`, `parent_release_id`, `catalog_version` y `artifact_sha256` proceden de la misma fila activa del entorno; `compatible` compara `client_version` con `min_client_version`. No informa `db_ok` ni `app_version`. Sin activo servible devuelve `503`; con `compatible: false` la PWA conserva lo local. Para un mismo puntero estable, `health.active_release == manifest.release_id` y ambos `catalog_version` coinciden. `manifest_sha256` de descarga es del paquete, no del modelo.
- **Piloto sano:** la ventana de observación, duración y sondas se fijan y auditan antes de activar el candidato en `pilot`. Para cerrar sano, la ventana debe estar completa sin huecos de evidencia, con todas las sondas de salud `200`/`db_ok: true`, health y manifest del candidato consistentes, descarga/lectura offline verificadas con 100% SHA-256, y cero incidentes bloqueantes de aislamiento, integridad o disponibilidad. Evidencia insuficiente o fallo impiden promover y dejan intacto `prod`.
- **Promoción:** `PROPOSE_PILOT` exige los ocho filtros de [la estrategia de pruebas](17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md); no cambia `prod`. `PROMOTE` requiere además piloto sano, mismo `artifact_sha256` y `catalog_version`, y que el Champion de `prod` siga siendo la base evaluada. Un actor autorizado ejecuta el cambio transaccional y auditado de §1.1; `BLOCK`, `WAIT` o `REJECT` nunca cambian el puntero productivo.

**Casos mínimos de aceptación:** `query` extra → `422` y cero llamadas externas; una fuente falla con otra útil → `200 partial_fallback`; reintento idéntico → dos intentos, un duplicado y como máximo un evento entrenable; ID de otro entorno → ningún acceso; paquete por encima del presupuesto → `413` y paquete anterior intacto; piloto incompleto → activo de `prod` sin cambios.

---

## 3. Almacenamiento Offline en el Cliente PWA (IndexedDB + Cache Storage)

### 3.1 Object Stores en IndexedDB (`offgrid_db_v1`)
1. `packs`: `{ pack_id, title, release_id, status: "preparing"|"partial"|"ready", total_bytes, manifest_sha256, created_at, doc_ids[] }`
2. `documents`: `{ doc_id, title, source, lang, content_md, links[], bytes, sha256, attribution_url, saved_at }`
3. `notes`: `{ note_id, doc_id, body, updated_at }` *(100% local, jamás sincronizado al servidor)*
4. `pending_queue`: `{ kind, item_id, requested_at, estimated_bytes, status }`, deduplicada por `(kind, item_id)` en cada entorno. `kind: "doc"` conserva un ID de enlace del catálogo; `kind: "topic"` conserva un `topic_id` elegido explícitamente y los filtros validados de búsqueda. Estados `pending`, `results_ready` (tema recuperado) y `downloaded` (documento verificado); el texto libre no se encola para red.
5. `telemetry_outbox`: `{ event_id, payload, attempts, next_retry_at, created_at }` *(vacío y desactivado por defecto; purga automática si se revoca permiso o tras 7 días).*
6. `app_state`: `{ active_local_release, previous_local_release, consent_enabled, consent_version }`

### 3.2 Protocolo atómico de descarga y verificación offline
1. Verificar tope, presupuesto y cuota con `navigator.storage.estimate()`; si `required_bytes > (quota - usage) * 0.85`, abortar con mensaje claro sin corromper paquetes previos.
2. Descargar a estado `preparing`; calcular `crypto.subtle.digest('SHA-256', bytes)` para cada archivo y comparar con `sha256` del manifiesto.
3. Solo si **100% de archivos y hashes coinciden**, marcar `status = "ready"` en una transacción atómica de IndexedDB. Si se corta Internet a mitad de camino, el paquete anterior sigue intacto.
4. Al recuperar conexión, una acción explícita resuelve `Pending`: `doc` se planifica y descarga por ID; `topic` carga resultados de catálogo, para que el estudiante elija qué guardar. Solo se marca `downloaded` tras verificar el archivo. Los fallos o el exceso de cuota/tamaño mantienen la entrada pendiente. El envío opt-in de telemetría es independiente.

Separar los datos locales por entorno (origen o namespace validado), incluidos caché, punteros locales, `Pending` y outbox. No reenviar una cola al cambiar de entorno.

---

## 4. Especificación de los 4 Workflows de GitHub Actions

1. **`.github/workflows/ci.yml`** (*on: `push`, `pull_request`*):
   - Job `backend-tests`, desde `backend/`: `uv sync --frozen` → `uv run ruff check .` → `uv run pytest tests` (ejecuta Capas 1–4 de `docs/17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md`: calidad de datos, BEIR/SciFact + NanoSCIDOCS + MESSIRVE/pe, Isolation Forest en sesiones reales, Champion–Challenger, Q-Learning, rate limits, seguridad y privacidad).
   - Job `frontend-and-offline-e2e`, desde `frontend/`: `pnpm install --frozen-lockfile` → `pnpm tsc --noEmit` → `pnpm build` (genera Service Worker PWA) → `pnpm exec playwright test` (descarga paquete, ejecuta `context.setOffline(true)`, recarga página, abre artículo guardado, verifica `Pending` y detección de corrupción de 1 byte por SHA-256).
2. **`.github/workflows/cd.yml`** (*on: `push` to `main` tras CI verde*):
   - Construye y publica la imagen `linux/amd64` del backend en **`ghcr.io/forless01/quipu-backend`**, actualiza **Azure Container Apps (`Azure for Students`)**, despliega el frontend PWA estático en **Vercel** y comprueba `/api/health` (`200`, `db_ok: true`) más `/api/manifest/latest` (release y catálogo consistentes con el puntero del entorno).
3. **`.github/workflows/ct_retrain.yml`** (*on: `workflow_dispatch` con input `batch_type: clean | poisoned` o `schedule` semanal*):
   - Desde `backend/`, ejecuta `uv run python ../ml_pipelines/build_feature_store.py` → `uv run python ../ml_pipelines/train_candidate.py` → guarda reporte JSON como *artifact* de GitHub Actions y registra veredicto (`BLOCK | WAIT | REJECT | PROPOSE_PILOT | PROMOTE`) en el Model Registry del entorno autorizado.
4. **`.github/workflows/monitoring.yml`** (*on: `schedule` cada 6 horas + `workflow_dispatch`*):
   - Verifica `GET /api/health` en Azure Container Apps y `GET /` en Vercel, mide latencia `< 3,000 ms`, comprueba `db_ok: true` (manteniendo activo el proyecto Supabase `sa-east-1`) y alerta si algún servicio cae.
