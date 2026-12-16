BEGIN;
CREATE SCHEMA quipu;
REVOKE ALL ON SCHEMA quipu FROM PUBLIC;
SET LOCAL search_path TO quipu;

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
COMMIT;
