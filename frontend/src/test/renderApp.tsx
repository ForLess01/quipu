import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";

import { AppRoutes } from "../app/AppRoutes";
import { createServices, ServicesProvider, type Services } from "../app/services";
import type {
  AdminOverviewResponse,
  ApiClient,
  PackPlanResponse,
  SearchResponse,
} from "../api";
import { createPrivatePdfStore, type OfflineDb, type PrivatePdfStore } from "../offline";
import { createMemoryOpfs } from "./memoryOpfs";
import { freshEnv, openFresh } from "./offlineDb";

export function setOnline(online: boolean): void {
  Object.defineProperty(window.navigator, "onLine", { value: online, configurable: true });
}

export function fakeClient(overrides: Partial<Record<keyof ApiClient, unknown>> = {}): ApiClient {
  const reject = (name: string) => vi.fn(async () => Promise.reject(new Error(`unexpected ${name}`)));
  const base: Record<string, unknown> = {};
  for (const name of [
    "health",
    "manifestLatest",
    "search",
    "packPlan",
    "packDownload",
    "routeSuggest",
    "telemetrySync",
    "adminOverview",
    "adminCtRun",
    "adminRollout",
    "adminRollback",
    "ingestPdf",
  ]) {
    base[name] = reject(name);
  }
  return { ...base, ...overrides } as unknown as ApiClient;
}

export interface Rendered {
  db: OfflineDb;
  services: Services;
  env: string;
  privatePdfs: PrivatePdfStore;
}

/** Renders the whole app at `path` with a fresh database and a fake backend client. */
export async function renderApp(
  path: string,
  options: {
    client?: ApiClient;
    online?: boolean;
    seed?: (db: OfflineDb) => Promise<void>;
    /** Defaults to an in-memory private file system. */
    privatePdfs?: PrivatePdfStore;
  } = {},
): Promise<Rendered> {
  setOnline(options.online ?? true);
  const env = freshEnv("ui");
  const db = await openFresh(env);
  if (options.seed) await options.seed(db);
  const privatePdfs = options.privatePdfs ?? createPrivatePdfStore(env, { storage: createMemoryOpfs() });
  const services = createServices({
    env,
    client: options.client ?? fakeClient(),
    openDb: async () => db,
    privatePdfs,
  });
  render(
    <ServicesProvider value={services}>
      <MemoryRouter initialEntries={[path]}>
        <AppRoutes />
      </MemoryRouter>
    </ServicesProvider>,
  );
  return { db, services, env, privatePdfs };
}

export function makeSearch(): SearchResponse {
  return {
    topic_id: "automation_peru",
    source_mode: "live",
    source_status: [{ source: "wikipedia", status: "live" }],
    docs: [
      { doc_id: "d1", title: "RPA in Peru Banking", source: "alicia", lang: "es", url: null, rel_score: 0.9, cluster_id: 0, topic_index: 0, bytes: 8000 },
      { doc_id: "d2", title: "Industrial automation", source: "wikipedia", lang: "en", url: "https://example.test/d2", rel_score: 0.8, cluster_id: 1, topic_index: 1, bytes: 11000 },
      { doc_id: "d3", title: "Robotics survey", source: "arxiv", lang: "en", url: null, rel_score: 0.7, cluster_id: 1, topic_index: 1, bytes: 28000 },
    ],
    nmf_topics: [
      { topic_index: 0, top_words: ["banking", "peru"], doc_count: 1 },
      { topic_index: 1, top_words: ["automation", "robots"], doc_count: 2 },
    ],
    clusters: [],
    hierarchy_tree: {
      size: 3,
      distance: 2,
      children: [{ doc_id: "d1" }, { size: 2, distance: 1, children: [{ doc_id: "d2" }, { doc_id: "d3" }] }],
    },
    svd_2d: [
      { doc_id: "d1", x: 0.1, y: 0.2 },
      { doc_id: "d2", x: -0.3, y: 0.4 },
      { doc_id: "d3", x: 0.5, y: -0.1 },
    ],
  };
}

export function makePlan(): PackPlanResponse {
  return {
    decision_id: "a".repeat(32),
    release_id: "v1.0.0",
    rl_pack: { doc_ids: ["d1", "d2"], bytes_used: 19000 },
    greedy_baseline: { doc_ids: ["d1", "d3"], bytes_used: 36000 },
    metrics_comparison: {
      rl_utility: 11.5,
      greedy_utility: 10.2,
      topics_cov: { rl: 2, greedy: 1 },
      sources_cov: { rl: 2, greedy: 2 },
      bytes_saved: 17000,
    },
  };
}

export function makeOverview(): AdminOverviewResponse {
  const release = (id: string, status: string) => ({
    release_id: id,
    parent_release_id: null,
    status,
    catalog_version: "c1",
    artifact_sha256: "f".repeat(64),
    gate_decision: "PROPOSE_PILOT",
    decision_reason: "ok",
    metrics: {},
    created_at: "2026-12-01T00:00:00Z",
    promoted_at: null,
  });
  return {
    active_release: release("v1.1.0", "active"),
    candidate_release: null,
    rollback_target: release("v1.0.0", "archived"),
    batches: [
      { batch_id: "b1", window_start: "t0", window_end: "t1", received_count: 100, accepted_count: 90, duplicate_count: 4, rule_excluded_count: 3, iforest_quarantined: 3, candidate_release: null },
    ],
    releases: [release("v1.1.0", "active"), release("v1.0.0", "archived")],
    quarantine_stats: { pending: 1, accepted: 90, excluded_rule: 3, quarantined_iforest: 3 },
    pipelines: [{ name: "ct", runs: 2, last_run_at: null }],
  };
}
