import { afterEach, describe, expect, it } from "vitest";

import { cleanupDbs, freshEnv, openFresh } from "../test/offlineDb";
import { openOfflineDb } from "./db";
import {
  enqueue,
  listPending,
  markDownloaded,
  markResultsReady,
  pendingCount,
  PendingValidationError,
  removePending,
} from "./pending";
import { sha256OfText } from "./sha256";

afterEach(cleanupDbs);

describe("pending queue", () => {
  it("enqueues a document with its estimated size and deduplicates by (kind, item_id)", async () => {
    const db = await openFresh();
    const t = () => new Date("2026-12-16T10:00:00Z");
    const first = await enqueue(db, { kind: "doc", item_id: "wikipedia:123", estimated_bytes: 4000 }, t);
    const again = await enqueue(db, { kind: "doc", item_id: "wikipedia:123", estimated_bytes: 9999 }, () => new Date("2027-01-01"));
    expect(again).toEqual(first);
    expect(first).toMatchObject({ kind: "doc", item_id: "wikipedia:123", estimated_bytes: 4000, status: "pending" });
    expect(await listPending(db)).toHaveLength(1);
    expect(await pendingCount(db)).toBe(1);
  });

  it("keeps doc and topic entries with the same id apart", async () => {
    const db = await openFresh();
    await enqueue(db, { kind: "doc", item_id: "solar_andes", estimated_bytes: 1 });
    await enqueue(db, {
      kind: "topic",
      item_id: "solar_andes",
      estimated_bytes: 0,
      filters: { languages: ["en"], sources: ["wikipedia"], max_results: 10 },
    });
    expect(await listPending(db)).toHaveLength(2);
  });

  it("accepts only catalog topic ids and validated closed-domain filters for topics", async () => {
    const db = await openFresh();
    const ok = { languages: ["en"], sources: ["wikipedia"], max_results: 10 };
    await expect(enqueue(db, { kind: "topic", item_id: "my free text", estimated_bytes: 0, filters: ok })).rejects.toBeInstanceOf(PendingValidationError);
    await expect(enqueue(db, { kind: "topic", item_id: "solar_andes", estimated_bytes: 0 })).rejects.toBeInstanceOf(PendingValidationError);
    await expect(
      enqueue(db, { kind: "topic", item_id: "solar_andes", estimated_bytes: 0, filters: { ...ok, sources: ["google"] } }),
    ).rejects.toBeInstanceOf(PendingValidationError);
    await expect(
      enqueue(db, { kind: "topic", item_id: "solar_andes", estimated_bytes: 0, filters: { ...ok, max_results: 99 } }),
    ).rejects.toBeInstanceOf(PendingValidationError);
    expect(await listPending(db)).toEqual([]);
  });

  it("rejects free text as a document id", async () => {
    const db = await openFresh();
    await expect(enqueue(db, { kind: "doc", item_id: "how do I study quinoa", estimated_bytes: 1 })).rejects.toBeInstanceOf(
      PendingValidationError,
    );
    await expect(enqueue(db, { kind: "doc", item_id: "ok:id", estimated_bytes: -1 })).rejects.toBeInstanceOf(PendingValidationError);
  });

  it("marks a topic results_ready, but not a document", async () => {
    const db = await openFresh();
    await enqueue(db, {
      kind: "topic",
      item_id: "solar_andes",
      estimated_bytes: 0,
      filters: { languages: ["en"], sources: ["arxiv"], max_results: 5 },
    });
    await enqueue(db, { kind: "doc", item_id: "d:1", estimated_bytes: 1 });
    await markResultsReady(db, "solar_andes");
    expect((await db.get("pending_queue", ["topic", "solar_andes"]))?.status).toBe("results_ready");
    await expect(markResultsReady(db, "d:1")).rejects.toThrow();
  });

  it("marks downloaded only when the saved document verifies", async () => {
    const db = await openFresh();
    await enqueue(db, { kind: "doc", item_id: "d:1", estimated_bytes: 1 });
    await expect(markDownloaded(db, "d:1")).rejects.toThrow();
    expect((await db.get("pending_queue", ["doc", "d:1"]))?.status).toBe("pending");

    const content = "hello";
    await db.put("documents", {
      doc_id: "d:1", title: "t", source: "wikipedia", lang: "en", content_md: content,
      links: [], bytes: 5, sha256: "0".repeat(64), attribution_url: "", saved_at: "t",
    });
    await expect(markDownloaded(db, "d:1")).rejects.toThrow();

    await db.put("documents", {
      doc_id: "d:1", title: "t", source: "wikipedia", lang: "en", content_md: content,
      links: [], bytes: 5, sha256: await sha256OfText(content), attribution_url: "", saved_at: "t",
    });
    await markDownloaded(db, "d:1");
    expect((await db.get("pending_queue", ["doc", "d:1"]))?.status).toBe("downloaded");
  });

  it("is independent of telemetry consent and persists across reopen", async () => {
    const env = freshEnv();
    const db = await openFresh(env);
    await enqueue(db, { kind: "doc", item_id: "d:1", estimated_bytes: 1 });
    expect((await db.get("app_state", "consent_enabled"))?.value ?? false).toBe(false);
    db.close();
    const reopened = await openOfflineDb(env);
    expect(await listPending(reopened)).toHaveLength(1);
    await removePending(reopened, "doc", "d:1");
    expect(await listPending(reopened)).toEqual([]);
    reopened.close();
  });

  it("never reads another environment's queue", async () => {
    const a = await openFresh(freshEnv("demo"));
    const b = await openFresh(freshEnv("pilot"));
    await enqueue(a, { kind: "doc", item_id: "d:1", estimated_bytes: 1 });
    expect(await listPending(b)).toEqual([]);
  });
});
