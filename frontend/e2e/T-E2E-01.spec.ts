import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { chromium, expect, test, type BrowserContext, type Page } from "@playwright/test";

import { ROUTE_ESSENTIALS } from "./fixtures/corpus";
import { installApiMock, watchRequests } from "./fixtures/mockApi";
import { downloadPeruPack, readStore, waitForServiceWorker } from "./helpers";

const BASE_URL = "http://localhost:4173";
const OPEN_BUDGET_MS = 300;
const launchOptions = { baseURL: BASE_URL, viewport: { width: 375, height: 812 }, serviceWorkers: "allow" as const };

async function packsState(page: Page) {
  const packs = await readStore<{ status: string; doc_ids: string[] }>(page, "packs");
  const docs = await readStore<{ doc_id: string }>(page, "documents");
  return { packs, docs };
}

test("T-E2E-01: download, go offline, relaunch the same profile offline, open every document in under 300 ms", async () => {
  const userDataDir = mkdtempSync(join(tmpdir(), "quipu-e2e-profile-"));
  let ctx: BrowserContext | null = null;
  try {
    // --- Session 1 (online): atomic download, then failures that must keep the previous pack.
    ctx = await chromium.launchPersistentContext(userDataDir, launchOptions);
    const api = await installApiMock(ctx);
    const page = ctx.pages()[0] ?? (await ctx.newPage());
    await downloadPeruPack(page);
    await waitForServiceWorker(page);
    const first = await packsState(page);
    expect(first.packs).toHaveLength(1);
    expect(first.packs[0].status).toBe("ready");
    expect(first.docs).toHaveLength(ROUTE_ESSENTIALS.length);
    const previous = JSON.stringify(first);

    // Interrupted download: the connection drops mid-pack; the previous pack stays byte-identical.
    api.abortPackDownload = true;
    await page.goto("/explore");
    await page.getByLabel("Start").selectOption({ label: "Peru" });
    await page.getByLabel("Goal").selectOption({ label: "Machu Picchu" });
    await page.getByRole("button", { name: "Suggest Route" }).click();
    await page.getByRole("button", { name: "Download Offline Pack" }).click();
    await expect(page.getByText("Download failed")).toBeVisible();
    expect(JSON.stringify(await packsState(page))).toBe(previous);
    api.abortPackDownload = false;

    // No quota: the free-space check aborts before any record is written.
    await page.evaluate(() => {
      navigator.storage.estimate = async () => ({ quota: 1_000, usage: 0 });
    });
    await page.getByRole("button", { name: "Download Offline Pack" }).click();
    await expect(page.getByText("Download failed")).toBeVisible();
    expect(JSON.stringify(await packsState(page))).toBe(previous);

    await ctx.close();
    ctx = null;

    // --- Session 2: the same persistent profile, relaunched while offline.
    ctx = await chromium.launchPersistentContext(userDataDir, { ...launchOptions, offline: true });
    const offlineApi = await installApiMock(ctx);
    const watch = watchRequests(ctx);
    const reopened = ctx.pages()[0] ?? (await ctx.newPage());
    await reopened.goto("/library");
    await expect(reopened.getByText("Ready Offline")).toBeVisible();
    expect(await reopened.evaluate(() => navigator.onLine)).toBe(false);

    // Measure, inside the page, the time from the click to the full document text being on screen.
    await reopened.evaluate(() => {
      const w = window as unknown as { __expect: string; __t0: number | null; __t1: number | null };
      document.addEventListener(
        "click",
        () => {
          w.__t0 = performance.now();
          w.__t1 = null;
          const poll = () => {
            const article = document.querySelector("article");
            if (article && article.textContent?.includes(w.__expect)) w.__t1 = performance.now();
            else requestAnimationFrame(poll);
          };
          poll();
        },
        true,
      );
    });

    // A document that was never read goes first, then all the others.
    const order = [...ROUTE_ESSENTIALS].reverse();
    const timings: Record<string, number> = {};
    for (const id of order) {
      await reopened.evaluate((marker) => {
        (window as unknown as { __expect: string }).__expect = marker;
      }, `END-OF-${id}`);
      await reopened.locator(`a[href$="/${encodeURIComponent(id)}"]`).click();
      await reopened.waitForFunction(() => (window as unknown as { __t1: number | null }).__t1 !== null);
      timings[id] = await reopened.evaluate(() => {
        const w = window as unknown as { __t0: number; __t1: number };
        return w.__t1 - w.__t0;
      });
      await reopened.goBack();
      await expect(reopened.getByText("Verify Integrity (SHA-256)")).toBeVisible();
    }
    console.log(`T-E2E-01 open times (ms, click -> full text): ${JSON.stringify(timings)}`);
    for (const [id, ms] of Object.entries(timings)) {
      expect(ms, `${id} opened in ${ms.toFixed(1)} ms`).toBeLessThan(OPEN_BUDGET_MS);
    }

    // Nothing left the browser while offline.
    expect(offlineApi.calls).toEqual([]);
    expect(watch.failed).toEqual([]);
    watch.stop();
  } finally {
    await ctx?.close().catch(() => undefined);
    rmSync(userDataDir, { recursive: true, force: true });
  }
});
