import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { enqueue, listPending } from "../../offline";
import { makePack } from "../../test/packFixtures";
import { fakeClient, makePlan, makeSearch, renderApp } from "../../test/renderApp";

const FILTERS = { languages: ["en"], sources: ["wikipedia"], max_results: 10 };

describe("Pending", () => {
  it("shows an empty state", async () => {
    await renderApp("/pending");
    expect(await screen.findByText("Nothing is waiting.")).toBeInTheDocument();
  });

  it("lists queued items with status text and disables downloads offline", async () => {
    await renderApp("/pending", {
      online: false,
      seed: async (db) => {
        await enqueue(db, { kind: "topic", item_id: "solar_andes", estimated_bytes: 0, filters: FILTERS });
        await enqueue(db, { kind: "doc", item_id: "Peru", estimated_bytes: 4000 });
      },
    });
    expect(await screen.findByText("Solar Energy in the Andes")).toBeInTheDocument();
    expect(screen.getAllByText("Waiting for Internet")).toHaveLength(2);
    expect(screen.getByRole("button", { name: "Download All Now" })).toBeDisabled();
    for (const b of screen.getAllByRole("button", { name: /^Download Now/ })) expect(b).toBeDisabled();
  });

  it("the nav badge shows the queued count", async () => {
    await renderApp("/pending", {
      seed: async (db) => void (await enqueue(db, { kind: "doc", item_id: "Peru", estimated_bytes: 4000 })),
    });
    expect((await screen.findAllByLabelText("1 pending items")).length).toBeGreaterThan(0);
  });

  it("downloads a queued topic online and removes it once verified", async () => {
    const pack = await makePack("pack-t", [["d1", "one"], ["d2", "two"]]);
    const client = fakeClient({
      search: vi.fn(async () => makeSearch()),
      packPlan: vi.fn(async () => makePlan()),
      packDownload: vi.fn(async () => pack),
    });
    const { db } = await renderApp("/pending", {
      client,
      seed: async (db) => void (await enqueue(db, { kind: "topic", item_id: "automation_peru", estimated_bytes: 0, filters: FILTERS })),
    });
    await userEvent.click(await screen.findByRole("button", { name: /Download Now/ }));
    expect(await screen.findByText("Saved. Open it from Library.")).toBeInTheDocument();
    await waitFor(async () => expect(await listPending(db)).toEqual([]));
    expect((await db.get("packs", "pack-t"))?.status).toBe("ready");
    expect(client.search).toHaveBeenCalledWith({ topic_id: "automation_peru", languages: ["en"], sources: ["wikipedia"], max_results: 10 });
  });

  it("does not use a queued catalog ID as permission to plan or download", async () => {
    const client = fakeClient();
    const { db } = await renderApp("/pending", {
      client,
      seed: async (db) => void (await enqueue(db, { kind: "doc", item_id: "Bolivia", estimated_bytes: 0 })),
    });
    await userEvent.click(await screen.findByRole("button", { name: "Download Now Bolivia" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Guided Route");
    expect(client.packPlan).not.toHaveBeenCalled();
    expect(client.packDownload).not.toHaveBeenCalled();
    expect((await listPending(db))[0].status).toBe("pending");
  });

  it("a failed download keeps the entry pending", async () => {
    const { ApiNetworkError } = await import("../../api");
    const client = fakeClient({ search: vi.fn(async () => Promise.reject(new ApiNetworkError())) });
    const { db } = await renderApp("/pending", {
      client,
      seed: async (db) => void (await enqueue(db, { kind: "topic", item_id: "automation_peru", estimated_bytes: 0, filters: FILTERS })),
    });
    await userEvent.click(await screen.findByRole("button", { name: /Download Now/ }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Requires Internet");
    expect((await listPending(db)).length).toBe(1);
  });
});
