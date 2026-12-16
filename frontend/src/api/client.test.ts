import { describe, expect, it, vi } from "vitest";

import {
  ApiError,
  ApiNetworkError,
  ClientValidationError,
  createApiClient,
  EVENT_TYPES,
  INTERACTION_ORIGINS,
  MAX_PDF_BYTES,
  OUTCOMES,
  SEARCH_SOURCES,
  TOPICS,
  TOPIC_IDS,
} from "./client";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json" },
  });
}

function setup(response: Response | (() => Response) = jsonResponse({})) {
  const fetchFn = vi.fn(async (_url: RequestInfo | URL, _init?: RequestInit) =>
    typeof response === "function" ? response() : response.clone(),
  );
  const client = createApiClient({ fetch: fetchFn as unknown as typeof fetch });
  const last = () => {
    const [url, init] = fetchFn.mock.calls.at(-1)!;
    return { url: String(url), init: init ?? {} };
  };
  return { client, fetchFn, last };
}

describe("closed lists", () => {
  it("exports the five topics with their English labels", () => {
    expect(TOPIC_IDS).toEqual([
      "automation_peru",
      "lake_titicaca_water",
      "quinoa_frost_altiplano",
      "solar_andes",
      "offline_ml_education",
    ]);
    expect(TOPICS.automation_peru.label).toBe("Automation in Peru");
    expect(TOPICS.lake_titicaca_water.label).toBe("Lake Titicaca Water Quality");
    expect(TOPICS.quinoa_frost_altiplano.label).toBe("Quinoa Frost in the Altiplano");
    expect(TOPICS.solar_andes.label).toBe("Solar Energy in the Andes");
    expect(TOPICS.offline_ml_education.label).toBe("Offline Learning in Rural Schools");
  });

  it("exports the backend enums verbatim", () => {
    expect([...EVENT_TYPES]).toEqual(["open_attempt", "pending_add", "pack_verified", "sync_retry"]);
    expect([...INTERACTION_ORIGINS]).toEqual([
      "article_link",
      "suggested_list",
      "search_local",
      "pending_queue",
    ]);
    expect([...OUTCOMES]).toEqual(["opened_local", "opened_network", "missing_offline", "integrity_error"]);
    expect([...SEARCH_SOURCES]).toEqual([
      "wikipedia",
      "wikibooks",
      "arxiv",
      "alicia",
      "la_referencia",
      "doaj",
      "crossref",
    ]);
  });
});

