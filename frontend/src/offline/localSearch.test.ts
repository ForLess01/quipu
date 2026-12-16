import { afterEach, describe, expect, it, vi } from "vitest";

import { cleanupDbs, openFresh } from "../test/offlineDb";
import { foldText, searchLocal, tokenize } from "./localSearch";
import type { DocumentRecord } from "./db";

afterEach(() => {
  cleanupDbs();
  vi.unstubAllGlobals();
});

function doc(doc_id: string, title: string, content_md: string): DocumentRecord {
  return {
    doc_id,
    title,
    source: "wikipedia",
    lang: "en",
    content_md,
    links: [],
    bytes: content_md.length,
    sha256: "x",
    attribution_url: "",
    saved_at: "t",
  };
}

async function seed() {
  const db = await openFresh();
  await db.put("documents", doc("d1", "Solar panels in Puno", "Photovoltaic energy for the Altiplano. Solar solar solar."));
  await db.put("documents", doc("d2", "Quinoa frost", "Frost damages quinoa crops. Some solar notes."));
  await db.put("documents", doc("d3", "Educacion rural", "La educación en escuelas rurales sin conexión a internet."));
  return db;
}

describe("text folding", () => {
  it("lowercases and strips accents", () => {
    expect(foldText("Educación SIN Conexión")).toBe("educacion sin conexion");
    expect(tokenize("Niño, ñandú; photo-voltaic 2026")).toEqual(["nino", "nandu", "photo", "voltaic", "2026"]);
  });
});

describe("searchLocal", () => {
  it("ranks the most relevant saved document first", async () => {
    const db = await seed();
    const hits = await searchLocal(db, "solar energy");
    expect(hits[0].doc_id).toBe("d1");
    expect(hits.map((h) => h.doc_id)).toContain("d2");
    expect(hits[0].score).toBeGreaterThan(hits[1].score);
  });

  it("matches across accents in both directions", async () => {
    const db = await seed();
    expect((await searchLocal(db, "educacion"))[0].doc_id).toBe("d3");
    expect((await searchLocal(db, "EDUCACIÓN conexion"))[0].doc_id).toBe("d3");
  });

  it("weights title matches and returns nothing for unknown terms", async () => {
    const db = await seed();
    expect((await searchLocal(db, "quinoa"))[0].doc_id).toBe("d2");
    expect(await searchLocal(db, "zzzzqqq")).toEqual([]);
    expect(await searchLocal(db, "   ")).toEqual([]);
  });

  it("honours the result limit", async () => {
    const db = await seed();
    expect((await searchLocal(db, "solar", { limit: 1 })).length).toBe(1);
  });

  it("never touches the network and persists no query", async () => {
    const fetchSpy = vi.fn();
    vi.stubGlobal("fetch", fetchSpy);
    const db = await seed();
    const query = "very-secret-needle photovoltaic";
    await searchLocal(db, query);
    expect(fetchSpy).not.toHaveBeenCalled();
    for (const store of [...db.objectStoreNames]) {
      const rows = JSON.stringify(await db.getAll(store));
      expect(rows).not.toContain("very-secret-needle");
    }
    expect(JSON.stringify(await db.getAll("documents"))).not.toContain("score");
  });
});
