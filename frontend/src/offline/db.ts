import { deleteDB, openDB, type DBSchema, type IDBPDatabase } from "idb";

export const DB_BASE_NAME = "offgrid_db_v1";

export const STORE_NAMES = [
  "packs",
  "documents",
  "notes",
  "pending_queue",
  "telemetry_outbox",
  "app_state",
] as const;

export type PackStatus = "preparing" | "partial" | "ready";

/** `packs` record (docs/06:183). */
export interface PackRecord {
  pack_id: string;
  title: string;
  release_id: string;
  status: PackStatus;
  total_bytes: number;
  manifest_sha256: string;
  created_at: string;
  doc_ids: string[];
}

/** `documents` record (docs/06:184). */
export interface DocumentRecord {
  doc_id: string;
  title: string;
  source: string;
  lang: string;
  content_md: string;
  links: string[];
  bytes: number;
  sha256: string;
  attribution_url: string;
  saved_at: string;
}

/** `notes` record (docs/06:185); never leaves the device. */
export interface NoteRecord {
  note_id: string;
  doc_id: string;
  body: string;
  updated_at: string;
}

export type PendingKind = "doc" | "topic";
export type PendingStatus = "pending" | "results_ready" | "downloaded";

/** Closed-domain search filters kept with a queued topic (docs/06:185). */
export interface TopicFilters {
  languages: string[];
  sources: string[];
  max_results: number;
}

/** `pending_queue` record (docs/06:186), deduplicated by `(kind, item_id)`. */
export interface PendingRecord {
  kind: PendingKind;
  item_id: string;
  requested_at: string;
  estimated_bytes: number;
  status: PendingStatus;
  filters?: TopicFilters;
}

/** Event fields exactly as the backend schema (backend/app/api/telemetry.py). */
export interface TelemetryPayload {
  event_id: string;
  decision_id: string;
  session_token: string;
  local_seq: number;
  elapsed_ms: number;
  event_type: string;
  doc_id: string;
  interaction_origin: string;
  is_online: boolean;
  outcome: string;
}

/** `telemetry_outbox` record (docs/06:187). Timestamps here are local retry metadata, never sent. */
export interface OutboxRecord {
  event_id: string;
  payload: TelemetryPayload;
  attempts: number;
  next_retry_at: number;
  created_at: number;
}

/** `app_state` is a key/value store holding the four documented keys (docs/06:188). */
export type AppStateRecord =
  | { key: "active_local_release"; value: string | null }
  | { key: "previous_local_release"; value: string | null }
  | { key: "consent_enabled"; value: boolean }
  | { key: "consent_version"; value: string };

export interface OfflineDbSchema extends DBSchema {
  packs: { key: string; value: PackRecord; indexes: { by_status: string } };
  documents: { key: string; value: DocumentRecord };
  notes: { key: string; value: NoteRecord; indexes: { by_doc_id: string } };
  pending_queue: {
    key: [PendingKind, string];
    value: PendingRecord;
    indexes: { by_status: string };
  };
  telemetry_outbox: {
    key: string;
    value: OutboxRecord;
    indexes: { by_created_at: number; by_next_retry_at: number };
  };
  app_state: { key: string; value: AppStateRecord };
}

export type OfflineDb = IDBPDatabase<OfflineDbSchema>;

const ENV_PATTERN = /^[a-z0-9][a-z0-9_-]{0,31}$/;

/**
 * Database name for one environment. Every environment gets its own database, so packs,
 * pending queue and outbox are never shared or resent across an environment change (docs/06:195).
 */
export function dbNameFor(env: string): string {
  if (!ENV_PATTERN.test(env)) throw new Error("Invalid environment name");
  return `${DB_BASE_NAME}__${env}`;
}

/** Opens (creating on first use) the offline database of `env`. */
export function openOfflineDb(env: string): Promise<OfflineDb> {
  return openDB<OfflineDbSchema>(dbNameFor(env), 1, {
    upgrade(db) {
      const packs = db.createObjectStore("packs", { keyPath: "pack_id" });
      packs.createIndex("by_status", "status");
      db.createObjectStore("documents", { keyPath: "doc_id" });
      const notes = db.createObjectStore("notes", { keyPath: "note_id" });
      notes.createIndex("by_doc_id", "doc_id");
      const pending = db.createObjectStore("pending_queue", { keyPath: ["kind", "item_id"] });
      pending.createIndex("by_status", "status");
      const outbox = db.createObjectStore("telemetry_outbox", { keyPath: "event_id" });
      outbox.createIndex("by_created_at", "created_at");
      outbox.createIndex("by_next_retry_at", "next_retry_at");
      db.createObjectStore("app_state", { keyPath: "key" });
    },
  });
}

/** Deletes the offline database of `env`; close every open handle first. */
export function deleteOfflineDb(env: string): Promise<void> {
  return deleteDB(dbNameFor(env));
}
