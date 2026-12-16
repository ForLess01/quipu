import { expect, test, type Response } from "@playwright/test";

import { installApiMock } from "./fixtures/mockApi";
import { downloadPeruPack, readStore, waitForServiceWorker } from "./helpers";

test("T-E2E-02: offline note survives reload, Requires Internet link lands in Pending, 0 network requests", async ({ page, context }) => {
  const api = await installApiMock(context);
  const readerPath = await downloadPeruPack(page);
  await page.goto(readerPath);
  await page.getByRole("navigation", { name: "Sidebar" }).getByRole("link", { name: "Library" }).click();
  await page.getByRole("link", { name: /^Peru\b/ }).click();
  await expect(page.getByRole("heading", { name: "Peru", level: 2 })).toBeVisible();
  await expect(page.getByRole("region", { name: "Study Notes" })).toBeVisible();
  await waitForServiceWorker(page);

  // ---- Offline phase: count every request that actually leaves the browser.
  await context.setOffline(true);
  const apiCallsBefore = api.calls.length;
  const network: string[] = [];
  const failed: string[] = [];
  const onResponse = (r: Response) => {
    if (!r.fromServiceWorker()) network.push(`${r.request().method()} ${r.url()}`);
  };
  page.on("response", onResponse);
  page.on("requestfailed", (r) => failed.push(`${r.method()} ${r.url()}`));

  const note = "My own study note: terraces keep the soil warm.";
  await page.getByLabel("Write a study note").fill(note);
  await page.getByRole("button", { name: "Save Note" }).click();
  // The saved note is a list item; the textarea echoing the draft must not count as saved.
  const saved = page.getByRole("listitem").filter({ hasText: note });
  await expect(saved).toBeVisible();

  await page.reload();
  await expect(saved).toBeVisible();
  const notes = await readStore<{ body: string }>(page, "notes");
  expect(notes.map((n) => n.body)).toEqual([note]);

  await page.getByRole("button", { name: /Bolivia\s*Requires Internet/ }).first().click();
  await page.getByRole("button", { name: "Save to Pending Queue" }).click();
  await expect(page.getByText("Saved to Pending")).toBeVisible();
  await page.getByRole("button", { name: "Close" }).click();

  await page.getByRole("navigation", { name: "Sidebar" }).getByRole("link", { name: /Pending/ }).click();
  await expect(page).toHaveURL(/\/pending$/);
  const entry = page.getByRole("main").getByRole("listitem").filter({ hasText: "Bolivia" });
  await expect(entry).toBeVisible();
  await expect(entry.getByText("Waiting for Internet")).toBeVisible();
  const queue = await readStore<{ kind: string; item_id: string; status: string }>(page, "pending_queue");
  expect(queue).toEqual([expect.objectContaining({ kind: "doc", item_id: "Bolivia", status: "pending" })]);

  page.off("response", onResponse);
  expect(network, `requests that left the browser:\n${network.join("\n")}`).toEqual([]);
  expect(failed).toEqual([]);
  expect(api.calls.length).toBe(apiCallsBefore);
});
