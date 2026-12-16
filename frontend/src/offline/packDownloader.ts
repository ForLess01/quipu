import type { ApiClient, PackDownloadResponse } from "../api/client";
import { MAX_PACK_BYTES } from "../api/client";
import type { DocumentRecord, OfflineDb, PackRecord } from "./db";
import { manifestSha256, sha256OfText, utf8ByteLength } from "./sha256";

/** Hard cap on one pack (docs/12:48). */
export const PACK_CAP_BYTES = MAX_PACK_BYTES;
/** Share of the free quota a pack may use (docs/06:190). */
export const QUOTA_SAFETY_FACTOR = 0.85;

/** The requested pack does not fit in the free storage quota. */
export class QuotaExceededError extends Error {
  constructor(
    readonly requiredBytes: number,
    readonly availableBytes: number,
  ) {
    super("Not enough free storage for this pack");
    this.name = "QuotaExceededError";
  }
}

/** The pack is bigger than the 25,000,000-byte cap. */
export class PackCapExceededError extends Error {
  constructor(readonly requiredBytes: number) {
    super("This pack is larger than the 25 MB limit");
    this.name = "PackCapExceededError";
  }
}

/** One or more files (or the manifest) did not match their SHA-256. */
export class IntegrityError extends Error {
  constructor(
    readonly failedDocIds: string[],
    readonly manifestMismatch: boolean,
  ) {
    super("Integrity check failed");
    this.name = "IntegrityError";
  }
}

export interface StorageEstimator {
  estimate(): Promise<{ quota?: number; usage?: number }>;
}

export interface DownloadOptions {
  decisionId: string;
  docIds: string[];
  /** Guided requests already include every mandatory reading. */
  exactSelection?: boolean;
  includeArxivHtml: boolean;
  /** Bytes the pack is expected to need, from the plan (`rl_pack.bytes_used`). */
  requiredBytes: number;
  /** Release the plan was made for; becomes the active local release on success. */
  releaseId: string;
  title?: string;
  /** Defaults to `navigator.storage`; when neither exists only the cap is enforced. */
  storage?: StorageEstimator;
  now?: () => Date;
}

export interface DownloadResult {
  status: "ready";
  pack: PackRecord;
}

async function assertFits(requiredBytes: number, storage: StorageEstimator | undefined): Promise<void> {
  if (requiredBytes > PACK_CAP_BYTES) throw new PackCapExceededError(requiredBytes);
  const estimator = storage ?? (typeof navigator !== "undefined" ? navigator.storage : undefined);
  if (!estimator?.estimate) return;
  const { quota, usage } = await estimator.estimate();
  if (typeof quota !== "number") return;
  const available = quota - (usage ?? 0);
  if (requiredBytes > available * QUOTA_SAFETY_FACTOR) throw new QuotaExceededError(requiredBytes, available);
}

async function verifyResponse(pack: PackDownloadResponse): Promise<{ failed: string[]; manifestOk: boolean }> {
  const failed: string[] = [];
  for (const file of pack.files) {
    const ok =
      utf8ByteLength(file.content_md) === file.bytes && (await sha256OfText(file.content_md)) === file.sha256;
    if (!ok) failed.push(file.doc_id);
  }
  const sum = pack.files.reduce((n, f) => n + f.bytes, 0);
  const manifestOk = sum === pack.total_bytes && (await manifestSha256(pack.files)) === pack.manifest_sha256;
  return { failed, manifestOk };
}

/**
 * Atomic download protocol (docs/06:190-193): quota and cap check, `preparing` record, per-file
 * SHA-256 against the manifest, then documents + `ready` + pointers + Pending `downloaded` in
 * one transaction only when 100% match. Any failure leaves earlier packs and Pending untouched.
 */
