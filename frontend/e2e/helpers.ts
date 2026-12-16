import { expect, type Page } from "@playwright/test";

/** Opens Explore, runs `Peru -> Lake Titicaca` and downloads its pack; resolves once `Ready Offline` shows. */
export async function downloadPeruPack(page: Page, goal = "Lake Titicaca"): Promise<string> {
  await page.goto("/explore");
  await page.getByLabel("Start").selectOption({ label: "Peru" });
  await page.getByLabel("Goal").selectOption({ label: goal });
  await page.getByRole("button", { name: "Suggest Route" }).click();
  await page.getByRole("button", { name: "Download Offline Pack" }).click();
  await expect(page.getByText("Ready Offline")).toBeVisible();
  const href = await page.getByRole("link", { name: "Open Reader" }).getAttribute("href");
  return href ?? "";
}

/** Resolves once the service worker controls the page, so the shell can be served offline. */
export async function waitForServiceWorker(page: Page): Promise<void> {
  await page.evaluate(async () => {
    await navigator.serviceWorker.ready;
  });
  await page.waitForFunction(() => navigator.serviceWorker.controller !== null, undefined, { timeout: 15_000 }).catch(async () => {
    await page.reload();
    await page.waitForFunction(() => navigator.serviceWorker.controller !== null);
  });
}

/** Reads every record of one object store of the per-environment database. */
export function readStore<T = unknown>(page: Page, store: string): Promise<T[]> {
  return page.evaluate(
    (name) =>
      new Promise<unknown[]>((resolve, reject) => {
        const open = indexedDB.open("offgrid_db_v1__demo");
        open.onerror = () => reject(open.error);
        open.onsuccess = () => {
          const db = open.result;
          const req = db.transaction(name, "readonly").objectStore(name).getAll();
          req.onsuccess = () => {
            db.close();
            resolve(req.result);
          };
          req.onerror = () => reject(req.error);
        };
      }),
    store,
  ) as Promise<T[]>;
}