describe("requests", () => {
  it("health returns the body on 200 and on a 503 health body", async () => {
    const body = { status: "ok", app_version: "1.0.0", active_release: "r1", catalog_version: "c1", db_ok: true, connectors_mode: "live" };
    const ok = setup(jsonResponse(body));
    expect(await ok.client.health()).toEqual(body);
    expect(ok.last().url).toBe("/api/health");

    const down = { ...body, status: "unavailable", active_release: null };
    const bad = setup(jsonResponse(down, 503));
    expect((await bad.client.health()).status).toBe("unavailable");
  });

  it("manifestLatest sends client_version and optional env as query", async () => {
    const { client, last } = setup(jsonResponse({ release_id: "r1" }));
    await client.manifestLatest({ clientVersion: "1.0.0", env: "demo" });
    expect(last().url).toBe("/api/manifest/latest?client_version=1.0.0&env=demo");
    await client.manifestLatest({ clientVersion: "1.2.3" });
    expect(last().url).toBe("/api/manifest/latest?client_version=1.2.3");
    await expect(client.manifestLatest({ clientVersion: "v1" })).rejects.toBeInstanceOf(ClientValidationError);
  });

  it("search posts only the four closed-domain fields", async () => {
    const { client, last } = setup(jsonResponse({ topic_id: "solar_andes", docs: [] }));
    await client.search({
      topic_id: "solar_andes",
      languages: ["en", "es"],
      sources: ["wikipedia", "arxiv"],
      max_results: 10,
    });
    const { url, init } = last();
    expect(url).toBe("/api/search");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual({
      topic_id: "solar_andes",
      languages: ["en", "es"],
      sources: ["wikipedia", "arxiv"],
      max_results: 10,
    });
    expect(new Headers(init.headers).get("content-type")).toBe("application/json");
  });

  it("search rejects anything outside the closed lists without calling the network", async () => {
    const { client, fetchFn } = setup();
    const base = { topic_id: "solar_andes", languages: ["en"], sources: ["wikipedia"], max_results: 5 } as const;
    const bad: unknown[] = [
      { ...base, topic_id: "free text query" },
      { ...base, languages: [] },
      { ...base, languages: ["fr"] },
      { ...base, languages: ["en", "en"] },
      { ...base, sources: ["google"] },
      { ...base, sources: [] },
      { ...base, max_results: 0 },
      { ...base, max_results: 41 },
      { ...base, max_results: 2.5 },
      { ...base, query: "extra field" },
    ];
    for (const input of bad) {
      await expect(client.search(input as never)).rejects.toBeInstanceOf(ClientValidationError);
    }
    expect(fetchFn).not.toHaveBeenCalled();
  });

  it("packPlan and packDownload post the documented bodies", async () => {
    const { client, last } = setup(jsonResponse({}));
    await client.packPlan({ doc_ids: ["a", "b"], budget_bytes: 1000, study_minutes: 30, pinned_ids: ["a"], removed_ids: [] });
    expect(last().url).toBe("/api/pack/plan");
    expect(JSON.parse(last().init.body as string)).toEqual({
      doc_ids: ["a", "b"],
      budget_bytes: 1000,
      study_minutes: 30,
      pinned_ids: ["a"],
      removed_ids: [],
    });
    await client.packDownload({ decision_id: "a".repeat(32), doc_ids: ["a"], include_arxiv_html: false });
    expect(last().url).toBe("/api/pack/download");
    expect(JSON.parse(last().init.body as string)).toEqual({
      decision_id: "a".repeat(32),
      doc_ids: ["a"],
      include_arxiv_html: false,
    });
  });

  it("serializes ID sets in canonical order without changing local ranking", async () => {
    const { client, last } = setup(jsonResponse({}));
    const doc_ids = ["Peru", "Lake_Titicaca", "Chile", "Bolivia"];
    const pinned_ids = ["Peru", "Chile"];
    const removed_ids = ["Lake_Titicaca", "Bolivia"];
    await client.packPlan({ doc_ids, pinned_ids, removed_ids, budget_bytes: 20000, study_minutes: 30 });
    expect(JSON.parse(last().init.body as string)).toMatchObject({
      doc_ids: ["Bolivia", "Chile", "Lake_Titicaca", "Peru"],
      pinned_ids: ["Chile", "Peru"], removed_ids: ["Bolivia", "Lake_Titicaca"],
    });
    await client.packDownload({ decision_id: "a".repeat(32), doc_ids, include_arxiv_html: false });
    expect(JSON.parse(last().init.body as string).doc_ids).toEqual(["Bolivia", "Chile", "Lake_Titicaca", "Peru"]);
    expect(doc_ids).toEqual(["Peru", "Lake_Titicaca", "Chile", "Bolivia"]);
    expect(pinned_ids).toEqual(["Peru", "Chile"]);
    expect(removed_ids).toEqual(["Lake_Titicaca", "Bolivia"]);
  });

  it("packPlan / packDownload validate budgets, pins and decision ids", async () => {
    const { client, fetchFn } = setup();
    await expect(
      client.packPlan({ doc_ids: ["a"], budget_bytes: 25_000_001, study_minutes: 30, pinned_ids: [], removed_ids: [] }),
    ).rejects.toBeInstanceOf(ClientValidationError);
    await expect(
      client.packPlan({ doc_ids: ["a"], budget_bytes: 10, study_minutes: 30, pinned_ids: ["zzz"], removed_ids: [] }),
    ).rejects.toBeInstanceOf(ClientValidationError);
    await expect(
      client.packDownload({ decision_id: "not-a-decision", doc_ids: ["a"], include_arxiv_html: true }),
    ).rejects.toBeInstanceOf(ClientValidationError);
    expect(fetchFn).not.toHaveBeenCalled();
  });

  it("routeSuggest sends catalog ids and k as query and refuses free text", async () => {
    const { client, last } = setup(jsonResponse({}));
    await client.routeSuggest({ start: "start:id", goal: "goal.id", k: 5 });
    expect(last().url).toBe("/api/route/suggest?start=start%3Aid&goal=goal.id&k=5");
    await expect(client.routeSuggest({ start: "two words", goal: "g" })).rejects.toBeInstanceOf(
      ClientValidationError,
    );
    await expect(client.routeSuggest({ start: "s", goal: "g", k: 15 })).rejects.toBeInstanceOf(
      ClientValidationError,
    );
  });

  it("telemetrySync posts consent_version and at most 500 events", async () => {
    const { client, last, fetchFn } = setup(jsonResponse({ results: [] }));
    await client.telemetrySync({ consent_version: "v1", events: [] });
    expect(last().url).toBe("/api/telemetry/sync");
    expect(JSON.parse(last().init.body as string)).toEqual({ consent_version: "v1", events: [] });
    const ev = {
      event_id: "e",
      decision_id: "d",
      session_token: "s",
      local_seq: 1,
      elapsed_ms: 0,
      event_type: "open_attempt",
      doc_id: "x",
      interaction_origin: "article_link",
      is_online: true,
      outcome: "opened_local",
    } as const;
    await expect(
      client.telemetrySync({ consent_version: "v1", events: Array.from({ length: 501 }, () => ev) }),
    ).rejects.toBeInstanceOf(ClientValidationError);
    await expect(
      client.telemetrySync({ consent_version: "bad version", events: [] }),
    ).rejects.toBeInstanceOf(ClientValidationError);
    expect(fetchFn).toHaveBeenCalledTimes(1);
  });

  it("admin calls pass the key per call as X-Admin-Key and never store it", async () => {
    const { client, last } = setup(
      jsonResponse({ status: "ok", app_version: "1", active_release: null, catalog_version: null, db_ok: true, connectors_mode: "live" }),
    );
    await client.adminOverview("k-123");
    expect(last().url).toBe("/api/admin/overview");
    expect(new Headers(last().init.headers).get("X-Admin-Key")).toBe("k-123");
    await client.adminCtRun("k-123", "poisoned_batch");
    expect(last().url).toBe("/api/admin/ct/run");
    expect(JSON.parse(last().init.body as string)).toEqual({ mode: "poisoned_batch" });
    await client.adminRollout("k-123", { target_release_id: "r2", expected_active_release: "r1", reason: "ok" });
    expect(last().url).toBe("/api/admin/rollout");
    await client.adminRollback("k-123", { target_release_id: "r1", expected_active_release: null, reason: "bad batch" });
    expect(last().url).toBe("/api/admin/rollback");
    expect(JSON.parse(last().init.body as string)).toEqual({
      target_release_id: "r1",
      expected_active_release: null,
      reason: "bad batch",
    });
    // A call without a key must not reuse the earlier one.
    await client.health();
    expect(new Headers(last().init.headers).get("X-Admin-Key")).toBeNull();
    expect(JSON.stringify(client)).not.toContain("k-123");
  });

  it("public calls never send an admin key or credentials", async () => {
    const { client, last } = setup(
      jsonResponse({ status: "ok", app_version: "1", active_release: null, catalog_version: null, db_ok: true, connectors_mode: "live" }),
    );
    await client.health();
    expect(last().init.credentials).toBeUndefined();
    expect(new Headers(last().init.headers).get("X-Admin-Key")).toBeNull();
  });

  it("honours a configurable base URL", async () => {
    const fetchFn = vi.fn(async (_url: RequestInfo | URL) => jsonResponse({ status: "ok" }));
    const client = createApiClient({ baseUrl: "https://api.example.test/api/", fetch: fetchFn as never });
    await client.health();
    expect(String(fetchFn.mock.calls[0][0])).toBe("https://api.example.test/api/health");
  });
});

