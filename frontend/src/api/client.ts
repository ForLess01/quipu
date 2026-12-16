/**
 * Typed client for the implemented Quipu backend (backend/app/api/*.py).
 * Framework-agnostic. It sends only closed-domain values and opaque IDs: never free text.
 */

// ---------------------------------------------------------------- closed domains

/** The five editorial topics (backend/app/connectors/models.py TopicId). */
export const TOPIC_IDS = [
  "automation_peru",
  "lake_titicaca_water",
  "quinoa_frost_altiplano",
  "solar_andes",
  "offline_ml_education",
] as const;
export type TopicId = (typeof TOPIC_IDS)[number];

/** English UI labels (docs/13:122-134) and editorial titles (docs/10:49-53) per topic. */
export const TOPICS: Record<TopicId, { label: string; editorialTitle: string }> = {
  automation_peru: {
    label: "Automation in Peru",
    editorialTitle: "Automation models applied in Peru",
  },
  lake_titicaca_water: {
    label: "Lake Titicaca Water Quality",
    editorialTitle: "Lake Titicaca water quality and pollution monitoring",
  },
  quinoa_frost_altiplano: {
    label: "Quinoa Frost in the Altiplano",
    editorialTitle: "AI and precision agriculture for quinoa frost in the Altiplano",
  },
  solar_andes: {
    label: "Solar Energy in the Andes",
    editorialTitle: "Solar photovoltaic renewable energy in the High Andes",
  },
  offline_ml_education: {
    label: "Offline Learning in Rural Schools",
    editorialTitle: "Machine learning for offline rural education",
  },
};

export const SEARCH_LANGUAGES = ["en", "es"] as const;
export type SearchLanguage = (typeof SEARCH_LANGUAGES)[number];

export const SEARCH_SOURCES = [
  "wikipedia",
  "wikibooks",
  "arxiv",
  "alicia",
  "la_referencia",
  "doaj",
  "crossref",
] as const;
export type SearchSource = (typeof SEARCH_SOURCES)[number];

/** Telemetry enums (backend/app/api/telemetry.py). */
export const EVENT_TYPES = ["open_attempt", "pending_add", "pack_verified", "sync_retry"] as const;
export const INTERACTION_ORIGINS = ["article_link", "suggested_list", "search_local", "pending_queue"] as const;
export const OUTCOMES = ["opened_local", "opened_network", "missing_offline", "integrity_error"] as const;
export type EventType = (typeof EVENT_TYPES)[number];
export type InteractionOrigin = (typeof INTERACTION_ORIGINS)[number];
export type Outcome = (typeof OUTCOMES)[number];

export const MAX_SYNC_EVENTS = 500;
export const MAX_PACK_BYTES = 25_000_000;
/** Mirrors `MAX_PDF_BYTES` in backend/app/services/ingest.py (10 MiB). */
export const MAX_PDF_BYTES = 10 * 1024 * 1024;

/** Opaque identifier pattern: no whitespace, so free text cannot ride in an id (T-SEC-03). */
export const OPAQUE_ID = /^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$/;
const CONSENT_VERSION = /^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$/;
const DECISION_ID = /^[0-9a-f]{32}$/;
const SEMVER = /^\d{1,6}\.\d{1,6}\.\d{1,6}$/;

// ---------------------------------------------------------------- response types

export interface HealthResponse {
  status: "ok" | "unavailable";
  app_version: string;
  active_release: string | null;
  catalog_version: string | null;
  db_ok: boolean;
  connectors_mode: "live" | "degraded" | "snapshot";
}

export interface ManifestResponse {
  release_id: string;
  parent_release_id: string | null;
  catalog_version: string;
  artifact_sha256: string;
  compatible: boolean;
}

export interface SearchDoc {
  doc_id: string;
  title: string;
  source: string;
  lang: string;
  url: string | null;
  rel_score: number;
  cluster_id: number;
  topic_index: number | null;
  bytes: number;
}

export interface SearchResponse {
  topic_id: string;
  source_mode: "live" | "partial_fallback" | "cached_fallback";
  source_status: Array<{ source: string; status: "live" | "ttl_cache" | "snapshot" | "unavailable" }>;
  docs: SearchDoc[];
  nmf_topics: Array<{ topic_index: number; top_words: string[]; doc_count: number }>;
  clusters: Array<{ cluster_id: number; size: number; doc_ids: string[] }>;
  hierarchy_tree: Record<string, unknown>;
  svd_2d: Array<{ doc_id: string; x: number; y: number }>;
}

