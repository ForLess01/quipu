import { act, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ApiError } from "../../api";
import { listPending } from "../../offline";
import { makePack } from "../../test/packFixtures";
import { fakeClient, makePlan, makeSearch, renderApp } from "../../test/renderApp";

function client(extra: Record<string, unknown> = {}) {
  return fakeClient({
    search: vi.fn(async () => makeSearch()),
    packPlan: vi.fn(async () => makePlan()),
    ...extra,
  });
}

describe("Planner", () => {
  it("shows the human summary, chips, cards and storage meter", async () => {
    await renderApp("/planner/automation_peru", { client: client() });
    expect(await screen.findByText("2 readings · 2 subtopics · ~13 min · 2 sources")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "banking · peru" })).toBeInTheDocument();
    expect(screen.getByText("RPA in Peru Banking")).toBeInTheDocument();
    expect(screen.getByText("19.0 KB / 250.0 KB")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "AI Inspector: OFF" })).toBeInTheDocument();
    expect(screen.queryByText("Q-Learning vs Greedy Top-N")).toBeNull();
  });

  it("filters cards by subtopic chip", async () => {
    await renderApp("/planner/automation_peru", { client: client() });
    await screen.findByText("RPA in Peru Banking");
    await userEvent.click(screen.getByRole("button", { name: "automation · robots" }));
    expect(screen.queryByText("RPA in Peru Banking")).toBeNull();
    expect(screen.getByText("Robotics survey")).toBeInTheDocument();
  });

  it("Pin as Essential and Exclude re-plan with the choices", async () => {
    const c = client();
    await renderApp("/planner/automation_peru", { client: c });
    await screen.findByText("RPA in Peru Banking");
    const card = screen.getByText("Robotics survey").closest("li")!;
    await userEvent.click(within(card).getByRole("button", { name: /Pin as Essential/ }));
    await waitFor(() =>
      expect(c.packPlan).toHaveBeenLastCalledWith(expect.objectContaining({ pinned_ids: ["d3"], removed_ids: [] })),
    );
    const card1 = screen.getByText("RPA in Peru Banking").closest("li")!;
    await userEvent.click(within(card1).getByRole("button", { name: /Exclude/ }));
    await waitFor(() =>
      expect(c.packPlan).toHaveBeenLastCalledWith(expect.objectContaining({ pinned_ids: ["d3"], removed_ids: ["d1"] })),
    );
  });

  it("AI Inspector ON shows the comparison and collapses", async () => {
    await renderApp("/planner/automation_peru", { client: client() });
    await screen.findByText("RPA in Peru Banking");
    await userEvent.click(screen.getByRole("button", { name: "AI Inspector: OFF" }));
    expect(screen.getByText("Q-Learning vs Greedy Top-N")).toBeInTheDocument();
    expect(screen.getByText("Knowledge Map (SVD 2D)")).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Compare" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "SVD 2D" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Topics" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Download Offline Pack" })).toBeEnabled();
    await userEvent.click(screen.getByRole("button", { name: "Collapse AI Inspector" }));
    expect(screen.queryByText("Q-Learning vs Greedy Top-N")).toBeNull();
  });

  it("maps no_active_release to plain English", async () => {
    const c = client({ packPlan: vi.fn(async () => Promise.reject(new ApiError(503, "no_active_release"))) });
    await renderApp("/planner/automation_peru", { client: c });
    expect(await screen.findByRole("alert")).toHaveTextContent("No model release is active yet");
  });

  it("shows an empty state when there are no readings", async () => {
    const c = client({ search: vi.fn(async () => ({ ...makeSearch(), docs: [] })) });
    await renderApp("/planner/automation_peru", { client: c });
    expect(await screen.findByText("No readings found for this topic.")).toBeInTheDocument();
  });

  it("offline: asks for Internet and saves the topic to Pending", async () => {
    const c = client();
    const { db } = await renderApp("/planner/automation_peru", { client: c, online: false });
    expect(await screen.findByText(/Requires Internet/)).toBeInTheDocument();
    expect(c.search).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole("button", { name: "Save Topic to Pending" }));
    await waitFor(async () => expect((await listPending(db)).length).toBe(1));
  });

  it("while searching, names the sources of the request and waits 3 s before the slow-source message", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true, toFake: ["setTimeout", "clearTimeout"] });
    try {
      const search = vi.fn(() => new Promise<never>(() => {}));
      await renderApp("/planner/automation_peru", { client: client({ search }) });
      expect(await screen.findByText("Finding readings…")).toBeInTheDocument();
      const sources = (search.mock.calls[0] as unknown as [{ sources: string[] }])[0].sources;
      expect(sources).toEqual(["wikipedia", "wikibooks", "arxiv", "alicia", "la_referencia", "doaj", "crossref"]);
      expect(screen.getByText("Asking Wikipedia, Wikibooks, arXiv and 4 more sources")).toBeInTheDocument();
      expect(screen.queryByText(/Still waiting on slower sources/)).toBeNull();
      await act(async () => {
        vi.advanceTimersByTime(3000);
      });
      expect(
        screen.getByText("Still waiting on slower sources. You will get results within 6 seconds, even if some sources do not answer."),
      ).toBeInTheDocument();
    } finally {
      vi.useRealTimers();
    }
  });

  it("rejects an unknown topic id without calling the server", async () => {
    const c = client();
    await renderApp("/planner/not-a-topic", { client: c });
    expect(await screen.findByRole("alert")).toHaveTextContent("Unknown topic");
    expect(c.search).not.toHaveBeenCalled();
  });

  it("downloads, then shows Ready Offline and Open Reader only after verification", async () => {
    const pack = await makePack("pack-1", [["d1", "first reading"], ["d2", "second reading"]]);
    const packDownload = vi.fn(async () => pack);
    const { db } = await renderApp("/planner/automation_peru", { client: client({ packDownload }) });
    await screen.findByText("RPA in Peru Banking");
    expect(screen.queryByText("Ready Offline")).toBeNull();
    await userEvent.click(screen.getByRole("button", { name: "Download Offline Pack" }));
    expect(await screen.findByText("Ready Offline")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open Reader" })).toHaveAttribute("href", "/reader/pack-1/d1");
    expect((await db.get("packs", "pack-1"))?.status).toBe("ready");
  });

  it("a tampered download never shows Ready Offline", async () => {
    const pack = await makePack("pack-2", [["d1", "first"], ["d2", "second"]]);
    pack.files[0].content_md = "tampered";
    const { db } = await renderApp("/planner/automation_peru", {
      client: client({ packDownload: vi.fn(async () => pack) }),
    });
    await screen.findByText("RPA in Peru Banking");
    await userEvent.click(screen.getByRole("button", { name: "Download Offline Pack" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Integrity Mismatch");
    expect(screen.queryByText("Ready Offline")).toBeNull();
    expect(screen.queryByRole("link", { name: "Open Reader" })).toBeNull();
    expect(await db.count("documents")).toBe(0);
  });
});
