import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { createPrivatePdfStore } from "../../offline";
import { createMemoryOpfs } from "../../test/memoryOpfs";
import { renderApp } from "../../test/renderApp";
import { OBJECT_URL_TTL_MS } from "./MyPdfs";

const HEAD = [0x25, 0x50, 0x44, 0x46, 0x2d];
const pdf = (size = 2048) => {
  const bytes = new Uint8Array(size).fill(0x20);
  bytes.set(HEAD);
  return new Blob([bytes], { type: "application/pdf" });
};

afterEach(() => {
  vi.restoreAllMocks();
});

function memoryStore() {
  return createPrivatePdfStore("demo", { storage: createMemoryOpfs(), now: () => new Date("2026-12-16T10:00:00Z") });
}

describe("Library: My PDFs", () => {
  it("shows an empty state", async () => {
    await renderApp("/library", { privatePdfs: memoryStore() });
    expect(await screen.findByRole("heading", { name: "My PDFs" })).toBeInTheDocument();
    expect(await screen.findByText("No private PDFs yet.")).toBeInTheDocument();
  });

  it("lists name, size and saved date", async () => {
    const store = memoryStore();
    await store.save(pdf(2048), "Week 1 notes.pdf");
    await renderApp("/library", { privatePdfs: store });
    const item = (await screen.findByText("Week 1 notes.pdf")).closest("li")!;
    expect(within(item).getByText(/2\.0 KB/)).toBeInTheDocument();
    expect(within(item).getByText(/Saved Dec 16, 2026/)).toBeInTheDocument();
    expect(within(item).getByRole("button", { name: "Open Week 1 notes.pdf" })).toBeInTheDocument();
    expect(within(item).getByRole("button", { name: "Delete Week 1 notes.pdf" })).toBeInTheDocument();
  });

  it("keeps a very long name inside the card", async () => {
    const store = memoryStore();
    const name = `${"very-long-course-notes-".repeat(8)}.pdf`;
    await store.save(pdf(), name);
    await renderApp("/library", { privatePdfs: store });
    expect((await screen.findByText(name)).className).toContain("break-words");
  });

  it("opens the PDF in a new window through a revocable object URL", async () => {
    const store = memoryStore();
    await store.save(pdf(), "a.pdf");
    const win = { location: { href: "" }, close: vi.fn() };
    const open = vi.spyOn(window, "open").mockReturnValue(win as unknown as Window);
    const create = vi.fn(() => "blob:quipu-test");
    const revoke = vi.fn();
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: create, revokeObjectURL: revoke }));
    const realSetTimeout = globalThis.setTimeout;
    let revokeTimer: (() => void) | null = null;
    vi.spyOn(globalThis, "setTimeout").mockImplementation(((fn: () => void, ms?: number, ...rest: unknown[]) => {
      if (ms === OBJECT_URL_TTL_MS) {
        revokeTimer = fn;
        return 0 as unknown as ReturnType<typeof setTimeout>;
      }
      return realSetTimeout(fn, ms, ...rest);
    }) as typeof setTimeout);
    await renderApp("/library", { privatePdfs: store });
    await userEvent.click(await screen.findByRole("button", { name: "Open a.pdf" }));
    await waitFor(() => expect(win.location.href).toBe("blob:quipu-test"));
    expect(open).toHaveBeenCalled();
    expect(revoke).not.toHaveBeenCalled();
    expect(revokeTimer).not.toBeNull();
    revokeTimer!();
    expect(revoke).toHaveBeenCalledWith("blob:quipu-test");
  });

  it("says so when the browser blocks the window", async () => {
    const store = memoryStore();
    await store.save(pdf(), "a.pdf");
    vi.spyOn(window, "open").mockReturnValue(null);
    await renderApp("/library", { privatePdfs: store });
    await userEvent.click(await screen.findByRole("button", { name: "Open a.pdf" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Your browser blocked the PDF window.");
  });

  it("deletes after a confirmation step", async () => {
    const store = memoryStore();
    await store.save(pdf(), "a.pdf");
    await renderApp("/library", { privatePdfs: store });
    await userEvent.click(await screen.findByRole("button", { name: "Delete a.pdf" }));
    await userEvent.click(screen.getByRole("button", { name: "Keep a.pdf" }));
    expect(await store.list()).toHaveLength(1);
    await userEvent.click(screen.getByRole("button", { name: "Delete a.pdf" }));
    await userEvent.click(screen.getByRole("button", { name: "Confirm delete a.pdf" }));
    expect(await screen.findByText("No private PDFs yet.")).toBeInTheDocument();
    expect(await store.list()).toHaveLength(0);
  });

  it("shows an error state when the files cannot be read", async () => {
    const store = memoryStore();
    vi.spyOn(store, "list").mockRejectedValue(new Error("boom"));
    await renderApp("/library", { privatePdfs: store });
    expect(await screen.findByText("Could not open your private PDFs")).toBeInTheDocument();
  });

  it("says when the browser cannot keep private files", async () => {
    await renderApp("/library", { privatePdfs: createPrivatePdfStore("demo", { storage: null }) });
    expect(await screen.findByText("Private PDFs are not available in this browser.")).toBeInTheDocument();
  });

  it("works offline", async () => {
    const store = memoryStore();
    await store.save(pdf(), "a.pdf");
    await renderApp("/library", { privatePdfs: store, online: false });
    expect(await screen.findByRole("button", { name: "Open a.pdf" })).toBeEnabled();
  });

  it("keeps the existing pack list working next to My PDFs", async () => {
    await renderApp("/library", { privatePdfs: memoryStore() });
    expect(await screen.findByText("No saved packs yet.")).toBeInTheDocument();
  });
});
