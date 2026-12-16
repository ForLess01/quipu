import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { manifestSha256, sha256OfText, utf8ByteLength, type OfflineDb } from "../../offline";
import { renderApp } from "../../test/renderApp";

async function seedPack(db: OfflineDb, packId = "p1", status: "ready" | "partial" | "preparing" = "ready") {
  const docs = await Promise.all(
    ["alpha text", "beta text"].map(async (c, i) => ({
      doc_id: `${packId}-d${i}`, title: `Doc ${packId} ${i}`, source: "wikipedia", lang: "en", content_md: c, links: [],
      bytes: utf8ByteLength(c), sha256: await sha256OfText(c), attribution_url: "", saved_at: "t",
    })),
  );
  if (status === "ready") for (const d of docs) await db.put("documents", d);
  await db.put("packs", {
    pack_id: packId, title: `Pack ${packId}`, release_id: "v1", status, total_bytes: 20,
    manifest_sha256: await manifestSha256(docs), created_at: "2026-12-16T00:00:00Z", doc_ids: docs.map((d) => d.doc_id),
  });
  return docs;
}

describe("Library", () => {
  it("shows an empty state", async () => {
    await renderApp("/library");
    expect(await screen.findByText("No saved packs yet.")).toBeInTheDocument();
  });

  it("lists a ready pack with its readings opening in the reader", async () => {
    await renderApp("/library", { seed: async (db) => void (await seedPack(db)) });
    expect(await screen.findByText("Pack p1")).toBeInTheDocument();
    expect(screen.getByText("Ready Offline")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Doc p1 0/ })).toHaveAttribute("href", "/reader/p1/p1-d0");
  });

  it("never lists an incomplete download as Ready Offline or openable", async () => {
    await renderApp("/library", {
      seed: async (db) => {
        await seedPack(db, "bad", "partial");
        await seedPack(db, "prep", "preparing");
      },
    });
    expect(await screen.findByText("Pack bad")).toBeInTheDocument();
    expect(screen.getAllByText("Incomplete download")).toHaveLength(2);
    expect(screen.queryByText("Ready Offline")).toBeNull();
    expect(screen.queryByRole("link", { name: /Doc bad/ })).toBeNull();
    expect(screen.queryByRole("link", { name: /Open Reader/ })).toBeNull();
    expect(screen.queryByRole("button", { name: /Verify Integrity/ })).toBeNull();
  });

  it("verifies integrity and reports a verified pack", async () => {
    await renderApp("/library", { seed: async (db) => void (await seedPack(db)) });
    await userEvent.click(await screen.findByRole("button", { name: "Verify Integrity (SHA-256)" }));
    expect(await screen.findByText("Integrity verified")).toBeInTheDocument();
  });

  it("reports Integrity Mismatch after a one-character change", async () => {
    await renderApp("/library", {
      seed: async (db) => {
        const docs = await seedPack(db);
        await db.put("documents", { ...docs[0], content_md: "alpha texT" });
      },
    });
    await userEvent.click(await screen.findByRole("button", { name: "Verify Integrity (SHA-256)" }));
    expect(await screen.findByText("Integrity Mismatch")).toBeInTheDocument();
    expect(screen.queryByText("Integrity verified")).toBeNull();
    // A pack that failed verification is no longer labelled Ready Offline.
    expect(screen.queryByText("Ready Offline")).toBeNull();
    expect(screen.getByText("Not valid")).toBeInTheDocument();
  });

  it("local search lists matching saved readings", async () => {
    await renderApp("/library", { seed: async (db) => void (await seedPack(db)) });
    await userEvent.type(await screen.findByRole("searchbox", { name: "Search saved readings" }), "beta");
    await userEvent.click(screen.getByRole("button", { name: "Search" }));
    expect(await screen.findAllByRole("link", { name: /Doc p1 1/ })).not.toHaveLength(0);
  });
});
