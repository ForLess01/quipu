import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ApiError, TOPICS, TOPIC_IDS } from "../../api";
import { listPending, sha256OfText, utf8ByteLength } from "../../offline";
import { makePack } from "../../test/packFixtures";
import { fakeClient, renderApp, setOnline } from "../../test/renderApp";
import { downloadQueuedDoc, queueReading, RouteRequiredError } from "../shared/pipeline";

async function seedDoc(db: Parameters<NonNullable<Parameters<typeof renderApp>[1]>["seed"] & {}>[0]) {
  const content = "Quinoa frost protection in the Altiplano";
  await db.put("documents", {
    doc_id: "q1", title: "Quinoa", source: "wikipedia", lang: "en", content_md: content, links: [],
    bytes: utf8ByteLength(content), sha256: await sha256OfText(content), attribution_url: "", saved_at: "t",
  });
  await db.put("packs", {
    pack_id: "p1", title: "P", release_id: "v1", status: "ready", total_bytes: 1, manifest_sha256: "x",
    created_at: "t", doc_ids: ["q1"],
  });
}

describe("Explore", () => {
  it("shows the three entries and the separate Add Course PDF entry", async () => {
    await renderApp("/explore");
    expect(screen.getByRole("heading", { name: "Search Local Library" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Search by Topic" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Guided Route" })).toBeInTheDocument();
    for (const id of TOPIC_IDS) expect(screen.getByRole("link", { name: new RegExp(TOPICS[id].label) })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Add Course PDF" })).toBeInTheDocument();
    expect(screen.queryByLabelText("Choose PDF")).toBeNull();
  });

  it("local search ranks saved readings and never calls the network", async () => {
    const client = fakeClient();
    await renderApp("/explore", { client, seed: seedDoc });
    await userEvent.type(screen.getByRole("searchbox", { name: "Search saved readings" }), "quinoa frost");
    await userEvent.click(screen.getByRole("button", { name: "Search" }));
    const hit = await screen.findByRole("link", { name: /Quinoa\s*Wikipedia/ });
    expect(hit).toHaveAttribute("href", "/reader/p1/q1");
    for (const fn of Object.values(client)) expect(fn).not.toHaveBeenCalled();
  });

  it("shows an empty state for a local search without matches", async () => {
    await renderApp("/explore", { seed: seedDoc });
    await userEvent.type(screen.getByRole("searchbox", { name: "Search saved readings" }), "volcano");
    await userEvent.click(screen.getByRole("button", { name: "Search" }));
    expect(await screen.findByText("No saved readings match your search.")).toBeInTheDocument();
  });

  it("offline: topics are saved to Pending and network actions say Requires Internet", async () => {
    await renderApp("/explore", { online: false });
    expect(screen.queryAllByRole("link", { name: new RegExp(TOPICS.automation_peru.label) })).toHaveLength(0);
    await userEvent.click(screen.getByRole("button", { name: new RegExp(TOPICS.automation_peru.label) }));
    expect(await screen.findByText(/Saved to Pending/)).toBeInTheDocument();
    expect(screen.getAllByText(/Requires Internet/).length).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: "Suggest Route" })).toBeDisabled();
  });

  it("offline topic save stores a closed-domain Pending entry", async () => {
    const { db } = await renderApp("/explore", { online: false });
    await userEvent.click(screen.getByRole("button", { name: new RegExp(TOPICS.solar_andes.label) }));
    await waitFor(async () => expect((await listPending(db)).map((p) => p.item_id)).toEqual(["solar_andes"]));
  });

  it("guided route sends only catalog ids and lists suggestions", async () => {
    const routeSuggest = vi.fn(async () => ({
      decision_id: "b".repeat(32), release_id: "v1", essentials: ["Peru", "Lake_Titicaca"],
      suggestions: [{ id: "Andes", reason: "x", score_norm: 1, bytes: 4194 }],
    }));
    const pack = await makePack("route", [["Andes", "Andes"], ["Lake_Titicaca", "Lake"], ["Peru", "Peru"]]);
    const client = fakeClient({ routeSuggest, packDownload: vi.fn(async () => pack) });
    const { db } = await renderApp("/explore", { client });
    await userEvent.selectOptions(screen.getByLabelText("Start"), "Peru");
    await userEvent.selectOptions(screen.getByLabelText("Goal"), "Lake_Titicaca");
    await userEvent.click(screen.getByRole("button", { name: "Suggest Route" }));
    expect(await screen.findByText("Suggested next")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save to Pending Queue" })).toBeInTheDocument();
    expect(routeSuggest).toHaveBeenCalledWith({ start: "Peru", goal: "Lake_Titicaca", k: 5 });
    expect(within(screen.getByRole("heading", { name: "Guided Route" }).closest("section")!).getByRole("button", { name: "Download Offline Pack" })).toBeEnabled();
    await userEvent.click(screen.getByRole("button", { name: "Save to Pending Queue" }));
    await screen.findByText("Saved to Pending");
    await downloadQueuedDoc(db, client, "Andes", 4194);
    expect(client.packDownload).toHaveBeenCalledWith({
      decision_id: "b".repeat(32), doc_ids: ["Andes", "Lake_Titicaca", "Peru"], include_arxiv_html: false,
    });
    expect((await listPending(db))[0].status).toBe("downloaded");
  });

  it("queues a linked suggestion offline and verifies it under the original route decision", async () => {
    const decision_id = "b".repeat(32);
    const route = {
      decision_id, release_id: "v1", essentials: ["Peru", "Lake_Titicaca"],
      suggestions: [{ id: "Bolivia", reason: "route", score_norm: 1, bytes: 4503 }],
    };
    const readings: Array<[string, string]> = [["Lake_Titicaca", "Lake"], ["Peru", "Peru"]];
    const first = await makePack("initial", readings);
    first.files[0].links = ["Peru", "Bolivia"];
    const missing = await makePack("missing", readings);
    const complete = await makePack("complete", [["Bolivia", "Bolivia"], ...readings]);
    const corrupt = await makePack("corrupt", [["Bolivia", "Bolivia"], ...readings]);
    corrupt.files[0].content_md = "modified";
    const packDownload = vi.fn().mockResolvedValueOnce(first).mockResolvedValueOnce(missing)
      .mockResolvedValueOnce(corrupt).mockResolvedValueOnce(complete);
    const client = fakeClient({ routeSuggest: vi.fn(async () => route), packDownload });
    const { db } = await renderApp("/explore", { client });
    await userEvent.selectOptions(screen.getByLabelText("Start"), "Peru");
    await userEvent.selectOptions(screen.getByLabelText("Goal"), "Lake_Titicaca");
    await userEvent.click(screen.getByRole("button", { name: "Suggest Route" }));
    await userEvent.click(await screen.findByRole("button", { name: "Download Offline Pack" }));
    const reader = await screen.findByRole("link", { name: "Open Reader" });
    setOnline(false);
    await userEvent.click(reader);
    expect(await screen.findByRole("link", { name: /Peru/ })).toHaveTextContent("Saved");
    await userEvent.click(screen.getByRole("button", { name: /Bolivia/ }));
    await userEvent.click(screen.getByRole("button", { name: "Save to Pending Queue" }));
    await screen.findByText("Saved to Pending");
    expect(await listPending(db)).toMatchObject([{ item_id: "Bolivia", status: "pending" }]);
    expect(packDownload).toHaveBeenCalledTimes(1);
    setOnline(true);
    for (const pack of [missing, corrupt]) {
      await expect(downloadQueuedDoc(db, client, "Bolivia", 0)).rejects.toThrow("Integrity check failed");
      expect((await listPending(db))[0].status).toBe("pending");
      expect(await db.get("documents", "Bolivia")).toBeUndefined();
      expect((await db.get("packs", pack.pack_id))?.status).not.toBe("ready");
    }
    await downloadQueuedDoc(db, client, "Bolivia", 0);
    expect(client.packPlan).not.toHaveBeenCalled();
    expect(packDownload).toHaveBeenLastCalledWith({
      decision_id, doc_ids: ["Bolivia", "Lake_Titicaca", "Peru"], include_arxiv_html: false,
    });
    expect((await listPending(db))[0].status).toBe("downloaded");
    expect((await db.get("packs", "complete"))?.status).toBe("ready");
  });

  const suggestedRoute = {
    decision_id: "b".repeat(32), release_id: "v1", essentials: ["Peru", "Lake_Titicaca"],
    suggestions: [{ id: "Bolivia", reason: "route", score_norm: 1, bytes: 4503 }],
  };

  it("requires a new route after an expired decision without retrying it or dropping Pending", async () => {
    const packDownload = vi.fn().mockRejectedValue(new ApiError(404, "decision_not_found"));
    const client = fakeClient({ packDownload });
    const { db } = await renderApp("/explore", { client });
    await queueReading(db, "Bolivia", 4503, suggestedRoute);
    await expect(downloadQueuedDoc(db, client, "Bolivia", 4503)).rejects.toBeInstanceOf(RouteRequiredError);
    await expect(downloadQueuedDoc(db, client, "Bolivia", 4503)).rejects.toBeInstanceOf(RouteRequiredError);
    expect(packDownload).toHaveBeenCalledTimes(1);
    expect(client.packPlan).not.toHaveBeenCalled();
    expect(await listPending(db)).toMatchObject([{ item_id: "Bolivia", status: "pending" }]);
  });

  it("preserves a replacement decision and propagates unrelated download errors", async () => {
    const { db } = await renderApp("/explore");
    await queueReading(db, "Bolivia", 4503, suggestedRoute);
    const replacement = { ...suggestedRoute, decision_id: "c".repeat(32) };
    const unrelated = new ApiError(404, "other");
    const packDownload = vi.fn().mockImplementationOnce(async () => {
      await queueReading(db, "Bolivia", 4503, replacement);
      throw new ApiError(404, "decision_not_found");
    }).mockRejectedValue(unrelated);
    const client = fakeClient({ packDownload });
    await expect(downloadQueuedDoc(db, client, "Bolivia", 4503)).rejects.toBeInstanceOf(RouteRequiredError);
    await expect(downloadQueuedDoc(db, client, "Bolivia", 4503)).rejects.toBe(unrelated);
    expect(packDownload).toHaveBeenLastCalledWith(expect.objectContaining({ decision_id: replacement.decision_id }));
    expect(client.packPlan).not.toHaveBeenCalled();
    expect((await listPending(db))[0].status).toBe("pending");
  });

  it("maps a route error to plain English", async () => {
    const routeSuggest = vi.fn(async () => Promise.reject(new ApiError(422, "route_not_in_catalog")));
    await renderApp("/explore", { client: fakeClient({ routeSuggest }) });
    await userEvent.selectOptions(screen.getByLabelText("Start"), "Peru");
    await userEvent.selectOptions(screen.getByLabelText("Goal"), "Lima");
    await userEvent.click(screen.getByRole("button", { name: "Suggest Route" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Choose two different articles");
  });
});
