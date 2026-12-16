import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiNetworkError } from "../api/client";
import { cleanupDbs, openFresh } from "../test/offlineDb";
import { makePack } from "../test/packFixtures";
import {
  downloadPack,
  IntegrityError,
  PACK_CAP_BYTES,
  PackCapExceededError,
  QuotaExceededError,
  verifyPackIntegrity,
} from "./packDownloader";

afterEach(cleanupDbs);

const roomy = { estimate: async () => ({ quota: 1_000_000_000, usage: 0 }) };
const DECISION = "a".repeat(32);

function clientReturning(pack: Awaited<ReturnType<typeof makePack>>) {
  return { packDownload: vi.fn(async () => pack) };
}

function opts(extra: Record<string, unknown> = {}) {
  return {
    decisionId: DECISION,
    docIds: ["doc:1", "doc:2"],
    includeArxivHtml: false,
    requiredBytes: 1000,
    releaseId: "release-1",
    title: "Solar Energy in the Andes",
    storage: roomy,
    ...extra,
  };
}

async function seedReadyPack(db: Awaited<ReturnType<typeof openFresh>>) {
  const old = await makePack("pack-old", [["doc:1", "old content one"], ["doc:9", "old nine"]]);
  await downloadPack(db, clientReturning(old), opts({ docIds: ["doc:1", "doc:9"], releaseId: "release-0" }));
  return old;
}

describe("downloadPack", () => {
  it("verifies every file, then flips to ready and stores documents in one go", async () => {
    const db = await openFresh();
    const pack = await makePack("pack-1", [["doc:1", "# One\nhello"], ["doc:2", "# Two\nworld"]]);
    const result = await downloadPack(db, clientReturning(pack), opts());

    expect(result.status).toBe("ready");
    const stored = await db.get("packs", "pack-1");
    expect(stored).toMatchObject({
      pack_id: "pack-1",
      status: "ready",
      release_id: "release-1",
      manifest_sha256: pack.manifest_sha256,
      total_bytes: pack.total_bytes,
      doc_ids: ["doc:1", "doc:2"],
    });
    expect((await db.getAll("documents")).map((d) => d.doc_id).sort()).toEqual(["doc:1", "doc:2"]);
    const doc = await db.get("documents", "doc:1");
    expect(doc?.content_md).toBe("# One\nhello");
    expect(doc?.saved_at).toBeTruthy();
    expect((await db.get("app_state", "active_local_release"))?.value).toBe("release-1");
  });

  it("marks matching pending entries downloaded only after verification", async () => {
    const db = await openFresh();
    await db.put("pending_queue", { kind: "doc", item_id: "doc:1", requested_at: "t", estimated_bytes: 5, status: "pending" });
    await db.put("pending_queue", { kind: "doc", item_id: "doc:7", requested_at: "t", estimated_bytes: 5, status: "pending" });
    const pack = await makePack("pack-1", [["doc:1", "one"], ["doc:2", "two"]]);
    await downloadPack(db, clientReturning(pack), opts());
    expect((await db.get("pending_queue", ["doc", "doc:1"]))?.status).toBe("downloaded");
    expect((await db.get("pending_queue", ["doc", "doc:7"]))?.status).toBe("pending");
  });

  it("keeps the previous ready pack, pointers and pending when one file is corrupted", async () => {
    const db = await openFresh();
    await seedReadyPack(db);
    await db.put("pending_queue", { kind: "doc", item_id: "doc:2", requested_at: "t", estimated_bytes: 5, status: "pending" });

    const bad = await makePack("pack-new", [["doc:1", "NEW content one"], ["doc:2", "NEW content two"]]);
    bad.files[1] = { ...bad.files[1], content_md: "NEW content twX" }; // 1-char change, hash unchanged
    await expect(downloadPack(db, clientReturning(bad), opts({ releaseId: "release-2" }))).rejects.toBeInstanceOf(
      IntegrityError,
    );

    expect((await db.get("packs", "pack-old"))?.status).toBe("ready");
    expect((await db.get("packs", "pack-new"))?.status).not.toBe("ready");
    expect((await db.get("documents", "doc:1"))?.content_md).toBe("old content one");
    expect(await db.get("documents", "doc:2")).toBeUndefined();
    expect((await db.get("app_state", "active_local_release"))?.value).toBe("release-0");
    expect((await db.get("pending_queue", ["doc", "doc:2"]))?.status).toBe("pending");
  });

  it("reports which documents failed verification", async () => {
    const db = await openFresh();
    const bad = await makePack("pack-new", [["doc:1", "aaa"], ["doc:2", "bbb"]]);
    bad.files[0] = { ...bad.files[0], content_md: "aab" };
    const err = await downloadPack(db, clientReturning(bad), opts()).catch((e: unknown) => e);
    expect(err).toBeInstanceOf(IntegrityError);
    expect((err as IntegrityError).failedDocIds).toEqual(["doc:1"]);
  });

  it("rejects a manifest hash that does not match the files", async () => {
    const db = await openFresh();
    const pack = await makePack("pack-1", [["doc:1", "one"], ["doc:2", "two"]]);
    pack.manifest_sha256 = "0".repeat(64);
    await expect(downloadPack(db, clientReturning(pack), opts())).rejects.toBeInstanceOf(IntegrityError);
    expect((await db.get("packs", "pack-1"))?.status).not.toBe("ready");
    expect(await db.getAll("documents")).toEqual([]);
  });

  it("aborts on quota before any request when required > (quota - usage) * 0.85", async () => {
    const db = await openFresh();
    const client = clientReturning(await makePack("p", [["doc:1", "x"]]));
    const storage = { estimate: async () => ({ quota: 1000, usage: 100 }) }; // free 900 -> limit 765
    await expect(downloadPack(db, client, opts({ requiredBytes: 766, storage }))).rejects.toBeInstanceOf(
      QuotaExceededError,
    );
    expect(client.packDownload).not.toHaveBeenCalled();
    expect(await db.getAll("packs")).toEqual([]);
  });

  it("allows exactly the 85% limit", async () => {
    const db = await openFresh();
    const pack = await makePack("p", [["doc:1", "x"]]);
    const storage = { estimate: async () => ({ quota: 1000, usage: 100 }) };
    await expect(downloadPack(db, clientReturning(pack), opts({ requiredBytes: 765, storage }))).resolves.toBeTruthy();
  });

  it("leaves the previous pack untouched on a quota abort", async () => {
    const db = await openFresh();
    await seedReadyPack(db);
    const client = clientReturning(await makePack("p", [["doc:1", "x"]]));
    const storage = { estimate: async () => ({ quota: 10, usage: 0 }) };
    await expect(downloadPack(db, client, opts({ storage }))).rejects.toBeInstanceOf(QuotaExceededError);
    expect((await db.get("packs", "pack-old"))?.status).toBe("ready");
    expect((await db.get("documents", "doc:1"))?.content_md).toBe("old content one");
  });

  it("enforces the 25,000,000-byte cap", async () => {
    expect(PACK_CAP_BYTES).toBe(25_000_000);
    const db = await openFresh();
    const client = clientReturning(await makePack("p", [["doc:1", "x"]]));
    await expect(downloadPack(db, client, opts({ requiredBytes: 25_000_001 }))).rejects.toBeInstanceOf(
      PackCapExceededError,
    );
    expect(client.packDownload).not.toHaveBeenCalled();
  });

  it("aborts when the served pack is bigger than announced and exceeds the cap or quota", async () => {
    const db = await openFresh();
    const pack = await makePack("p", [["doc:1", "x"]]);
    pack.total_bytes = 25_000_001;
    await expect(downloadPack(db, clientReturning(pack), opts())).rejects.toBeInstanceOf(PackCapExceededError);
    expect(await db.getAll("documents")).toEqual([]);
  });

  it("keeps the previous pack and pending when the network drops mid-way", async () => {
    const db = await openFresh();
    await seedReadyPack(db);
    await db.put("pending_queue", { kind: "doc", item_id: "doc:2", requested_at: "t", estimated_bytes: 5, status: "pending" });
    const client = { packDownload: vi.fn(async () => Promise.reject(new ApiNetworkError())) };
    await expect(downloadPack(db, client, opts())).rejects.toBeInstanceOf(ApiNetworkError);
    expect((await db.getAll("packs")).map((p) => [p.pack_id, p.status])).toEqual([["pack-old", "ready"]]);
    expect((await db.get("pending_queue", ["doc", "doc:2"]))?.status).toBe("pending");
  });

  it("moves the active pointer to previous_local_release on success", async () => {
    const db = await openFresh();
    await seedReadyPack(db);
    await downloadPack(db, clientReturning(await makePack("pack-2", [["doc:2", "two"]])), opts({ releaseId: "release-2" }));
    expect((await db.get("app_state", "active_local_release"))?.value).toBe("release-2");
    expect((await db.get("app_state", "previous_local_release"))?.value).toBe("release-0");
  });
});

