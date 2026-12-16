import { expect, test } from "@playwright/test";

import { installApiMock } from "./fixtures/mockApi";
import { downloadPeruPack } from "./helpers";

test("T-E2E-03: changing one character in IndexedDB is reported as Integrity Mismatch", async ({ page, context }) => {
  await installApiMock(context);
  await downloadPeruPack(page);
  await page.goto("/library");
  await expect(page.getByText("Ready Offline")).toBeVisible();

  // Flip exactly one character of one stored document (same length, so only the hash can tell).
  const changed = await page.evaluate(
    () =>
      new Promise<{ before: string; after: string }>((resolve, reject) => {
        const open = indexedDB.open("offgrid_db_v1__demo");
        open.onerror = () => reject(open.error);
        open.onsuccess = () => {
          const db = open.result;
          const tx = db.transaction("documents", "readwrite");
          const store = tx.objectStore("documents");
          const get = store.get("Peru");
          get.onsuccess = () => {
            const doc = get.result as { content_md: string };
            const before = doc.content_md;
            doc.content_md = `${before.slice(0, 20)}${before[20] === "x" ? "y" : "x"}${before.slice(21)}`;
            store.put(doc);
            tx.oncomplete = () => {
              db.close();
              resolve({ before, after: doc.content_md });
            };
          };
          get.onerror = () => reject(get.error);
        };
      }),
  );
  expect(changed.after).not.toBe(changed.before);
  expect(changed.after).toHaveLength(changed.before.length);

  await page.getByRole("button", { name: "Verify Integrity (SHA-256)" }).click();
  await expect(page.getByText("Integrity Mismatch")).toBeVisible();
  await expect(page.getByText("Integrity verified")).toHaveCount(0);
  await expect(page.getByText("Ready Offline")).toHaveCount(0);
});
