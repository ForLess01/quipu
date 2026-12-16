import {
  type ApiClient,
  checkTelemetryBody,
  ClientValidationError,
  type EventType,
  EVENT_TYPES,
  type InteractionOrigin,
  INTERACTION_ORIGINS,
  MAX_SYNC_EVENTS,
  OPAQUE_ID,
  type Outcome,
  OUTCOMES,
} from "../api/client";
import type { OfflineDb, OutboxRecord, TelemetryPayload } from "./db";

/** Consent text version sent with every sync until the user accepts a newer one. */
export const CONSENT_VERSION = "v1";
/** Unsent events older than this are purged (docs/06:187). */
export const OUTBOX_TTL_MS = 7 * 24 * 60 * 60 * 1000;
/** An event that failed this many times is dropped. */
export const MAX_ATTEMPTS = 8;
const BACKOFF_BASE_MS = 30_000;
const BACKOFF_CAP_MS = 60 * 60 * 1000;

/** The event or consent value is outside the backend's closed domains. */
export class TelemetryValidationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "TelemetryValidationError";
  }
}

/** Closed-domain input for one event; the controller adds id, session, sequence and time. */
export interface EventInput {
  decision_id: string;
  doc_id: string;
  event_type: EventType;
  interaction_origin: InteractionOrigin;
  outcome: Outcome;
  /** Defaults to `navigator.onLine`. */
  is_online?: boolean;
}

export interface TelemetryOptions {
  client: Pick<ApiClient, "telemetrySync">;
  /** Monotonic clock in ms (defaults to `performance.now`); the only time source of events. */
  clock?: () => number;
  /** Wall clock in ms for retry and purge bookkeeping only; never put in a payload. */
  now?: () => number;
  uuid?: () => string;
}

export interface SyncSummary {
  /** Events included in requests. */
  sent: number;
  removed: number;
  retained: number;
  skipped?: "no_consent";
}

interface Session {
  token: string;
  start: number;
  seq: number;
  lastElapsed: number;
}

function validateInput(input: EventInput): void {
  if (!EVENT_TYPES.includes(input.event_type)) throw new TelemetryValidationError("Unsupported event_type");
  if (!INTERACTION_ORIGINS.includes(input.interaction_origin)) {
    throw new TelemetryValidationError("Unsupported interaction_origin");
  }
  if (!OUTCOMES.includes(input.outcome)) throw new TelemetryValidationError("Unsupported outcome");
  if (!OPAQUE_ID.test(input.decision_id) || !OPAQUE_ID.test(input.doc_id)) {
    throw new TelemetryValidationError("Ids must be opaque identifiers");
  }
}

/**
 * Opt-in telemetry controller (S6). Without consent nothing is recorded: no session, no outbox
 * rows, no network. Payloads hold only the ten backend fields; time is session-relative.
 */
