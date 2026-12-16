import {
  ApiError,
  TOPICS,
  type ApiClient,
  type PackPlanResponse,
  type RouteSuggestResponse,
  type SearchResponse,
  type TopicId,
} from "../../api";
import {
  downloadPack,
  enqueue,
  markResultsReady,
  removePending,
  type DownloadResult,
  type OfflineDb,
  type TopicFilters,
} from "../../offline";
import { DEFAULT_BUDGET_BYTES, DEFAULT_STUDY_MINUTES, PERU_CATALOG } from "./constants";

export interface PlanChoices {
  pinned: readonly string[];
  removed: readonly string[];
}

/** Plans a pack over the documents of a search, honoring the student's pins and exclusions. */
export function planFor(
  client: Pick<ApiClient, "packPlan">,
  search: SearchResponse,
  choices: PlanChoices = { pinned: [], removed: [] },
): Promise<PackPlanResponse> {
  return client.packPlan({
    doc_ids: search.docs.map((d) => d.doc_id),
    budget_bytes: DEFAULT_BUDGET_BYTES,
    study_minutes: DEFAULT_STUDY_MINUTES,
    pinned_ids: [...choices.pinned],
    removed_ids: [...choices.removed],
  });
}

/** Downloads and verifies the planned pack into IndexedDB (never reports success unverified). */
export function downloadPlanned(
  db: OfflineDb,
  client: Pick<ApiClient, "packDownload">,
  plan: PackPlanResponse,
  title: string,
  exactSelection = false,
): Promise<DownloadResult> {
  return downloadPack(db, client, {
    decisionId: plan.decision_id,
    docIds: plan.rl_pack.doc_ids,
    exactSelection,
    includeArxivHtml: false,
    requiredBytes: plan.rl_pack.bytes_used,
    releaseId: plan.release_id,
    title,
  });
}

/** Pending `Download Now` for a topic: search, plan, download, then drop the fulfilled entry. */
export async function downloadQueuedTopic(
  db: OfflineDb,
  client: ApiClient,
  topicId: TopicId,
  filters: TopicFilters,
): Promise<void> {
  const search = await client.search({
    topic_id: topicId,
    languages: filters.languages as never,
    sources: filters.sources as never,
    max_results: filters.max_results,
  });
  if (search.docs.length === 0) throw new Error("No readings found");
  await markResultsReady(db, topicId);
  const plan = await planFor(client, search);
  await downloadPlanned(db, client, plan, TOPICS[topicId].label);
  await removePending(db, "topic", topicId);
}

// Scope capabilities to this tab and environment, never to a global document lookup.
// Pending remains usable even if browser policy blocks session storage.
type RouteGrant = Pick<RouteSuggestResponse, "decision_id" | "release_id" | "essentials"> & {
  targets: string[];
};

function grantKey(db: OfflineDb, key: string) {
  return `${db.name}:route:${key}`;
}

function saveGrant(db: OfflineDb, key: string, grant: RouteGrant) {
  try {
    sessionStorage.setItem(grantKey(db, key), JSON.stringify(grant));
  } catch {
    // Offline reading and queueing do not require a grant.
  }
}

function readGrant(db: OfflineDb, key: string): RouteGrant | undefined {
  try {
    const raw = sessionStorage.getItem(grantKey(db, key));
    if (!raw) return;
    const grant: RouteGrant = JSON.parse(raw);
    if (
      !/^[a-f0-9]{32}$/.test(grant.decision_id) || typeof grant.release_id !== "string" || !grant.release_id ||
      !Array.isArray(grant.essentials) || grant.essentials.length !== 2 || !Array.isArray(grant.targets)
    ) return;
    if ([...grant.essentials, ...grant.targets].every(id => PERU_CATALOG.some(c => c.id === id))) return grant;
  } catch {
    return;
  }
}

export function routeGrant(route: RouteSuggestResponse): RouteGrant {
  return {
    decision_id: route.decision_id, release_id: route.release_id,
    essentials: route.essentials, targets: route.suggestions.map(s => s.id),
  };
}

export function rememberRoute(db: OfflineDb, packId: string, grant: RouteGrant) {
  saveGrant(db, `pack:${packId}`, grant);
}

export async function queueReading(db: OfflineDb, id: string, bytes: number, origin?: string | RouteSuggestResponse) {
  const entry = await enqueue(db, { kind: "doc", item_id: id, estimated_bytes: bytes });
  const grant = typeof origin === "string" ? readGrant(db, `pack:${origin}`) : origin && routeGrant(origin);
  if (grant?.targets.includes(id)) {
    saveGrant(db, `pending:${id}:${entry.requested_at}`, grant);
  }
}

export class RouteRequiredError extends Error {}

/** Guided readings require the original suggestion; other documents use the search planner. */
export async function downloadQueuedDoc(
  db: OfflineDb,
  client: ApiClient,
  docId: string,
  estimatedBytes: number,
): Promise<void> {
  if (PERU_CATALOG.some(c => c.id === docId)) {
    const entry = await db.get("pending_queue", ["doc", docId]);
    if (!entry) throw new RouteRequiredError();
    const key = `pending:${docId}:${entry.requested_at}`;
    const grant = readGrant(db, key);
    if (!grant?.targets.includes(docId)) throw new RouteRequiredError();
    const docIds = [...grant.essentials, docId].sort();
    const result = await downloadPack(db, client, {
      decisionId: grant.decision_id, releaseId: grant.release_id, docIds,
      title: "Guided Route", includeArxivHtml: false,
      requiredBytes: PERU_CATALOG.reduce((n, c) => n + (docIds.includes(c.id) ? c.bytes : 0), 0),
      exactSelection: true,
    }).catch((error: unknown) => {
      if (!(error instanceof ApiError) || error.status !== 404 || error.code !== "decision_not_found") {
        throw error;
      }
      // A new suggestion may have replaced this decision while the request was in flight.
      if (readGrant(db, key)?.decision_id === grant.decision_id) {
        try {
          sessionStorage.removeItem(grantKey(db, key));
        } catch {
          // Blocked storage must not change the recovery action or discard the queue entry.
        }
      }
      throw new RouteRequiredError();
    });
    rememberRoute(db, result.pack.pack_id, grant);
    return;
  }
  const plan = await client.packPlan({
    doc_ids: [docId],
    budget_bytes: Math.min(25_000_000, Math.max(DEFAULT_BUDGET_BYTES, estimatedBytes * 2)),
    study_minutes: DEFAULT_STUDY_MINUTES,
    pinned_ids: [],
    removed_ids: [],
  });
  await downloadPlanned(db, client, plan, docId);
}
