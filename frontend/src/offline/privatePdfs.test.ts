import { afterEach, describe, expect, it, vi } from "vitest";

import { MAX_PDF_BYTES } from "../api";
import { createMemoryOpfs } from "../test/memoryOpfs";
import { createPrivatePdfStore, PrivatePdfUnsupportedError } from "./privatePdfs";
import { QuotaExceededError } from "./packDownloader";

const HEAD = [0x25, 0x50, 0x44, 0x46, 0x2d];
const pdf = (size = 64) => {
  const bytes = new Uint8Array(size).fill(0x20);
  bytes.set(HEAD);
  return new Blob([bytes], { type: "application/pdf" });
};

afterEach(() => vi.restoreAllMocks());

describe("private PDF store", () => {
  it("saves, lists, opens and deletes a PDF under private-pdfs/<env>/", async () => {
    const storage = createMemoryOpfs();
    const store = createPrivatePdfStore("demo", { storage, now: () => new Date("2026-12-16T10:00:00Z") });
    expect(store.supported).toBe(true);
    expect(await store.list()).toEqual([]);

    const saved = await store.save(pdf(100), "Week 1 notes.pdf");
    expect(saved).toMatchObject({ name: "Week 1 notes.pdf", bytes: 100, savedAt: "2026-12-16T10:00:00.000Z" });
    expect(storage.paths().every((p) => p.startsWith("/private-pdfs/demo/"))).toBe(true);

    expect(await store.list()).toEqual([saved]);
    const opened = await store.open(saved.id);
    expect(opened.size).toBe(100);
    expect(opened.type).toBe("application/pdf");

    await store.remove(saved.id);
    expect(await store.list()).toEqual([]);
    expect(storage.paths()).toEqual([]);
  });

  it("never calls fetch", async () => {
    const fetchSpy = vi.fn();
    vi.stubGlobal("fetch", fetchSpy);
    try {
      const store = createPrivatePdfStore("demo", { storage: createMemoryOpfs() });
      const saved = await store.save(pdf(), "a.pdf");
      await store.list();
      await store.open(saved.id);
      await store.remove(saved.id);
      expect(fetchSpy).not.toHaveBeenCalled();
    } finally {
      vi.unstubAllGlobals();
    }
  });

  it("keeps environments apart", async () => {
    const storage = createMemoryOpfs();
    const demo = createPrivatePdfStore("demo", { storage });
    const prod = createPrivatePdfStore("prod", { storage });
    const saved = await demo.save(pdf(), "a.pdf");
    expect(await prod.list()).toEqual([]);
    await expect(prod.open(saved.id)).rejects.toThrow();
    expect((await demo.list()).length).toBe(1);
  });

  it("rejects 10 MB + 1 byte, non-PDF and empty files without writing anything", async () => {
    const storage = createMemoryOpfs();
    const store = createPrivatePdfStore("demo", { storage });
    const big = new Uint8Array(MAX_PDF_BYTES + 1).fill(0x20);
    big.set(HEAD);
    await expect(store.save(new Blob([big]), "big.pdf")).rejects.toMatchObject({ reason: "too_large" });
    await expect(store.save(new Blob(["hello there"]), "x.pdf")).rejects.toMatchObject({ reason: "not_pdf" });
    await expect(store.save(new Blob([]), "x.pdf")).rejects.toMatchObject({ reason: "empty" });
    expect(storage.paths()).toEqual([]);
  });

  it("accepts exactly 10 MB", async () => {
    const store = createPrivatePdfStore("demo", { storage: createMemoryOpfs() });
    const saved = await store.save(pdf(MAX_PDF_BYTES), "max.pdf");
    expect(saved.bytes).toBe(MAX_PDF_BYTES);
  });

  it("aborts when size > (quota - usage) * 0.85", async () => {
    const storage = createMemoryOpfs(1000, 0);
    const store = createPrivatePdfStore("demo", { storage });
    await expect(store.save(pdf(900), "a.pdf")).rejects.toBeInstanceOf(QuotaExceededError);
    expect(storage.paths()).toEqual([]);
    await expect(store.save(pdf(850), "b.pdf")).resolves.toMatchObject({ bytes: 850 });
  });

  it("reports unsupported cleanly when there is no private file system", async () => {
    const store = createPrivatePdfStore("demo", { storage: null });
    expect(store.supported).toBe(false);
    expect(await store.list()).toEqual([]);
    await expect(store.save(pdf(), "a.pdf")).rejects.toBeInstanceOf(PrivatePdfUnsupportedError);
  });

  it("is unsupported in a plain browser context without navigator.storage.getDirectory", () => {
    expect(createPrivatePdfStore("demo").supported).toBe(false);
  });

  it("lists newest first and strips path separators from names", async () => {
    const storage = createMemoryOpfs();
    let tick = 0;
    const store = createPrivatePdfStore("demo", { storage, now: () => new Date(Date.UTC(2026, 11, 16, 10, 0, tick++)) });
    await store.save(pdf(), "first.pdf");
    const second = await store.save(pdf(), "../../etc/second.pdf");
    expect(second.name).toBe("second.pdf");
    const names = (await store.list()).map((p) => p.name);
    expect(names).toEqual(["second.pdf", "first.pdf"]);
  });

  it("removing an unknown id is a no-op", async () => {
    const store = createPrivatePdfStore("demo", { storage: createMemoryOpfs() });
    await expect(store.remove("nope")).resolves.toBeUndefined();
  });
});
