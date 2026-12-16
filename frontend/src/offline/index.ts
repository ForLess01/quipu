/** Public API of the offline core, consumed by the feature screens. */

/** Opens the per-environment `offgrid_db_v1` database. */
export { openOfflineDb } from "./db";
/** Deletes the per-environment database (tests, reset). */
export { deleteOfflineDb } from "./db";
/** Database name for an environment. */
export { dbNameFor, DB_BASE_NAME } from "./db";
/** Record and database types of the six stores. */
export type {
  AppStateRecord,
  DocumentRecord,
  NoteRecord,
  OfflineDb,
  OutboxRecord,
  PackRecord,
  PackStatus,
  PendingKind,
  PendingRecord,
  PendingStatus,
  TelemetryPayload,
  TopicFilters,
} from "./db";

/** Hex SHA-256 helpers that mirror the backend's per-file and manifest hashes. */
export { manifestSha256, sha256Hex, sha256OfText, utf8ByteLength } from "./sha256";

/** Atomic download-and-verify of a pack, and the Library integrity check. */
export { downloadPack, verifyPackIntegrity } from "./packDownloader";
/** Typed failures of the download protocol. */
export { IntegrityError, PackCapExceededError, QuotaExceededError } from "./packDownloader";
/** Pack size cap (25,000,000 bytes) and the quota safety factor (0.85). */
export { PACK_CAP_BYTES, QUOTA_SAFETY_FACTOR } from "./packDownloader";
/** Result and report types of the downloader. */
export type {
  DocumentIntegrity,
  DownloadOptions,
  DownloadResult,
  PackIntegrityReport,
  StorageEstimator,
} from "./packDownloader";

/** On-device BM25 search over saved documents; the query never leaves the module. */
export { searchLocal } from "./localSearch";
/** Accent folding and tokenizer used by local search. */
export { foldText, tokenize } from "./localSearch";
/** Ranked hit and option types of local search. */
export type { LocalHit, LocalSearchOptions } from "./localSearch";

/** Pending queue operations, independent of telemetry consent. */
export { enqueue, listPending, markDownloaded, markResultsReady, pendingCount, removePending } from "./pending";
/** Error thrown when a Pending entry is not closed-domain data. */
export { PendingValidationError } from "./pending";
/** Input type of `enqueue`. */
export type { EnqueueInput } from "./pending";

/** Local-only Study Notes CRUD. */
export { addNote, deleteNote, listNotes, updateNote } from "./notes";

/** Opt-in telemetry controller (consent, session, outbox, sync). */
export { createTelemetry } from "./telemetry";
/** Telemetry constants: consent version, outbox TTL and retry limit. */
export { CONSENT_VERSION, MAX_ATTEMPTS, OUTBOX_TTL_MS } from "./telemetry";
/** Telemetry error and types. */
export { TelemetryValidationError } from "./telemetry";
export type { EventInput, SyncSummary, Telemetry, TelemetryOptions } from "./telemetry";

/** Private course PDFs kept as files in the Origin Private File System (never IndexedDB, never sent). */
export { createPrivatePdfStore, PrivatePdfUnsupportedError } from "./privatePdfs";
export type { PdfStorage, PrivatePdf, PrivatePdfOptions, PrivatePdfStore } from "./privatePdfs";