export interface PackSummary {
  doc_ids: string[];
  bytes_used: number;
}

export interface PackPlanResponse {
  decision_id: string;
  release_id: string;
  rl_pack: PackSummary;
  greedy_baseline: PackSummary;
  metrics_comparison: Record<string, unknown>;
}

export interface PackFile {
  doc_id: string;
  title: string;
  source: string;
  lang: string;
  content_md: string;
  links: string[];
  sha256: string;
  bytes: number;
  attribution_url: string;
}

export interface PackDownloadResponse {
  pack_id: string;
  manifest_sha256: string;
  total_bytes: number;
  files: PackFile[];
}

export interface RouteSuggestResponse {
  decision_id: string;
  release_id: string;
  essentials: string[];
  suggestions: Array<{ id: string; reason: string; score_norm: number; bytes: number }>;
}

/** `POST /ingest/pdf` result (backend/app/api/ingest.py). */
export interface IngestPdfResponse {
  doc_id: string;
  title: string;
  word_count: number;
  bytes: number;
  preview: string;
  sha256: string;
}

export interface TelemetryEventIn {
  event_id: string;
  decision_id: string;
  session_token: string;
  local_seq: number;
  elapsed_ms: number;
  event_type: EventType;
  doc_id: string;
  interaction_origin: InteractionOrigin;
  is_online: boolean;
  outcome: Outcome;
}

export type EventStatus = "accepted" | "already_received" | "rejected_permanent" | "quarantined";

export interface TelemetrySyncResponse {
  results: Array<{ event_id: string; status: EventStatus; reason: string | null }>;
}

export interface ReleaseOut {
  release_id: string;
  parent_release_id: string | null;
  status: string;
  catalog_version: string;
  artifact_sha256: string;
  gate_decision: string;
  decision_reason: string;
  metrics: Record<string, unknown>;
  created_at: string;
  promoted_at: string | null;
}

export interface AdminOverviewResponse {
  active_release: ReleaseOut | null;
  candidate_release: ReleaseOut | null;
  rollback_target: ReleaseOut | null;
  batches: Array<{
    batch_id: string;
    window_start: string;
    window_end: string;
    received_count: number;
    accepted_count: number;
    duplicate_count: number;
    rule_excluded_count: number;
    iforest_quarantined: number;
    candidate_release: string | null;
  }>;
  releases: ReleaseOut[];
  quarantine_stats: { pending: number; accepted: number; excluded_rule: number; quarantined_iforest: number };
  pipelines: Array<{ name: string; runs: number; last_run_at: string | null }>;
}

export interface CtRunResponse {
  batch_summary: Record<string, unknown>;
  iforest_report: Record<string, unknown>;
  champion_vs_challenger: Record<string, unknown>;
  gate_decision: { verdict: string; rule: number; reason: string; promoted: boolean };
  new_release_id: string;
}

export interface TransitionResponse {
  previous_active: string | null;
  new_active: string;
  audit_id: number;
}

// ---------------------------------------------------------------- request types

export interface SearchInput {
  topic_id: TopicId;
  languages: SearchLanguage[];
  sources: SearchSource[];
  max_results: number;
}

export interface PackPlanInput {
  doc_ids: string[];
  budget_bytes: number;
  study_minutes: number;
  pinned_ids: string[];
  removed_ids: string[];
}

export interface PackDownloadInput {
  decision_id: string;
  doc_ids: string[];
  include_arxiv_html: boolean;
}

export interface TransitionInput {
  target_release_id: string;
  expected_active_release: string | null;
  reason: string;
}

// ---------------------------------------------------------------- errors

export interface ValidationIssue {
  loc: Array<string | number>;
  type: string;
}

/** HTTP error carrying the status and the backend `detail` code (e.g. `no_active_release`). */
export class ApiError extends Error {
  readonly status: number;
  /** Backend detail code, `validation_error` for a 422 issue list, or null when absent. */
  readonly code: string | null;
  readonly issues: ValidationIssue[] | null;

  constructor(status: number, code: string | null, issues: ValidationIssue[] | null = null) {
    super(code ? `HTTP ${status}: ${code}` : `HTTP ${status}`);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.issues = issues;
  }
}

/** The request never reached the server (offline, DNS, CORS, aborted). */
export class ApiNetworkError extends Error {
  constructor(cause?: unknown) {
    super("Network request failed");
    this.name = "ApiNetworkError";
    this.cause = cause;
  }
}