describe("verifyPackIntegrity", () => {
  it("passes for an untouched pack", async () => {
    const db = await openFresh();
    await downloadPack(db, clientReturning(await makePack("pack-1", [["doc:1", "one"], ["doc:2", "two"]])), opts());
    const report = await verifyPackIntegrity(db, "pack-1");
    expect(report.ok).toBe(true);
    expect(report.manifestOk).toBe(true);
    expect(report.documents.map((d) => [d.doc_id, d.ok])).toEqual([["doc:1", true], ["doc:2", true]]);
  });

  it("detects a 1-character change after save", async () => {
    const db = await openFresh();
    await downloadPack(db, clientReturning(await makePack("pack-1", [["doc:1", "one"], ["doc:2", "two"]])), opts());
    const doc = (await db.get("documents", "doc:2"))!;
    await db.put("documents", { ...doc, content_md: "twO" });
    const report = await verifyPackIntegrity(db, "pack-1");
    expect(report.ok).toBe(false);
    expect(report.documents.find((d) => d.doc_id === "doc:2")?.ok).toBe(false);
    expect(report.documents.find((d) => d.doc_id === "doc:1")?.ok).toBe(true);
  });

  it("flags a missing document and an unknown pack", async () => {
    const db = await openFresh();
    await downloadPack(db, clientReturning(await makePack("pack-1", [["doc:1", "one"], ["doc:2", "two"]])), opts());
    await db.delete("documents", "doc:1");
    const report = await verifyPackIntegrity(db, "pack-1");
    expect(report.ok).toBe(false);
    expect(report.documents[0]).toMatchObject({ doc_id: "doc:1", ok: false, reason: "missing" });
    await expect(verifyPackIntegrity(db, "nope")).rejects.toThrow();
  });
});
