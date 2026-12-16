import type { BrowserContext, Request } from "@playwright/test";

import { ADMIN_OVERVIEW, buildPack, planFor, routeFor, searchFor } from "./corpus";

export interface MockApi {
  /** Every `/api/**` request the page attempted, as `METHOD path`. */
  readonly calls: string[];
  /** When true the next `/api/pack/download` is aborted mid-flight, like a dropped connection. */
  abortPackDownload: boolean;
}

const json = (body: unknown, status = 200) => ({
  status,
  contentType: "application/json",
  body: JSON.stringify(body),
});

/** Serves the backend contract (S7) from fixtures. The backend is not running during E2E. */
export async function installApiMock(context: BrowserContext): Promise<MockApi> {
  const state: MockApi = { calls: [], abortPackDownload: false };
  await context.route("**/api/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.pathname.replace(/^\/api/, "");
    state.calls.push(`${request.method()} ${path}`);
    const isMultipart = (request.headers()["content-type"] ?? "").startsWith("multipart/form-data");
    const body = isMultipart ? null : (request.postDataJSON?.() as Record<string, unknown> | null);

    if (path === "/ingest/pdf") {
      return request.headers()["x-admin-key"] === "test-key"
        ? route.fulfill(
            json({ doc_id: "pdf-e2e", title: "E2E Course Notes", word_count: 321, bytes: 1024, preview: "Notes", sha256: "c".repeat(64) }),
          )
        : route.fulfill(json({ detail: "admin_key_invalid" }, 403));
    }

    if (path === "/route/suggest") {
      return route.fulfill(json(await routeFor(url.searchParams.get("start") ?? "", url.searchParams.get("goal") ?? "")));
    }
    if (path === "/pack/download") {
      if (state.abortPackDownload) return route.abort("connectionreset");
      return route.fulfill(json(await buildPack((body?.doc_ids as string[]) ?? [])));
    }
    if (path === "/search") return route.fulfill(json(searchFor(String(body?.topic_id))));
    if (path === "/pack/plan") return route.fulfill(json(await planFor((body?.doc_ids as string[]) ?? [])));
    if (path === "/admin/overview") {
      return request.headers()["x-admin-key"] === "test-key"
        ? route.fulfill(json(ADMIN_OVERVIEW))
        : route.fulfill(json({ detail: "admin_key_invalid" }, 403));
    }
    if (path === "/telemetry/sync") return route.fulfill(json({ results: [] }));
    return route.fulfill(json({ detail: "not_mocked" }, 404));
  });
  return state;
}

/** Collects every request that leaves the browser (any origin) while the returned handle is open. */
export function watchRequests(context: BrowserContext) {
  const seen: string[] = [];
  const failed: string[] = [];
  const onRequest = (r: Request) => seen.push(`${r.method()} ${r.url()}`);
  const onFailed = (r: Request) => failed.push(`${r.method()} ${r.url()}`);
  context.on("request", onRequest);
  context.on("requestfailed", onFailed);
  return {
    seen,
    failed,
    stop() {
      context.off("request", onRequest);
      context.off("requestfailed", onFailed);
    },
  };
}