/** A value failed the closed-domain check before any request was made. */
export class ClientValidationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ClientValidationError";
  }
}

export type PdfRejection = "empty" | "too_large" | "not_pdf";

/** A PDF failed the size or type check before any request or write. */
export class PdfValidationError extends ClientValidationError {
  readonly reason: PdfRejection;

  constructor(reason: PdfRejection) {
    super(
      reason === "too_large"
        ? "PDF is larger than 10 MB"
        : reason === "empty"
          ? "PDF is empty"
          : "File is not a PDF",
    );
    this.name = "PdfValidationError";
    this.reason = reason;
  }
}

function invalid(message: string): never {
  throw new ClientValidationError(message);
}

// ---------------------------------------------------------------- validation

function checkClosedList<T extends string>(name: string, value: unknown, allowed: readonly T[]): void {
  if (!Array.isArray(value) || value.length === 0) invalid(`${name} must be a non-empty list`);
  if (new Set(value).size !== value.length) invalid(`${name} must not repeat values`);
  for (const v of value) if (!allowed.includes(v as T)) invalid(`${name} contains an unsupported value`);
}

function checkSearch(input: SearchInput): void {
  const allowed = new Set(["topic_id", "languages", "sources", "max_results"]);
  for (const key of Object.keys(input)) if (!allowed.has(key)) invalid("Unsupported search field");
  if (!TOPIC_IDS.includes(input.topic_id)) invalid("topic_id must be one of the catalog topics");
  checkClosedList("languages", input.languages, SEARCH_LANGUAGES);
  checkClosedList("sources", input.sources, SEARCH_SOURCES);
  if (!Number.isInteger(input.max_results) || input.max_results < 1 || input.max_results > 40) {
    invalid("max_results must be an integer from 1 to 40");
  }
}

function checkIds(name: string, ids: readonly string[], max: number, min = 0): void {
  if (!Array.isArray(ids) || ids.length < min || ids.length > max) invalid(`${name} has an invalid size`);
  if (new Set(ids).size !== ids.length) invalid(`${name} must not repeat ids`);
  for (const id of ids) if (typeof id !== "string" || id.length < 1 || id.length > 200) invalid(`${name} has an invalid id`);
}

function checkPlan(input: PackPlanInput): void {
  checkIds("doc_ids", input.doc_ids, 200, 1);
  checkIds("pinned_ids", input.pinned_ids, 200);
  checkIds("removed_ids", input.removed_ids, 200);
  const ids = new Set(input.doc_ids);
  const removed = new Set(input.removed_ids);
  if (![...input.pinned_ids, ...input.removed_ids].every((id) => ids.has(id))) {
    invalid("Pins and removals must be subsets of doc_ids");
  }
  if (input.pinned_ids.some((id) => removed.has(id))) invalid("Pins and removals must be disjoint");
  if (!Number.isInteger(input.budget_bytes) || input.budget_bytes < 1 || input.budget_bytes > MAX_PACK_BYTES) {
    invalid("budget_bytes must be from 1 to 25,000,000");
  }
  if (!Number.isInteger(input.study_minutes) || input.study_minutes < 1 || input.study_minutes > 1440) {
    invalid("study_minutes must be from 1 to 1440");
  }
}

function checkDownload(input: PackDownloadInput): void {
  if (!DECISION_ID.test(input.decision_id)) invalid("decision_id must be 32 lowercase hex characters");
  checkIds("doc_ids", input.doc_ids, 200, 1);
  if (typeof input.include_arxiv_html !== "boolean") invalid("include_arxiv_html is required");
}

/** Validates a telemetry sync body against the backend schema before it is sent. */
export function checkTelemetryBody(consentVersion: string, events: readonly TelemetryEventIn[]): void {
  if (!CONSENT_VERSION.test(consentVersion)) invalid("consent_version is not valid");
  if (events.length > MAX_SYNC_EVENTS) invalid("At most 500 events per sync");
  for (const e of events) {
    for (const id of [e.event_id, e.decision_id, e.session_token, e.doc_id]) {
      if (!OPAQUE_ID.test(id)) invalid("Event ids must be opaque identifiers");
    }
    if (!Number.isInteger(e.local_seq) || e.local_seq < 1) invalid("local_seq must be an integer >= 1");
    if (!Number.isInteger(e.elapsed_ms) || e.elapsed_ms < 0) invalid("elapsed_ms must be an integer >= 0");
    if (!EVENT_TYPES.includes(e.event_type)) invalid("Unsupported event_type");
    if (!INTERACTION_ORIGINS.includes(e.interaction_origin)) invalid("Unsupported interaction_origin");
    if (!OUTCOMES.includes(e.outcome)) invalid("Unsupported outcome");
    if (typeof e.is_online !== "boolean") invalid("is_online must be a boolean");
  }
}

