import {
  MAX_PACK_BYTES,
  OPAQUE_ID,
  SEARCH_LANGUAGES,
  SEARCH_SOURCES,
  TOPIC_IDS,
  type TopicId,
} from "../api/client";
import type { OfflineDb, PendingKind, PendingRecord, TopicFilters } from "./db";
import { sha256OfText, utf8ByteLength } from "./sha256";

/** Input rejected because it is not closed-domain data (no free text in Pending). */
export class PendingValidationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "PendingValidationError";
  }
}

export interface EnqueueInput {
  kind: PendingKind;
  /** Catalog doc id for `doc`, a `topic_id` for `topic`. */
  item_id: string;
  estimated_bytes: number;
  /** Required for `topic`: validated search filters. */
  filters?: TopicFilters;
}

function validate(input: EnqueueInput): void {
  if (!Number.isInteger(input.estimated_bytes) || input.estimated_bytes < 0 || input.estimated_bytes > MAX_PACK_BYTES) {
    throw new PendingValidationError("estimated_bytes is not valid");
  }
  if (input.kind === "doc") {
    if (!OPAQUE_ID.test(input.item_id)) throw new PendingValidationError("A document id must be a catalog id");
    return;
  }
  if (input.kind !== "topic") throw new PendingValidationError("Unsupported kind");
  if (!TOPIC_IDS.includes(input.item_id as TopicId)) throw new PendingValidationError("Unknown topic");
  const f = input.filters;
  if (!f) throw new PendingValidationError("Topic entries need search filters");
  const distinct = (list: readonly string[], allowed: readonly string[]) =>
    list.length > 0 && new Set(list).size === list.length && list.every((v) => allowed.includes(v));
  if (!distinct(f.languages, SEARCH_LANGUAGES) || !distinct(f.sources, SEARCH_SOURCES)) {
    throw new PendingValidationError("Filters must come from the closed lists");
  }
  if (!Number.isInteger(f.max_results) || f.max_results < 1 || f.max_results > 40) {
    throw new PendingValidationError("max_results must be an integer from 1 to 40");
  }
}

/**
 * Queues a document or topic. Deduplicated by `(kind, item_id)`: an existing entry is returned
 * unchanged. Stores only closed-domain data and never depends on telemetry consent.
 */
export async function enqueue(
  db: OfflineDb,
  input: EnqueueInput,
  now: () => Date = () => new Date(),
): Promise<PendingRecord> {
  validate(input);
  const tx = db.transaction("pending_queue", "readwrite");
  const existing = await tx.store.get([input.kind, input.item_id]);
  if (existing) {
    await tx.done;
    return existing;
  }
  const record: PendingRecord = {
    kind: input.kind,
    item_id: input.item_id,
    requested_at: now().toISOString(),
    estimated_bytes: input.estimated_bytes,
    status: "pending",
    ...(input.kind === "topic" && input.filters
      ? {
          filters: {
            languages: [...input.filters.languages],
            sources: [...input.filters.sources],
            max_results: input.filters.max_results,
          },
        }
      : {}),
  };
  await tx.store.put(record);
  await tx.done;
  return record;
}

/** All queued entries, oldest request first. */
export async function listPending(db: OfflineDb): Promise<PendingRecord[]> {
  const all = await db.getAll("pending_queue");
  return all.sort((a, b) => a.requested_at.localeCompare(b.requested_at) || a.item_id.localeCompare(b.item_id));
}

/** Entries not yet downloaded (the navigation badge). */
export async function pendingCount(db: OfflineDb): Promise<number> {
  return (await db.getAll("pending_queue")).filter((p) => p.status !== "downloaded").length;
}

/** A queued topic whose catalog results were retrieved. */
export async function markResultsReady(db: OfflineDb, topicId: string): Promise<void> {
  const tx = db.transaction("pending_queue", "readwrite");
  const entry = await tx.store.get(["topic", topicId]);
  if (!entry) throw new Error("Pending topic not found");
  await tx.store.put({ ...entry, status: "results_ready" });
  await tx.done;
}

/** Marks a queued document downloaded, but only when the saved copy passes SHA-256. */
export async function markDownloaded(db: OfflineDb, docId: string): Promise<void> {
  const entry = await db.get("pending_queue", ["doc", docId]);
  if (!entry) throw new Error("Pending document not found");
  const doc = await db.get("documents", docId);
  if (!doc) throw new Error("Document is not saved on this device");
  if (utf8ByteLength(doc.content_md) !== doc.bytes || (await sha256OfText(doc.content_md)) !== doc.sha256) {
    throw new Error("Saved document failed verification");
  }
  await db.put("pending_queue", { ...entry, status: "downloaded" });
}

/** Removes a queued entry (explicit user action). */
export async function removePending(db: OfflineDb, kind: PendingKind, itemId: string): Promise<void> {
  await db.delete("pending_queue", [kind, itemId]);
}