export async function downloadPack(
  db: OfflineDb,
  client: Pick<ApiClient, "packDownload">,
  options: DownloadOptions,
): Promise<DownloadResult> {
  const now = options.now ?? (() => new Date());
  await assertFits(options.requiredBytes, options.storage);

  const response = await client.packDownload({
    decision_id: options.decisionId,
    doc_ids: options.docIds,
    include_arxiv_html: options.includeArxivHtml,
  });
  await assertFits(Math.max(options.requiredBytes, response.total_bytes), options.storage);
  if (options.exactSelection) {
    const ids = new Set(response.files.map(f => f.doc_id));
    const missing = options.docIds.filter(id => !ids.has(id));
    if (missing.length || response.files.length !== options.docIds.length) {
      throw new IntegrityError(missing, true);
    }
  }

  const existing = await db.get("packs", response.pack_id);
  if (existing?.status === "ready") throw new Error("This pack is already saved");

  const record: PackRecord = {
    pack_id: response.pack_id,
    title: options.title ?? response.pack_id,
    release_id: options.releaseId,
    status: "preparing",
    total_bytes: response.total_bytes,
    manifest_sha256: response.manifest_sha256,
    created_at: now().toISOString(),
    doc_ids: response.files.map((f) => f.doc_id),
  };
  await db.put("packs", record);

  const { failed, manifestOk } = await verifyResponse(response);
  if (failed.length > 0 || !manifestOk) {
    await db.put("packs", { ...record, status: "partial" });
    throw new IntegrityError(failed, !manifestOk);
  }

  const savedAt = now().toISOString();
  const documents: DocumentRecord[] = response.files.map((f) => ({
    doc_id: f.doc_id,
    title: f.title,
    source: f.source,
    lang: f.lang,
    content_md: f.content_md,
    links: [...f.links],
    bytes: f.bytes,
    sha256: f.sha256,
    attribution_url: f.attribution_url,
    saved_at: savedAt,
  }));
  const ready: PackRecord = { ...record, status: "ready" };

  const tx = db.transaction(["packs", "documents", "app_state", "pending_queue"], "readwrite");
  const activeRow = await tx.objectStore("app_state").get("active_local_release");
  const previousActive = typeof activeRow?.value === "string" ? activeRow.value : null;
  for (const doc of documents) tx.objectStore("documents").put(doc);
  tx.objectStore("packs").put(ready);
  if (previousActive !== options.releaseId) {
    tx.objectStore("app_state").put({ key: "previous_local_release", value: previousActive });
  }
  tx.objectStore("app_state").put({ key: "active_local_release", value: options.releaseId });
  for (const doc of documents) {
    const entry = await tx.objectStore("pending_queue").get(["doc", doc.doc_id]);
    if (entry) tx.objectStore("pending_queue").put({ ...entry, status: "downloaded" });
  }
  await tx.done;
  return { status: "ready", pack: ready };
}

export interface DocumentIntegrity {
  doc_id: string;
  ok: boolean;
  reason?: "missing" | "hash_mismatch" | "size_mismatch";
}

export interface PackIntegrityReport {
  pack_id: string;
  /** True only when every document and the manifest hash match. */
  ok: boolean;
  manifestOk: boolean;
  documents: DocumentIntegrity[];
}

/** Recomputes SHA-256 over the stored documents of a pack (Library: Verify Integrity). */
export async function verifyPackIntegrity(db: OfflineDb, packId: string): Promise<PackIntegrityReport> {
  const pack = await db.get("packs", packId);
  if (!pack) throw new Error("Pack not found");
  const documents: DocumentIntegrity[] = [];
  const present: DocumentRecord[] = [];
  for (const docId of pack.doc_ids) {
    const doc = await db.get("documents", docId);
    if (!doc) {
      documents.push({ doc_id: docId, ok: false, reason: "missing" });
      continue;
    }
    present.push(doc);
    if (utf8ByteLength(doc.content_md) !== doc.bytes) {
      documents.push({ doc_id: docId, ok: false, reason: "size_mismatch" });
    } else if ((await sha256OfText(doc.content_md)) !== doc.sha256) {
      documents.push({ doc_id: docId, ok: false, reason: "hash_mismatch" });
    } else {
      documents.push({ doc_id: docId, ok: true });
    }
  }
  const manifestOk =
    present.length === pack.doc_ids.length && (await manifestSha256(present)) === pack.manifest_sha256;
  return {
    pack_id: packId,
    ok: manifestOk && documents.every((d) => d.ok),
    manifestOk,
    documents,
  };
}