function checkTransition(input: TransitionInput): void {
  if (!input.target_release_id || input.target_release_id.length > 64) invalid("target_release_id is not valid");
  if (!input.reason || input.reason.length > 500) invalid("reason must be 1 to 500 characters");
}

const PDF_MAGIC = [0x25, 0x50, 0x44, 0x46, 0x2d]; // "%PDF-"

function readBytes(blob: Blob): Promise<ArrayBuffer> {
  if (typeof blob.arrayBuffer === "function") return blob.arrayBuffer();
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result as ArrayBuffer);
    reader.onerror = () => reject(reader.error);
    reader.readAsArrayBuffer(blob);
  });
}

/** Size (1 byte to 10 MB) and signature (`%PDF-`) check shared by the upload and the private copy. */
export async function assertPdf(blob: Blob): Promise<void> {
  if (blob.size === 0) throw new PdfValidationError("empty");
  if (blob.size > MAX_PDF_BYTES) throw new PdfValidationError("too_large");
  const head = new Uint8Array(await readBytes(blob.slice(0, PDF_MAGIC.length)));
  if (head.length < PDF_MAGIC.length || PDF_MAGIC.some((b, i) => head[i] !== b)) {
    throw new PdfValidationError("not_pdf");
  }
}

// ---------------------------------------------------------------- client

export interface ApiClientOptions {
  /** Defaults to `/api`. */
  baseUrl?: string;
  /** Defaults to the global `fetch`. */
  fetch?: typeof fetch;
}

export type ApiClient = ReturnType<typeof createApiClient>;

