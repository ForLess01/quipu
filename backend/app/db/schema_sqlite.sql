-- SQLite translation of the PostgreSQL DDL in docs/06_CONTRATOS_API_Y_BASE_DE_DATOS.md (lines 12-129).
-- Type mapping: UUID/TIMESTAMPTZ -> TEXT (ISO-8601), JSONB -> TEXT CHECK (json_valid),
-- BIGSERIAL -> INTEGER PRIMARY KEY AUTOINCREMENT, BOOLEAN -> INTEGER CHECK (0, 1).
-- Constraints, keys, CHECKs and the partial unique index are kept one-to-one.

CREATE TABLE IF NOT EXISTS model_releases (
    release_id          TEXT NOT NULL,
    parent_release_id   TEXT,
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    status              TEXT NOT NULL CHECK (status IN ('candidate', 'waiting', 'rejected', 'pilot', 'active', 'archived', 'rolled_back')),
    catalog_version     TEXT NOT NULL,
    feature_store_sha   TEXT NOT NULL,
    artifact_sha256     TEXT NOT NULL,
    min_client_version  TEXT NOT NULL,
    hyperparameters     TEXT NOT NULL CHECK (json_valid(hyperparameters)),
    metrics             TEXT NOT NULL CHECK (json_valid(metrics)),
    gate_decision       TEXT NOT NULL CHECK (gate_decision IN ('BLOCK', 'WAIT', 'REJECT', 'PROPOSE_PILOT', 'PROMOTE')),
    decision_reason     TEXT NOT NULL,
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    promoted_at         TEXT,
    PRIMARY KEY (environment, release_id),
    FOREIGN KEY (environment, parent_release_id) REFERENCES model_releases (environment, release_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_model_active ON model_releases (environment) WHERE status = 'active';

CREATE TABLE IF NOT EXISTS decisions (
    decision_id         TEXT NOT NULL,
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    client_version      TEXT NOT NULL,
    release_id          TEXT NOT NULL,
    catalog_version     TEXT NOT NULL,
    mode                TEXT NOT NULL CHECK (mode IN ('topic_search', 'guided_route')),
    budget_bytes        INTEGER NOT NULL CHECK (budget_bytes BETWEEN 1 AND 25000000),
    essential_doc_ids   TEXT NOT NULL CHECK (json_valid(essential_doc_ids)),
    recommended_doc_ids TEXT NOT NULL CHECK (json_valid(recommended_doc_ids)),
    strategy            TEXT NOT NULL CHECK (strategy IN ('q_learning', 'greedy', 'wikispeedia_hybrid')),
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (environment, decision_id),
    FOREIGN KEY (environment, release_id) REFERENCES model_releases (environment, release_id)
);

CREATE TABLE IF NOT EXISTS packs (
    pack_id             TEXT NOT NULL,
    decision_id         TEXT NOT NULL,
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    final_doc_ids       TEXT NOT NULL CHECK (json_valid(final_doc_ids)),
    manual_pins         TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(manual_pins)),
    manual_removals     TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(manual_removals)),
    total_bytes         INTEGER NOT NULL CHECK (total_bytes BETWEEN 0 AND 25000000),
    manifest_sha256     TEXT NOT NULL,
    integrity_verified  INTEGER NOT NULL DEFAULT 0 CHECK (integrity_verified IN (0, 1)),
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (environment, pack_id),
    FOREIGN KEY (environment, decision_id) REFERENCES decisions (environment, decision_id)
);

CREATE TABLE IF NOT EXISTS telemetry_batches (
    batch_id            TEXT NOT NULL,
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    window_start        TEXT NOT NULL,
    window_end          TEXT NOT NULL CHECK (window_end > window_start),
    received_count      INTEGER NOT NULL DEFAULT 0 CHECK (received_count >= 0),
    accepted_count      INTEGER NOT NULL DEFAULT 0 CHECK (accepted_count >= 0),
    duplicate_count     INTEGER NOT NULL DEFAULT 0 CHECK (duplicate_count >= 0),
    rule_excluded_count INTEGER NOT NULL DEFAULT 0 CHECK (rule_excluded_count >= 0),
    iforest_quarantined INTEGER NOT NULL DEFAULT 0 CHECK (iforest_quarantined >= 0),
    snapshot_sha256     TEXT,
    candidate_release   TEXT,
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (environment, batch_id),
    UNIQUE (environment, window_start),
    FOREIGN KEY (environment, candidate_release) REFERENCES model_releases (environment, release_id),
    CHECK (snapshot_sha256 IS NULL OR
        received_count = accepted_count + duplicate_count + rule_excluded_count + iforest_quarantined)
);

CREATE TABLE IF NOT EXISTS telemetry_events (
    event_id            TEXT NOT NULL,
    decision_id         TEXT NOT NULL,
    batch_id            TEXT NOT NULL,
    session_token       TEXT NOT NULL,
    local_seq           INTEGER NOT NULL CHECK (local_seq >= 1),
    elapsed_ms          INTEGER NOT NULL CHECK (elapsed_ms >= 0),
    event_type          TEXT NOT NULL CHECK (event_type IN ('open_attempt', 'pending_add', 'pack_verified', 'sync_retry')),
    doc_id              TEXT NOT NULL,
    interaction_origin  TEXT NOT NULL CHECK (interaction_origin IN ('article_link', 'suggested_list', 'search_local', 'pending_queue')),
    is_online           INTEGER NOT NULL CHECK (is_online IN (0, 1)),
    outcome             TEXT NOT NULL CHECK (outcome IN ('opened_local', 'opened_network', 'missing_offline', 'integrity_error')),
    consent_version     TEXT NOT NULL,
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    quarantine_status   TEXT NOT NULL DEFAULT 'pending' CHECK (quarantine_status IN ('pending', 'accepted', 'excluded_rule', 'quarantined_iforest')),
    exclusion_reason    TEXT,
    received_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (environment, event_id),
    UNIQUE (environment, session_token, local_seq),
    FOREIGN KEY (environment, decision_id) REFERENCES decisions (environment, decision_id),
    FOREIGN KEY (environment, batch_id) REFERENCES telemetry_batches (environment, batch_id)
);
CREATE INDEX IF NOT EXISTS idx_events_decision ON telemetry_events (environment, decision_id);
CREATE INDEX IF NOT EXISTS idx_events_batch_status ON telemetry_events (environment, batch_id, quarantine_status);

CREATE TABLE IF NOT EXISTS admin_audit_log (
    audit_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    environment         TEXT NOT NULL CHECK (environment IN ('demo', 'pilot', 'prod')),
    actor               TEXT NOT NULL,
    action              TEXT NOT NULL CHECK (action IN ('trigger_ct', 'propose_pilot', 'activate_pilot', 'promote', 'rollback', 'inject_test_batch')),
    from_release_id     TEXT,
    to_release_id       TEXT,
    reason              TEXT NOT NULL,
    evidence_sha256     TEXT,
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (environment, from_release_id) REFERENCES model_releases (environment, release_id),
    FOREIGN KEY (environment, to_release_id) REFERENCES model_releases (environment, release_id)
);
