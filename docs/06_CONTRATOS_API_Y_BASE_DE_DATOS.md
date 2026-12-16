# 06 — Contratos de API, Esquema PostgreSQL, IndexedDB y Pipelines YAML

> **Propósito:** Especificación exacta de implementación para eliminar ambigüedades entre Backend (FastAPI), Base de Datos (Supabase PostgreSQL), Cliente Offline (PWA IndexedDB) y GitHub Actions.

---

## 1. Esquema Relacional PostgreSQL / Supabase (DDL)

Compatible 100% con **Supabase PostgreSQL** en producción y adaptable a **SQLite** en pruebas locales de CI.

```sql
-- 1. Registro inmutable de versiones de modelos (Model Registry)
CREATE TABLE model_releases (
    release_id          TEXT PRIMARY KEY,              -- ej. 'v1.0.0', 'v1.1.0-cand'
    parent_release_id   TEXT REFERENCES model_releases(release_id),
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    status              TEXT NOT NULL CHECK (status IN ('candidate', 'waiting', 'rejected', 'pilot', 'active', 'archived', 'rolled_back')),
    catalog_version     TEXT NOT NULL,
    feature_store_sha   TEXT NOT NULL,
    artifact_sha256     TEXT NOT NULL,
    min_client_version  TEXT NOT NULL,
    hyperparameters     JSONB NOT NULL,
    metrics             JSONB NOT NULL,                -- top5, ci95_lo, ci95_hi, worst_seg, rl_utility, iso_auc
    gate_decision       TEXT NOT NULL,                 -- BLOCK | WAIT | REJECT | PROPOSE_PILOT | PROMOTE
    decision_reason     TEXT NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    promoted_at         TIMESTAMPTZ
);

-- 2. Decisiones inmutables de recomendación (una por planificación confirmada)
CREATE TABLE decisions (
    decision_id         UUID PRIMARY KEY,
    session_token       TEXT NOT NULL,                 -- seudónimo efímero sin PII
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    client_version      TEXT NOT NULL,
    release_id          TEXT NOT NULL REFERENCES model_releases(release_id),
    catalog_version     TEXT NOT NULL,
    mode                TEXT NOT NULL CHECK (mode IN ('free_search', 'guided_route')),
    budget_bytes        BIGINT NOT NULL,
    essential_doc_ids   JSONB NOT NULL,                -- lista fija antes de predecir
    recommended_doc_ids JSONB NOT NULL,                -- lista original del modelo (sin ediciones manuales)
    strategy            TEXT NOT NULL CHECK (strategy IN ('q_learning', 'greedy', 'wikispeedia_hybrid')),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Paquetes confirmados por el estudiante (diferencia recomendado vs descargado)
CREATE TABLE packs (
    pack_id             UUID PRIMARY KEY,
    decision_id         UUID NOT NULL REFERENCES decisions(decision_id),
    final_doc_ids       JSONB NOT NULL,
    manual_pins         JSONB NOT NULL DEFAULT '[]',
    manual_removals     JSONB NOT NULL DEFAULT '[]',
    total_bytes         BIGINT NOT NULL,
    manifest_sha256     TEXT NOT NULL,
    integrity_verified  BOOLEAN NOT NULL DEFAULT FALSE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Telemetría opt-in con idempotencia estricta (bloquea duplicados en ingesta)
CREATE TABLE telemetry_events (
    event_id            UUID PRIMARY KEY,              -- UNIQUE impide duplicación entre reintentos
    decision_id         UUID NOT NULL REFERENCES decisions(decision_id),
    local_seq           INTEGER NOT NULL,
    event_type          TEXT NOT NULL CHECK (event_type IN ('open_attempt', 'pending_add', 'pack_verified', 'sync_retry')),
    doc_id              TEXT NOT NULL,
    interaction_origin  TEXT NOT NULL CHECK (interaction_origin IN ('article_link', 'suggested_list', 'search_local', 'pending_queue')),
    is_online           BOOLEAN NOT NULL,
    outcome             TEXT NOT NULL CHECK (outcome IN ('opened_local', 'opened_network', 'missing_offline', 'integrity_error')),
    consent_version     TEXT NOT NULL,
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    quarantine_status   TEXT NOT NULL DEFAULT 'accepted' CHECK (quarantine_status IN ('accepted', 'excluded_rule', 'quarantined_iforest')),
    exclusion_reason    TEXT,
    received_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_events_decision_seq ON telemetry_events (decision_id, local_seq);
CREATE INDEX idx_events_env_status ON telemetry_events (environment, quarantine_status, received_at);

-- 5. Lotes de validación y entrenamiento continuo (CT)
CREATE TABLE telemetry_batches (
    batch_id            UUID PRIMARY KEY,
    environment         TEXT NOT NULL,
    window_start        TIMESTAMPTZ NOT NULL,
    window_end          TIMESTAMPTZ NOT NULL,
    received_count      INTEGER NOT NULL,
    accepted_count      INTEGER NOT NULL,
    duplicate_count     INTEGER NOT NULL,
    rule_excluded_count INTEGER NOT NULL,
    iforest_quarantined INTEGER NOT NULL,
    snapshot_sha256     TEXT NOT NULL,
    candidate_release   TEXT REFERENCES model_releases(release_id),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. Bitácora auditable de acciones administrativas (promoción / rollback)
CREATE TABLE admin_audit_log (
    audit_id            BIGSERIAL PRIMARY KEY,
    actor               TEXT NOT NULL,
    action              TEXT NOT NULL CHECK (action IN ('trigger_ct', 'propose_pilot', 'promote', 'rollback', 'inject_test_batch')),
    from_release_id     TEXT,
    to_release_id       TEXT,
    reason              TEXT NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 2. Contratos de API REST (FastAPI)

| Método | Ruta | Uso | Entrada clave | Salida clave |
|---|---|---|---|---|
| `GET` | `/api/health` | Healthcheck / precalentamiento Render | — | `{ status, app_version, active_release, catalog_version, db_ok, connectors_mode }` |
| `POST` | `/api/search` | Búsqueda académica multi-fuente + clustering + mapa 2D | `{ query, languages: ["en","es"], sources: [...], max_results: 24 }` | `{ query_id, source_mode: "live"\|"cached_fallback", docs: [...], nmf_topics: [...], clusters: [...], hierarchy_tree: {...}, pca_2d: [...] }` |
| `POST` | `/api/pack/plan` | Planifica paquete óptimo con **Q-Learning** + comparativa **Greedy** | `{ query_id, docs, budget_bytes, study_minutes, pinned_ids, removed_ids }` | `{ decision_id, release_id, rl_pack: {...}, greedy_baseline: {...}, metrics_comparison: { rl_utility, greedy_utility, topics_cov, sources_cov, bytes_saved } }` |
| `POST` | `/api/pack/download` | Empaqueta contenido completo limpio + hashes SHA-256 por archivo | `{ decision_id, doc_ids, include_arxiv_html: true }` | `{ pack_id, manifest_sha256, total_bytes, files: [{ doc_id, title, source, lang, content_md, links, sha256, bytes, attribution_url }] }` |
| `POST` | `/api/ingest/pdf` | Extrae texto de un PDF del estudiante (≤ 10 MB) | `multipart/form-data` (`file`) | `{ doc_id, title, word_count, bytes, preview, sha256 }` |
| `GET` | `/api/route/suggest` | Modo ruta guiada `Start → Goal` (Wikispeedia / Clickstream) | `?start=Peru&goal=Lake_Titicaca&k=5` | `{ decision_id, release_id, essentials, suggestions: [{ id, reason, score_norm, bytes }] }` |
| `POST` | `/api/telemetry/sync` | Sincronización idempotente de eventos opt-in | `{ consent_version, environment, events: [...] }` | `{ results: [{ event_id, status: "accepted"\|"already_received"\|"rejected_permanent"\|"quarantined", reason }] }` |
| `GET` | `/api/manifest/latest` | Consulta de versión activa para actualización segura sin cortar lectura | `?client_version=1.0.0&env=prod` | `{ release_id, parent_release_id, catalog_version, artifact_sha256, compatible }` |
| `GET` | `/api/admin/overview` | Panel TI (protegido por Bearer Token / Admin Key en servidor) | Header `X-Admin-Key` | `{ active_release, candidate_release, rollback_target, batches, releases, quarantine_stats, pipelines }` |
| `POST` | `/api/admin/ct/run` | Ejecuta ciclo CT con lote limpio o lote envenenado controlado | `{ mode: "clean_batch"\|"poisoned_batch" }` | `{ batch_summary, iforest_report, champion_vs_challenger, gate_decision, new_release_id }` |
| `POST` | `/api/admin/rollback` | Restaura puntero de producción a versión previa verificada | `{ target_release_id, reason }` | `{ previous_active, new_active, audit_id }` |

---

## 3. Almacenamiento Offline en el Cliente PWA (IndexedDB + Cache Storage)

### 3.1 Object Stores en IndexedDB (`offgrid_db_v1`)
1. `packs`: `{ pack_id, title, query, release_id, status: "preparing"|"partial"|"ready", total_bytes, manifest_sha256, created_at, doc_ids[] }`
2. `documents`: `{ doc_id, title, source, lang, content_md, links[], bytes, sha256, attribution_url, saved_at }`
3. `notes`: `{ note_id, doc_id, body, updated_at }` *(100% local, jamás sincronizado al servidor)*
4. `pending_queue`: `{ doc_id, title, source_doc_id, requested_at, estimated_bytes, status: "pending"|"downloaded" }`
5. `telemetry_outbox`: `{ event_id, payload, attempts, next_retry_at, created_at }` *(vacío y desactivado por defecto; purga automática si se revoca permiso o tras 7 días)*
6. `app_state`: `{ active_local_release, previous_local_release, consent_enabled, consent_version }`

### 3.2 Protocolo atómico de descarga y verificación offline
1. Verificar cuota con `navigator.storage.estimate()`; si `required_bytes > (quota - usage) * 0.85`, abortar con mensaje claro sin corromper paquetes previos.
2. Descargar a estado `preparing`; calcular `crypto.subtle.digest('SHA-256', bytes)` para cada archivo y comparar con `sha256` del manifiesto.
3. Solo si **100% de archivos y hashes coinciden**, marcar `status = "ready"` en una transacción atómica de IndexedDB. Si se corta Internet a mitad de camino, el paquete anterior sigue intacto.

---

## 4. Especificación de los 4 Workflows de GitHub Actions

1. **`.github/workflows/ci.yml`** (*on: `push`, `pull_request`*):
   - Job `backend-tests`: `uv sync` → `ruff check` → `pytest backend/tests` (incluye test de filtros de telemetría, test de Isolation Forest sobre lote envenenado, test de puerta Champion–Challenger y test de convergencia de Q-Learning).
   - Job `frontend-and-offline-e2e`: `npm ci` → `npm run build` (genera Service Worker PWA) → `npx playwright test` (descarga paquete, ejecuta `context.setOffline(true)`, recarga página, abre artículo guardado y verifica registro de enlace ausente en `Pending`).
2. **`.github/workflows/cd.yml`** (*on: `push` to `main` tras CI verde*):
   - Despliega `frontend/` a **Cloudflare Pages** (`cloudflare/wrangler-action`), dispara deploy hook de **Render** para `backend/`, espera `/api/health == 200` y valida que `app_version` y `active_release` coincidan.
3. **`.github/workflows/ct_retrain.yml`** (*on: `workflow_dispatch` con input `batch_type: clean | poisoned` o `schedule` semanal*):
   - Ejecuta `ml_pipelines/build_feature_store.py` → `ml_pipelines/train_candidate.py` → guarda reporte JSON como *artifact* de GitHub Actions y registra resultado (promoción, espera o rechazo) en el Model Registry.
4. **`.github/workflows/monitoring.yml`** (*on: `schedule` cada 6 horas + `workflow_dispatch`*):
   - Verifica `GET /api/health`, mide latencia P95, comprueba que los conectores base respondan o activen fallback limpio y alerta si un servicio cae.