/** Creates the API client. The admin key is a per-call argument and is never stored. */
export function createApiClient(options: ApiClientOptions = {}) {
  const base = (options.baseUrl ?? "/api").replace(/\/+$/, "");
  const doFetch = (...args: Parameters<typeof fetch>) => (options.fetch ?? globalThis.fetch)(...args);

  async function send(
    path: string,
    init: { method: string; body?: unknown; adminKey?: string; form?: FormData },
  ): Promise<Response> {
    const headers: Record<string, string> = { Accept: "application/json" };
    if (init.body !== undefined) headers["Content-Type"] = "application/json";
    if (init.adminKey !== undefined) headers["X-Admin-Key"] = init.adminKey;
    // A multipart body gets no manual Content-Type: the browser adds the boundary.
    const body = init.form ?? (init.body === undefined ? undefined : JSON.stringify(init.body));
    try {
      return await doFetch(`${base}${path}`, { method: init.method, headers, body });
    } catch (cause) {
      throw new ApiNetworkError(cause);
    }
  }

  async function readJson(res: Response): Promise<unknown> {
    try {
      return await res.json();
    } catch {
      return null;
    }
  }

  async function toError(res: Response): Promise<ApiError> {
    const body = (await readJson(res)) as { detail?: unknown } | null;
    const detail = body?.detail;
    if (typeof detail === "string") return new ApiError(res.status, detail);
    if (Array.isArray(detail)) {
      const issues = detail
        .filter((d): d is ValidationIssue => typeof d === "object" && d !== null && "type" in d)
        .map((d) => ({ loc: [...(d.loc ?? [])], type: String(d.type) }));
      return new ApiError(res.status, "validation_error", issues);
    }
    return new ApiError(res.status, null);
  }

  async function request<T>(
    path: string,
    init: { method: string; body?: unknown; adminKey?: string; form?: FormData },
  ): Promise<T> {
    const res = await send(path, init);
    if (!res.ok) throw await toError(res);
    return (await res.json()) as T;
  }

  return {
    /** `GET /health`; a 503 with a health body is returned, not thrown. */
    async health(): Promise<HealthResponse> {
      const res = await send("/health", { method: "GET" });
      const body = (await readJson(res)) as HealthResponse | null;
      if ((res.ok || res.status === 503) && body && typeof body.status === "string") return body;
      throw new ApiError(res.status, null);
    },

    /** `GET /manifest/latest`. */
    async manifestLatest(input: { clientVersion: string; env?: "demo" | "pilot" | "prod" }): Promise<ManifestResponse> {
      if (!SEMVER.test(input.clientVersion)) invalid("clientVersion must be major.minor.patch");
      const q = new URLSearchParams({ client_version: input.clientVersion });
      if (input.env) {
        if (!["demo", "pilot", "prod"].includes(input.env)) invalid("env must be demo, pilot or prod");
        q.set("env", input.env);
      }
      return request(`/manifest/latest?${q}`, { method: "GET" });
    },

    /** `POST /search` with closed-domain fields only. */
    async search(input: SearchInput): Promise<SearchResponse> {
      checkSearch(input);
      const { topic_id, languages, sources, max_results } = input;
      return request("/search", { method: "POST", body: { topic_id, languages, sources, max_results } });
    },

    /** `POST /pack/plan`. */
    async packPlan(input: PackPlanInput): Promise<PackPlanResponse> {
      checkPlan(input);
      const { doc_ids, budget_bytes, study_minutes, pinned_ids, removed_ids } = input;
      return request("/pack/plan", {
        method: "POST",
        body: {
          doc_ids: [...doc_ids].sort(), budget_bytes, study_minutes,
          pinned_ids: [...pinned_ids].sort(), removed_ids: [...removed_ids].sort(),
        },
      });
    },

    /** `POST /pack/download`; `decision_id` comes only from plan or route suggest. */
    async packDownload(input: PackDownloadInput): Promise<PackDownloadResponse> {
      checkDownload(input);
      const { decision_id, doc_ids, include_arxiv_html } = input;
      return request("/pack/download", {
        method: "POST", body: { decision_id, doc_ids: [...doc_ids].sort(), include_arxiv_html },
      });
    },

    /** `GET /route/suggest` over catalog ids. */
    async routeSuggest(input: { start: string; goal: string; k?: number }): Promise<RouteSuggestResponse> {
      if (!OPAQUE_ID.test(input.start) || !OPAQUE_ID.test(input.goal)) invalid("start and goal must be catalog ids");
      const q = new URLSearchParams({ start: input.start, goal: input.goal });
      if (input.k !== undefined) {
        if (!Number.isInteger(input.k) || input.k < 1 || input.k > 14) invalid("k must be an integer from 1 to 14");
        q.set("k", String(input.k));
      }
      return request(`/route/suggest?${q}`, { method: "GET" });
    },

    /** `POST /telemetry/sync`. */
    async telemetrySync(input: {
      consent_version: string;
      events: TelemetryEventIn[];
    }): Promise<TelemetrySyncResponse> {
      checkTelemetryBody(input.consent_version, input.events);
      return request("/telemetry/sync", {
        method: "POST",
        body: { consent_version: input.consent_version, events: input.events },
      });
    },

    /**
     * `POST /ingest/pdf` (editorial upload). The key is typed by the editor and only sent here.
     * The file is checked locally first; its name is the only text sent besides the bytes.
     */
    async ingestPdf(adminKey: string, file: Blob, filename: string): Promise<IngestPdfResponse> {
      await assertPdf(file);
      const form = new FormData();
      form.append("file", file, filename);
      return request("/ingest/pdf", { method: "POST", form, adminKey });
    },

    /** `GET /admin/overview`. */
    async adminOverview(adminKey: string): Promise<AdminOverviewResponse> {
      return request("/admin/overview", { method: "GET", adminKey });
    },

    /** `POST /admin/ct/run`. */
    async adminCtRun(adminKey: string, mode: "clean_batch" | "poisoned_batch"): Promise<CtRunResponse> {
      if (mode !== "clean_batch" && mode !== "poisoned_batch") invalid("Unsupported CT mode");
      return request("/admin/ct/run", { method: "POST", body: { mode }, adminKey });
    },

    /** `POST /admin/rollout`. */
    async adminRollout(adminKey: string, input: TransitionInput): Promise<TransitionResponse> {
      checkTransition(input);
      const { target_release_id, expected_active_release, reason } = input;
      return request("/admin/rollout", {
        method: "POST",
        body: { target_release_id, expected_active_release, reason },
        adminKey,
      });
    },

    /** `POST /admin/rollback`. */
    async adminRollback(adminKey: string, input: TransitionInput): Promise<TransitionResponse> {
      checkTransition(input);
      const { target_release_id, expected_active_release, reason } = input;
      return request("/admin/rollback", {
        method: "POST",
        body: { target_release_id, expected_active_release, reason },
        adminKey,
      });
    },
  };
}