describe("errors", () => {
  it("carries HTTP status and the backend detail code", async () => {
    const { client } = setup(jsonResponse({ detail: "no_active_release" }, 503));
    const err = await client.packPlan({ doc_ids: ["a"], budget_bytes: 1, study_minutes: 1, pinned_ids: [], removed_ids: [] }).catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).status).toBe(503);
    expect((err as ApiError).code).toBe("no_active_release");
  });

  it("maps decision_not_found, admin and 422 location/type details", async () => {
    const nf = setup(jsonResponse({ detail: "decision_not_found" }, 404));
    const e1 = (await nf.client
      .packDownload({ decision_id: "a".repeat(32), doc_ids: ["a"], include_arxiv_html: false })
      .catch((e: unknown) => e)) as ApiError;
    expect([e1.status, e1.code]).toEqual([404, "decision_not_found"]);

    const adm = setup(jsonResponse({ detail: "admin_key_invalid" }, 403));
    const e2 = (await adm.client.adminOverview("bad").catch((e: unknown) => e)) as ApiError;
    expect([e2.status, e2.code]).toEqual([403, "admin_key_invalid"]);

    const val = setup(jsonResponse({ detail: [{ loc: ["body", "doc_ids"], type: "too_short" }] }, 422));
    const e3 = (await val.client
      .packDownload({ decision_id: "a".repeat(32), doc_ids: ["a"], include_arxiv_html: false })
      .catch((e: unknown) => e)) as ApiError;
    expect(e3.status).toBe(422);
    expect(e3.code).toBe("validation_error");
    expect(e3.issues).toEqual([{ loc: ["body", "doc_ids"], type: "too_short" }]);
  });

  it("keeps a null code when the error body is not JSON", async () => {
    const { client } = setup(new Response("oops", { status: 502 }));
    const err = (await client.adminOverview("k").catch((e: unknown) => e)) as ApiError;
    expect(err.status).toBe(502);
    expect(err.code).toBeNull();
  });

  it("wraps fetch failures as ApiNetworkError", async () => {
    const fetchFn = vi.fn(async () => {
      throw new TypeError("Failed to fetch");
    });
    const client = createApiClient({ fetch: fetchFn as never });
    await expect(client.health()).rejects.toBeInstanceOf(ApiNetworkError);
  });
});

