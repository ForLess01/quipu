import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { listNotes, listPending, sha256OfText, utf8ByteLength, type OfflineDb } from "../../offline";
import { renderApp } from "../../test/renderApp";

async function seed(db: OfflineDb, over: { source?: string; links?: string[]; content?: string } = {}) {
  const content = over.content ?? "# Lake Titicaca\n\nA **big** lake.\n\n- one\n- two\n\n<script>alert(1)</script>";
  await db.put("documents", {
    doc_id: "d1", title: "Lake Titicaca", source: over.source ?? "wikipedia", lang: "en", content_md: content,
    links: over.links ?? ["Peru", "Atlantis"], bytes: utf8ByteLength(content), sha256: await sha256OfText(content),
    attribution_url: "https://en.wikipedia.org/wiki/Lake_Titicaca", saved_at: "t",
  });
  const c2 = "Peru article";
  await db.put("documents", {
    doc_id: "Peru", title: "Peru", source: "wikipedia", lang: "en", content_md: c2, links: [],
    bytes: utf8ByteLength(c2), sha256: await sha256OfText(c2), attribution_url: "", saved_at: "t",
  });
  await db.put("packs", {
    pack_id: "p1", title: "P", release_id: "v1", status: "ready", total_bytes: 1, manifest_sha256: "x",
    created_at: "t", doc_ids: ["d1", "Peru"],
  });
}

describe("Reader", () => {
  it("renders content without injecting raw HTML, with attribution and the license", async () => {
    await renderApp("/reader/p1/d1", { seed: (db) => seed(db) });
    expect(await screen.findByRole("heading", { level: 2, name: "Lake Titicaca" })).toBeInTheDocument();
    expect(document.querySelector("script")).toBeNull();
    expect(screen.getByText(/<script>alert\(1\)<\/script>/)).toBeInTheDocument();
    expect(screen.getByText(/CC BY-SA 4\.0/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /en\.wikipedia\.org/ })).toHaveAttribute(
      "href",
      "https://en.wikipedia.org/wiki/Lake_Titicaca",
    );
  });

  it("uses reading typography and the Sans/Serif toggle", async () => {
    await renderApp("/reader/p1/d1", { seed: (db) => seed(db) });
    const article = await screen.findByRole("article");
    expect(article).toHaveClass("max-w-prose");
    expect(article.style.lineHeight).toBe("1.72");
    await userEvent.click(screen.getByRole("button", { name: "Serif" }));
    expect(screen.getByRole("button", { name: "Serif" })).toHaveAttribute("aria-pressed", "true");
    expect(article).toHaveClass("font-reading");
  });

  it("labels links Saved or Requires Internet and queues unsaved ones from a dialog", async () => {
    const { db } = await renderApp("/reader/p1/d1", { seed: (db) => seed(db) });
    expect(await screen.findByRole("link", { name: /Peru/ })).toHaveAttribute("href", "/reader/p1/Peru");
    expect(screen.getByText("Saved")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /Atlantis/ }));
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent("not saved on this device");
    await userEvent.click(screen.getByRole("button", { name: "Save to Pending Queue" }));
    await waitFor(async () => expect((await listPending(db)).map((p) => p.item_id)).toEqual(["Atlantis"]));
  });

  it("labels inline content links Requires Internet and queues Wikipedia articles by their catalog link id", async () => {
    const content =
      "See [the lake](https://en.wikipedia.org/wiki/Lake_Titicaca) and [a site](https://example.org/page).";
    const { db } = await renderApp("/reader/p1/d1", { seed: (db) => seed(db, { content, links: [] }) });
    const article = await screen.findByRole("article");
    expect(article.querySelector("a")).toBeNull();
    expect(article).toHaveTextContent("Requires Internet");

    await userEvent.click(screen.getByRole("button", { name: /the lake/ }));
    expect(await screen.findByRole("dialog")).toHaveTextContent("not saved on this device");
    await userEvent.click(screen.getByRole("button", { name: "Save to Pending Queue" }));
    await waitFor(async () => expect((await listPending(db)).map((p) => p.item_id)).toEqual(["Lake_Titicaca"]));
    await userEvent.click(screen.getByRole("button", { name: "Close" }));

    await userEvent.click(screen.getByRole("button", { name: /a site/ }));
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent("outside the Quipu catalog");
    expect(screen.queryByRole("button", { name: "Save to Pending Queue" })).toBeNull();
    expect(screen.getByRole("link", { name: /Open original/ })).toHaveAttribute("href", "https://example.org/page");
    expect(await listPending(db)).toHaveLength(1);
  });

  it("does not turn an arbitrary Wikipedia title into a queue ID", async () => {
    const content = "[Outside](https://en.wikipedia.org/wiki/Unlisted)";
    const { db } = await renderApp("/reader/p1/d1", { seed: (db) => seed(db, { content }) });
    await userEvent.click(await screen.findByRole("button", { name: /Outside/ }));
    expect(await screen.findByRole("dialog")).toHaveTextContent("outside the Quipu catalog");
    expect(await listPending(db)).toEqual([]);
  });

  it("shows only the abstract notice for ALICIA documents", async () => {
    await renderApp("/reader/p1/d1", { seed: (db) => seed(db, { source: "alicia" }) });
    expect(await screen.findByText(/Abstract only/)).toBeInTheDocument();
  });

  it("saves, lists and deletes Study Notes locally", async () => {
    const { db } = await renderApp("/reader/p1/d1", { seed: (db) => seed(db) });
    await userEvent.type(await screen.findByRole("textbox", { name: "Write a study note" }), "remember this");
    await userEvent.click(screen.getByRole("button", { name: "Save Note" }));
    expect(await screen.findByText("remember this")).toBeInTheDocument();
    expect((await listNotes(db, "d1")).map((n) => n.body)).toEqual(["remember this"]);
    await userEvent.click(screen.getByRole("button", { name: "Delete note" }));
    await waitFor(async () => expect(await listNotes(db, "d1")).toEqual([]));
  });

  it("shows an error when the reading is not saved on this device", async () => {
    await renderApp("/reader/p1/missing");
    expect(await screen.findByRole("alert")).toHaveTextContent("not saved on this device");
  });
});
