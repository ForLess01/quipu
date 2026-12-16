import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, ApiNetworkError, type TelemetryEventIn } from "../api/client";
import { cleanupDbs, freshEnv, openFresh } from "../test/offlineDb";
import { addNote } from "./notes";
import { searchLocal } from "./localSearch";
import { enqueue, listPending } from "./pending";
import {
  CONSENT_VERSION,
  createTelemetry,
  MAX_ATTEMPTS,
  OUTBOX_TTL_MS,
  TelemetryValidationError,
} from "./telemetry";

afterEach(async () => {
  await cleanupDbs();
  vi.unstubAllGlobals();
});

const EVENT_KEYS = [
  "decision_id",
  "doc_id",
  "elapsed_ms",
  "event_id",
  "event_type",
  "interaction_origin",
  "is_online",
  "local_seq",
  "outcome",
  "session_token",
];

const base = {
  decision_id: "a".repeat(32),
  doc_id: "wikipedia:1",
  event_type: "open_attempt",
  interaction_origin: "article_link",
  outcome: "opened_local",
  is_online: false,
} as const;

function acceptAll() {
  return vi.fn(async (body: { consent_version: string; events: TelemetryEventIn[] }) => ({
    results: body.events.map((e) => ({ event_id: e.event_id, status: "accepted" as const, reason: null })),
  }));
}

async function setup(opts: { env?: string; telemetrySync?: ReturnType<typeof acceptAll> | ((b: never) => Promise<never>) } = {}) {
  const db = await openFresh(opts.env);
  let perf = 1_000_000; // arbitrary monotonic origin: never equals wall-clock time
  let wall = Date.UTC(2026, 11, 16);
  let n = 0;
  const client = { telemetrySync: (opts.telemetrySync ?? acceptAll()) as never } as {
    telemetrySync: ReturnType<typeof acceptAll>;
  };
  const telemetry = createTelemetry(db, {
    client,
    clock: () => perf,
    now: () => wall,
    uuid: () => `uuid-${++n}`,
  });
  return {
    db,
    telemetry,
    client,
    tick: (ms: number) => (perf += ms),
    advanceWall: (ms: number) => (wall += ms),
  };
}

describe("consent", () => {
  it("is OFF by default and records nothing: no session, no outbox rows", async () => {
    const { db, telemetry } = await setup();
    expect(await telemetry.getConsent()).toEqual({ enabled: false, version: CONSENT_VERSION });
    expect(await telemetry.record(base)).toBeNull();
    expect(await db.getAll("telemetry_outbox")).toEqual([]);
    expect(telemetry.hasSession()).toBe(false);
  });

  it("sync without consent sends nothing, even with leftover rows", async () => {
    const { db, telemetry, client } = await setup();
    await db.put("telemetry_outbox", {
      event_id: "left", attempts: 0, next_retry_at: 0, created_at: 0,
      payload: { ...base, event_id: "left", session_token: "s", local_seq: 1, elapsed_ms: 0 },
    });
    const summary = await telemetry.sync();
    expect(summary.sent).toBe(0);
    expect(client.telemetrySync).not.toHaveBeenCalled();
  });

  it("revoking purges the unsent outbox but keeps Pending", async () => {
    const { db, telemetry } = await setup();
    await telemetry.setConsent(true);
    await telemetry.record(base);
    await enqueue(db, { kind: "doc", item_id: "d:1", estimated_bytes: 1 });
    expect(await db.getAll("telemetry_outbox")).toHaveLength(1);

    await telemetry.setConsent(false);
    expect(await db.getAll("telemetry_outbox")).toEqual([]);
    expect((await db.get("app_state", "consent_enabled"))?.value).toBe(false);
    expect(await listPending(db)).toHaveLength(1);
    expect(await telemetry.record(base)).toBeNull();
  });

  it.each([
    ["the transport fails", async () => Promise.reject(new ApiNetworkError("offline"))],
    ["the server returns no verdict", async () => ({ results: [] })],
  ])("revoking during an in-flight sync leaves the outbox empty when %s", async (_label, outcome) => {
    let release!: () => void;
    const gate = new Promise<void>((resolve) => (release = resolve));
    const telemetrySync = vi.fn(async () => {
      await gate;
      return outcome();
    });
    const { db, telemetry } = await setup({ telemetrySync: telemetrySync as never });
    await telemetry.setConsent(true);
    await telemetry.record(base);

    const inFlight = telemetry.sync();
    await vi.waitFor(() => expect(telemetrySync).toHaveBeenCalledTimes(1));
    await telemetry.setConsent(false);
    release();
    await inFlight;

    expect(await db.getAll("telemetry_outbox")).toEqual([]);
    await telemetry.setConsent(true);
    expect(await db.getAll("telemetry_outbox")).toEqual([]);
  });

  it("rejects a malformed consent version", async () => {
    const { telemetry } = await setup();
    await expect(telemetry.setConsent(true, "not valid!")).rejects.toBeInstanceOf(TelemetryValidationError);
  });
});