export function createTelemetry(db: OfflineDb, options: TelemetryOptions) {
  const clock = options.clock ?? (() => performance.now());
  const now = options.now ?? (() => Date.now());
  const uuid = options.uuid ?? (() => crypto.randomUUID());
  let session: Session | null = null;
  let generation = 0;
  let inFlight: Promise<SyncSummary> | null = null;

  async function getConsent(): Promise<{ enabled: boolean; version: string }> {
    const enabled = (await db.get("app_state", "consent_enabled"))?.value === true;
    const stored = (await db.get("app_state", "consent_version"))?.value;
    return { enabled, version: typeof stored === "string" ? stored : CONSENT_VERSION };
  }

  async function setConsent(enabled: boolean, version: string = CONSENT_VERSION): Promise<void> {
    try {
      checkTelemetryBody(version, []);
    } catch (e) {
      if (e instanceof ClientValidationError) throw new TelemetryValidationError("Consent version is not valid");
      throw e;
    }
    generation += 1;
    session = null;
    const tx = db.transaction(["app_state", "telemetry_outbox"], "readwrite");
    if (!enabled) await tx.objectStore("telemetry_outbox").clear();
    await tx.objectStore("app_state").put({ key: "consent_enabled", value: enabled });
    await tx.objectStore("app_state").put({ key: "consent_version", value: version });
    await tx.done;
  }

  async function record(input: EventInput): Promise<TelemetryPayload | null> {
    const gen = generation;
    const consent = await getConsent();
    if (!consent.enabled || gen !== generation) return null;
    validateInput(input);

    const eventId = uuid();
    if (!session) session = { token: uuid(), start: clock(), seq: 0, lastElapsed: 0 };
    session.seq += 1;
    session.lastElapsed = Math.max(session.lastElapsed, Math.floor(clock() - session.start));
    const payload: TelemetryPayload = {
      event_id: eventId,
      decision_id: input.decision_id,
      session_token: session.token,
      local_seq: session.seq,
      elapsed_ms: session.lastElapsed,
      event_type: input.event_type,
      doc_id: input.doc_id,
      interaction_origin: input.interaction_origin,
      is_online: input.is_online ?? (typeof navigator !== "undefined" ? navigator.onLine : false),
      outcome: input.outcome,
    };
    if (gen !== generation) return null;
    await db.put("telemetry_outbox", {
      event_id: eventId,
      payload,
      attempts: 0,
      next_retry_at: 0,
      created_at: now(),
    });
    return payload;
  }

  async function purgeExpired(): Promise<number> {
    const cutoff = now() - OUTBOX_TTL_MS;
    const tx = db.transaction("telemetry_outbox", "readwrite");
    let purged = 0;
    for (const row of await tx.store.getAll()) {
      if (row.created_at < cutoff) {
        await tx.store.delete(row.event_id);
        purged += 1;
      }
    }
    await tx.done;
    return purged;
  }

  // A revoke (setConsent) bumps `generation` and clears the outbox; a sync that started before it
  // must never write its stale rows back, so it stops as soon as the generation changed.
  async function failBatch(
    batch: OutboxRecord[],
    gen: number,
  ): Promise<{ removed: number; retained: number }> {
    let removed = 0;
    let retained = 0;
    if (gen !== generation) return { removed, retained };
    const tx = db.transaction("telemetry_outbox", "readwrite");
    for (const row of batch) {
      if (gen !== generation || !(await tx.store.get(row.event_id))) continue;
      const attempts = row.attempts + 1;
      if (attempts >= MAX_ATTEMPTS) {
        await tx.store.delete(row.event_id);
        removed += 1;
      } else {
        const backoff = Math.min(BACKOFF_BASE_MS * 2 ** (attempts - 1), BACKOFF_CAP_MS);
        await tx.store.put({ ...row, attempts, next_retry_at: now() + backoff });
        retained += 1;
      }
    }
    await tx.done;
    return { removed, retained };
  }

  async function runSync(): Promise<SyncSummary> {
    const gen = generation;
    const consent = await getConsent();
    if (!consent.enabled) return { sent: 0, removed: 0, retained: 0, skipped: "no_consent" };
    await purgeExpired();
    const due = (await db.getAll("telemetry_outbox"))
      .filter((r) => r.next_retry_at <= now())
      .sort((a, b) => a.created_at - b.created_at || a.payload.local_seq - b.payload.local_seq);

    const summary: SyncSummary = { sent: 0, removed: 0, retained: 0 };
    for (let i = 0; i < due.length; i += MAX_SYNC_EVENTS) {
      const batch = due.slice(i, i + MAX_SYNC_EVENTS);
      summary.sent += batch.length;
      let response;
      try {
        response = await options.client.telemetrySync({
          consent_version: consent.version,
          events: batch.map((r) => r.payload as never),
        });
      } catch {
        const r = await failBatch(batch, gen);
        summary.removed += r.removed;
        summary.retained += r.retained;
        break; // transport trouble: wait for the backoff instead of hammering
      }
      if (gen !== generation) break; // revoked while in flight: the outbox was already purged
      const verdicts = new Map(response.results.map((r) => [r.event_id, r.status]));
      const undelivered = batch.filter((row) => !verdicts.has(row.event_id));
      const delivered = batch.filter((row) => verdicts.has(row.event_id));
      const tx = db.transaction("telemetry_outbox", "readwrite");
      for (const row of delivered) await tx.store.delete(row.event_id);
      await tx.done;
      summary.removed += delivered.length;
      if (undelivered.length) {
        const r = await failBatch(undelivered, gen);
        summary.removed += r.removed;
        summary.retained += r.retained;
      }
    }
    return summary;
  }

  return {
    /** Current consent; OFF with the default version until the user opts in. */
    getConsent,
    /** Opts in or out; opting out purges the unsent outbox and keeps Pending. */
    setConsent,
    /** Records one event when consent is on, otherwise returns null and writes nothing. */
    record,
    /** Sends due events in batches of at most 500 and applies the per-event verdicts. */
    sync(): Promise<SyncSummary> {
      inFlight ??= runSync().finally(() => {
        inFlight = null;
      });
      return inFlight;
    },
    /** Deletes outbox entries older than 7 days; returns how many were removed. */
    purgeExpired,
    /** Number of events waiting in the outbox. */
    outboxSize: () => db.count("telemetry_outbox"),
    /** Whether a session has started in this page load. */
    hasSession: () => session !== null,
  };
}

export type Telemetry = ReturnType<typeof createTelemetry>;
