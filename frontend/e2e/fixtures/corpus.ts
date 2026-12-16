import { manifestSha256, sha256OfText, utf8ByteLength } from "../../src/offline/sha256";
import type {
  AdminOverviewResponse,
  PackDownloadResponse,
  PackFile,
  PackPlanResponse,
  RouteSuggestResponse,
  SearchResponse,
} from "../../src/api/client";

/** Hex digest of arbitrary text, reusing the app's own SHA-256 helper (never re-implemented here). */
export const hashText = sha256OfText;

/** Catalog ids used by the Guided Route (Peru -> Lake Titicaca). */
export const ROUTE_ESSENTIALS = ["Peru", "Andes", "Lake_Titicaca", "Inca_Empire", "Agriculture"] as const;
/** A catalog link that is NOT in the pack, so the Reader shows it as `Requires Internet`. */
export const OFFLINE_LINK_ID = "Bolivia";
export const OFFLINE_LINK_LABEL = "Bolivia";

const TITLES: Record<string, string> = {
  Peru: "Peru",
  Andes: "Andes",
  Lake_Titicaca: "Lake Titicaca",
  Inca_Empire: "Inca Empire",
  Agriculture: "Agriculture",
  Machu_Picchu: "Machu Picchu",
};

/** Deterministic English article of roughly 4.4 KB that ends with a unique marker sentence. */
export function articleFor(id: string): string {
  const title = TITLES[id] ?? id.replace(/_/g, " ");
  const paras: string[] = [`# ${title}`, ""];
  for (let i = 1; i <= 9; i++) {
    let p = `Section ${i} of the ${title} reading explains one idea that a student can study without a connection. `;
    p += `It describes people, places and daily practice in plain sentences, and it repeats the key terms so they are easy to review later. `;
    p += `Short paragraphs keep the line length comfortable on a small screen and make the text simple to scan.`;
    if (id === "Peru" && i === 2) {
      p += ` The neighbouring country of [${OFFLINE_LINK_LABEL}](https://en.wikipedia.org/wiki/${OFFLINE_LINK_ID}) shares the lake and part of the plateau.`;
    }
    paras.push(p, "");
  }
  paras.push(`The reading about ${title} ends here. END-OF-${id}`);
  return paras.join("\n");
}

async function fileFor(id: string): Promise<PackFile> {
  const content_md = articleFor(id);
  return {
    doc_id: id,
    title: TITLES[id] ?? id.replace(/_/g, " "),
    source: "wikipedia",
    lang: "en",
    content_md,
    links: id === "Peru" ? [OFFLINE_LINK_ID] : [],
    sha256: await sha256OfText(content_md),
    bytes: utf8ByteLength(content_md),
    attribution_url: `https://en.wikipedia.org/wiki/${id}`,
  };
}

/** Builds a pack whose `sha256`, `bytes` and `manifest_sha256` come from the app's own algorithm. */
export async function buildPack(docIds: readonly string[]): Promise<PackDownloadResponse> {
  const files = await Promise.all(docIds.map(fileFor));
  const manifest = await manifestSha256(files);
  return {
    pack_id: `pack-${manifest.slice(0, 16)}`,
    manifest_sha256: manifest,
    total_bytes: files.reduce((n, f) => n + f.bytes, 0),
    files,
  };
}

export async function decisionIdFor(seed: string): Promise<string> {
  return (await sha256OfText(`decision:${seed}`)).slice(0, 32);
}

const RELEASE = "rel-2026-01";

export async function routeFor(start: string, goal: string): Promise<RouteSuggestResponse> {
  const essentials =
    start === "Peru" && goal === "Lake_Titicaca" ? [...ROUTE_ESSENTIALS] : [start, goal].filter((v, i, a) => a.indexOf(v) === i);
  return {
    decision_id: await decisionIdFor(`route:${start}:${goal}`),
    release_id: RELEASE,
    essentials,
    suggestions: [
      { id: "Bolivia", reason: "shares the lake", score_norm: 0.8, bytes: 4503 },
      { id: "Machu_Picchu", reason: "major Inca site", score_norm: 0.6, bytes: 4316 },
    ],
  };
}

const SEARCH_DOCS = ["Peru", "Andes", "Lake_Titicaca", "Inca_Empire", "Agriculture", "Machu_Picchu"];

export function searchFor(topicId: string): SearchResponse {
  return {
    topic_id: topicId,
    source_mode: "live",
    source_status: [{ source: "wikipedia", status: "live" }],
    docs: SEARCH_DOCS.map((id, i) => ({
      doc_id: id,
      title: TITLES[id] ?? id,
      source: "wikipedia",
      lang: "en",
      url: `https://en.wikipedia.org/wiki/${id}`,
      rel_score: 1 - i * 0.1,
      cluster_id: i % 2,
      topic_index: i % 2,
      bytes: 4400 + i * 10,
    })),
    nmf_topics: [
      { topic_index: 0, top_words: ["lake", "water"], doc_count: 3 },
      { topic_index: 1, top_words: ["inca", "history"], doc_count: 3 },
    ],
    clusters: [
      { cluster_id: 0, size: 3, doc_ids: ["Peru", "Lake_Titicaca", "Agriculture"] },
      { cluster_id: 1, size: 3, doc_ids: ["Andes", "Inca_Empire", "Machu_Picchu"] },
    ],
    hierarchy_tree: {},
    svd_2d: SEARCH_DOCS.map((id, i) => ({ doc_id: id, x: i / 5 - 0.5, y: ((i * 7) % 5) / 5 - 0.5 })),
  };
}

export async function planFor(docIds: string[]): Promise<PackPlanResponse> {
  const picked = docIds.slice(0, 4);
  return {
    decision_id: await decisionIdFor(`plan:${picked.join(",")}`),
    release_id: RELEASE,
    rl_pack: { doc_ids: picked, bytes_used: picked.length * 4400 },
    greedy_baseline: { doc_ids: docIds.slice(0, 3), bytes_used: Math.min(3, docIds.length) * 4400 },
    metrics_comparison: {
      rl_utility: 0.9,
      greedy_utility: 0.8,
      topics_cov: { rl: 2, greedy: 1 },
      sources_cov: { rl: 1, greedy: 1 },
      bytes_saved: 1200,
    },
  };
}

const release = (id: string, status: string) => ({
  release_id: id,
  parent_release_id: null,
  status,
  catalog_version: "1.0.0",
  artifact_sha256: "a".repeat(64),
  gate_decision: "promoted",
  decision_reason: "all gates passed",
  metrics: {},
  created_at: "2026-01-01T00:00:00Z",
  promoted_at: "2026-01-02T00:00:00Z",
});

export const ADMIN_OVERVIEW: AdminOverviewResponse = {
  active_release: release("v1.0.0", "active"),
  candidate_release: null,
  rollback_target: release("v0.9.0", "rollback_target"),
  batches: [
    {
      batch_id: "batch-001",
      window_start: "2026-01-01T00:00:00Z",
      window_end: "2026-01-02T00:00:00Z",
      received_count: 120,
      accepted_count: 100,
      duplicate_count: 10,
      rule_excluded_count: 6,
      iforest_quarantined: 4,
      candidate_release: null,
    },
  ],
  releases: [release("v1.0.0", "active"), release("v0.9.0", "rollback_target")],
  quarantine_stats: { pending: 3, accepted: 100, excluded_rule: 6, quarantined_iforest: 4 },
  pipelines: [{ name: "nightly-refresh", runs: 12, last_run_at: "2026-01-02T00:00:00Z" }],
};