describe("events", () => {
  it("uses backend field names exactly and a fresh random session token", async () => {
    const { telemetry, db } = await setup();
    await telemetry.setConsent(true);
    const e = (await telemetry.record(base))!;
    expect(Object.keys(e).sort()).toEqual(EVENT_KEYS);
    expect(e.session_token).toBe("uuid-2");
    expect(e.event_id).toBe("uuid-1");
    const row = (await db.getAll("telemetry_outbox"))[0];
    expect(row).toMatchObject({ event_id: e.event_id, attempts: 0 });
    expect(Object.keys(row.payload).sort()).toEqual(EVENT_KEYS);
  });

  it("numbers local_seq from 1, strictly increasing, within one session token", async () => {
    const { telemetry } = await setup();
    await telemetry.setConsent(true);
    const events = [];
    for (let i = 0; i < 4; i++) events.push((await telemetry.record(base))!);
    expect(events.map((e) => e.local_seq)).toEqual([1, 2, 3, 4]);
    expect(new Set(events.map((e) => e.session_token)).size).toBe(1);
  });

  it("starts a new session (new token, seq from 1) after revoke and re-enable", async () => {
    const { telemetry } = await setup();
    await telemetry.setConsent(true);
    const first = (await telemetry.record(base))!;
    await telemetry.setConsent(false);
    await telemetry.setConsent(true);
    const second = (await telemetry.record(base))!;
    expect(second.session_token).not.toBe(first.session_token);
    expect(second.local_seq).toBe(1);
  });

  it("computes elapsed_ms from the monotonic clock relative to session start", async () => {
    const { telemetry, tick } = await setup();
    await telemetry.setConsent(true);
    const a = (await telemetry.record(base))!;
    tick(1500);
    const b = (await telemetry.record(base))!;
    tick(0);
    const c = (await telemetry.record(base))!;
    expect([a.elapsed_ms, b.elapsed_ms, c.elapsed_ms]).toEqual([0, 1500, 1500]);
  });

  it("never lets elapsed_ms go backwards even if the clock does", async () => {
    const { telemetry, tick } = await setup();
    await telemetry.setConsent(true);
    tick(500);
    const a = (await telemetry.record(base))!;
    tick(-300);
    const b = (await telemetry.record(base))!;
    expect(b.elapsed_ms).toBeGreaterThanOrEqual(a.elapsed_ms);
  });

  it("rejects values outside the backend enums and non-opaque ids", async () => {
    const { telemetry, db } = await setup();
    await telemetry.setConsent(true);
    await expect(telemetry.record({ ...base, event_type: "free_text" as never })).rejects.toBeInstanceOf(TelemetryValidationError);
    await expect(telemetry.record({ ...base, outcome: "ok" as never })).rejects.toBeInstanceOf(TelemetryValidationError);
    await expect(telemetry.record({ ...base, interaction_origin: "x" as never })).rejects.toBeInstanceOf(TelemetryValidationError);
    await expect(telemetry.record({ ...base, doc_id: "my note about quinoa" })).rejects.toBeInstanceOf(TelemetryValidationError);
    expect(await db.getAll("telemetry_outbox")).toEqual([]);
  });

  it("payloads carry no note text, local search text or wall-clock timestamps", async () => {
    const { telemetry, db, client, advanceWall } = await setup();
    await telemetry.setConsent(true);
    const doc = {
      doc_id: "wikipedia:1", title: "Quinoa", source: "wikipedia", lang: "en", content_md: "quinoa frost",
      links: [], bytes: 12, sha256: "x", attribution_url: "", saved_at: "t",
    };
    await db.put("documents", doc);
    await addNote(db, "wikipedia:1", "SECRET-NOTE-TEXT");
    await searchLocal(db, "SECRET-QUERY-TEXT quinoa");
    advanceWall(86_400_000);
    await telemetry.record({ ...base, interaction_origin: "search_local" });
    await telemetry.sync();
    const sent = JSON.stringify(client.telemetrySync.mock.calls);
    expect(sent).not.toContain("SECRET-NOTE-TEXT");
    expect(sent).not.toContain("SECRET-QUERY-TEXT");
    const row = (await db.getAll("telemetry_outbox"))[0];
    expect(row).toBeUndefined(); // delivered
    const wallMs = Date.UTC(2026, 11, 17);
    expect(sent).not.toContain(String(wallMs));
    expect(sent).not.toMatch(/\d{4}-\d{2}-\d{2}T/);
    const call = client.telemetrySync.mock.calls[0][0];
    expect(call.events[0].elapsed_ms).toBeLessThan(1_000_000);
    expect(Object.keys(call.events[0]).sort()).toEqual(EVENT_KEYS);
  });
});