describe("ingestPdf (editorial upload)", () => {
  const pdfBytes = (extra = 10) => new Uint8Array([0x25, 0x50, 0x44, 0x46, 0x2d, ...new Array(extra).fill(0x20)]);
  const pdf = (extra = 10) => new Blob([pdfBytes(extra)], { type: "application/pdf" });
  const ingested = {
    doc_id: "pdf-1",
    title: "Course notes",
    word_count: 120,
    bytes: 2048,
    preview: "Course notes",
    sha256: "a".repeat(64),
  };

  it("exports the backend 10 MB limit", () => {
    expect(MAX_PDF_BYTES).toBe(10 * 1024 * 1024);
  });

  it("posts multipart `file` with the admin key and no manual content type", async () => {
    const { client, last } = setup(jsonResponse(ingested));
    const result = await client.ingestPdf("typed-key", pdf(), "notes.pdf");
    expect(result).toEqual(ingested);
    const { url, init } = last();
    expect(url).toBe("/api/ingest/pdf");
    expect(init.method).toBe("POST");
    const headers = init.headers as Record<string, string>;
    expect(headers["X-Admin-Key"]).toBe("typed-key");
    expect(Object.keys(headers).map((h) => h.toLowerCase())).not.toContain("content-type");
    expect(init.body).toBeInstanceOf(FormData);
    const file = (init.body as FormData).get("file") as File;
    expect(file.name).toBe("notes.pdf");
    expect(file.size).toBe(pdfBytes().length);
  });

  it("rejects 10 MB + 1 byte before any request", async () => {
    const { client, fetchFn } = setup(jsonResponse(ingested));
    const big = new Blob([new Uint8Array(MAX_PDF_BYTES + 1).fill(0x20)]);
    await expect(client.ingestPdf("k", big, "big.pdf")).rejects.toMatchObject({ name: "PdfValidationError", reason: "too_large" });
    expect(fetchFn).not.toHaveBeenCalled();
  });

  it("accepts exactly 10 MB", async () => {
    const { client, fetchFn } = setup(jsonResponse(ingested));
    const bytes = new Uint8Array(MAX_PDF_BYTES).fill(0x20);
    bytes.set(pdfBytes(0));
    await client.ingestPdf("k", new Blob([bytes]), "ok.pdf");
    expect(fetchFn).toHaveBeenCalledTimes(1);
  });

  it("rejects a file that does not start with %PDF- before any request", async () => {
    const { client, fetchFn } = setup(jsonResponse(ingested));
    const fake = new Blob(["MZ not a pdf at all"], { type: "application/pdf" });
    await expect(client.ingestPdf("k", fake, "x.pdf")).rejects.toMatchObject({ name: "PdfValidationError", reason: "not_pdf" });
    expect(fetchFn).not.toHaveBeenCalled();
  });

  it("rejects an empty file", async () => {
    const { client, fetchFn } = setup(jsonResponse(ingested));
    await expect(client.ingestPdf("k", new Blob([]), "x.pdf")).rejects.toBeInstanceOf(ClientValidationError);
    expect(fetchFn).not.toHaveBeenCalled();
  });

  it("types the backend errors", async () => {
    for (const [status, code] of [
      [401, "admin_key_required"],
      [403, "admin_key_invalid"],
      [413, "file_too_large"],
      [400, "invalid_pdf"],
      [422, "pdf_without_extractable_text"],
    ] as const) {
      const { client } = setup(jsonResponse({ detail: code }, status));
      await expect(client.ingestPdf("k", pdf(), "n.pdf")).rejects.toMatchObject({ status, code });
    }
  });

  it("wraps a network failure", async () => {
    const fetchFn = vi.fn(async () => {
      throw new TypeError("offline");
    });
    const client = createApiClient({ fetch: fetchFn as unknown as typeof fetch });
    await expect(client.ingestPdf("k", pdf(), "n.pdf")).rejects.toBeInstanceOf(ApiNetworkError);
  });

  it("does not send the admin key on any other request", async () => {
    const { client, last } = setup(jsonResponse({ status: "ok" }));
    await client.health();
    expect((last().init.headers as Record<string, string>)["X-Admin-Key"]).toBeUndefined();
  });
});