describe("sync", () => {
  it("sends batches of at most 500 with the consent version and removes delivered events", async () => {
    const { telemetry, db, client } = await setup();
    await telemetry.setConsent(true, "v7");
    for (let i = 0; i < 1200; i++) await telemetry.record(base);
    const summary = await telemetry.sync();
    expect(client.telemetrySync.mock.calls.map(([b]) => b.events.length)).toEqual([500, 500, 200]);
    expect(client.telemetrySync.mock.calls.every(([b]) => b.consent_version === "v7")).toBe(true);
    expect(summary).toMatchObject({ sent: 1200, removed: 1200, retained: 0 });
    expect(await db.getAll("telemetry_outbox")).toEqual([]);
  });

  it("sends events in local_seq order", async () => {
    const { telemetry, client } = await setup();
    await telemetry.setConsent(true);
    for (let i = 0; i < 5; i++) await telemetry.record(base);
    await telemetry.sync();
    expect(client.telemetrySync.mock.calls[0][0].events.map((e) => e.local_seq)).toEqual([1, 2, 3, 4, 5]);
  });

  it("removes already_received, rejected_permanent and quarantined, keeps events without a verdict", async () => {
    let call: TelemetryEventIn[] = [];
    const telemetrySync = vi.fn(async (b: { events: TelemetryEventIn[] }) => {
      call = b.events;
      return {
        results: [
          { event_id: call[0].event_id, status: "already_received" as const, reason: null },
          { event_id: call[1].event_id, status: "rejected_permanent" as const, reason: "schema" },
          { event_id: call[2].event_id, status: "quarantined" as const, reason: null },
          { event_id: call[3].event_id, status: "accepted" as const, reason: null },
        ],
      };
    });
    const { telemetry, db } = await setup({ telemetrySync: telemetrySync as never });
    await telemetry.setConsent(true);
    for (let i = 0; i < 5; i++) await telemetry.record(base);
    const summary = await telemetry.sync();
    expect(summary).toMatchObject({ removed: 4, retained: 1 });
    const left = await db.getAll("telemetry_outbox");
    expect(left.map((r) => r.event_id)).toEqual([call[4].event_id]);
    expect(left[0].attempts).toBe(1);
    expect(left[0].next_retry_at).toBeGreaterThan(Date.UTC(2026, 11, 16));
  });

  it("keeps events with attempts and backoff on network failure, and does not resend before next_retry_at", async () => {
    const fail = vi.fn(async () => {
      throw new ApiNetworkError();
    });
    const { telemetry, db, advanceWall } = await setup({ telemetrySync: fail as never });
    await telemetry.setConsent(true);
    await telemetry.record(base);
    await telemetry.record(base);
    await telemetry.sync();
    let rows = await db.getAll("telemetry_outbox");
    expect(rows.map((r) => r.attempts)).toEqual([1, 1]);
    const firstRetry = rows[0].next_retry_at;

    await telemetry.sync();
    expect(fail).toHaveBeenCalledTimes(1); // not due yet

    advanceWall(firstRetry - Date.UTC(2026, 11, 16) + 1);
    await telemetry.sync();
    expect(fail).toHaveBeenCalledTimes(2);
    rows = await db.getAll("telemetry_outbox");
    expect(rows.map((r) => r.attempts)).toEqual([2, 2]);
    expect(rows[0].next_retry_at - firstRetry).toBeGreaterThan(0);
  });

  it("treats HTTP 5xx as retryable and drops an event after MAX_ATTEMPTS", async () => {
    const down = vi.fn(async () => {
      throw new ApiError(503, "no_active_release");
    });
    const { telemetry, db, advanceWall } = await setup({ telemetrySync: down as never });
    await telemetry.setConsent(true);
    await telemetry.record(base);
    for (let i = 0; i < MAX_ATTEMPTS; i++) {
      advanceWall(24 * 3_600_000 / 24 * 2); // two hours, past any capped backoff
      await telemetry.sync();
    }
    expect(await db.getAll("telemetry_outbox")).toEqual([]);
  });

  it("purges outbox entries older than 7 days", async () => {
    const { telemetry, db, advanceWall, client } = await setup();
    await telemetry.setConsent(true);
    await telemetry.record(base);
    advanceWall(OUTBOX_TTL_MS + 1);
    await telemetry.record(base);
    expect(await telemetry.purgeExpired()).toBe(1);
    expect(await db.getAll("telemetry_outbox")).toHaveLength(1);
    expect(client.telemetrySync).not.toHaveBeenCalled();
  });

  it("sync also purges expired entries before sending", async () => {
    const down = vi.fn(async () => {
      throw new ApiNetworkError();
    });
    const { telemetry, db, advanceWall } = await setup({ telemetrySync: down as never });
    await telemetry.setConsent(true);
    await telemetry.record(base);
    advanceWall(OUTBOX_TTL_MS + 1);
    await telemetry.sync();
    expect(await db.getAll("telemetry_outbox")).toEqual([]);
    expect(down).not.toHaveBeenCalled();
  });

  it("never sends another environment's outbox after an environment change", async () => {
    const envA = freshEnv("demo");
    const envB = freshEnv("pilot");
    const a = await setup({ env: envA });
    await a.telemetry.setConsent(true);
    await a.telemetry.record(base);

    const b = await setup({ env: envB });
    await b.telemetry.setConsent(true);
    await b.telemetry.sync();
    expect(b.client.telemetrySync).not.toHaveBeenCalled();
    expect(await a.db.getAll("telemetry_outbox")).toHaveLength(1);
  });
});
