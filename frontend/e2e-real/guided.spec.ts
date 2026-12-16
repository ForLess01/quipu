import { expect, test, type Page } from "@playwright/test";
import { downloadPeruPack, waitForServiceWorker } from "../e2e/helpers";

const control = "http://127.0.0.1:18765/_test";
const download = "**/api/pack/download";
const sidebar = (page: Page) => page.getByRole("navigation", { name: "Sidebar" });
const bolivia = (page: Page) => page.getByRole("main").getByRole("listitem").filter({ hasText: "Bolivia" });
const now = (page: Page) => page.getByRole("button", { name: "Download Now Bolivia" });

async function expectPackBytes(response: Awaited<ReturnType<Page["waitForResponse"]>>) {
  const pack = await response.json();
  const measured = pack.files.map((file: { bytes: number; content_md: string }) =>
    new TextEncoder().encode(file.content_md).length,
  );
  expect(pack.files.map((file: { bytes: number }) => file.bytes)).toEqual(measured);
  expect(pack.total_bytes).toBe(measured.reduce((sum: number, bytes: number) => sum + bytes, 0));
}

async function downloadBolivia(page: Page) {
  const response = page.waitForResponse(download);
  await now(page).click();
  const pack = await response;
  expect(pack.status()).toBe(200);
  expect(pack.request().postDataJSON().doc_ids).toEqual(["Bolivia", "Lake_Titicaca", "Peru"]);
  await expectPackBytes(pack);
  await expect(page.getByText("Saved. Open it from Library.")).toBeVisible();
  await sidebar(page).getByRole("link", { name: "Library" }).click();
  await expect(page.getByRole("link", { name: /^Bolivia\b/ })).toBeVisible();
}

for (const change of [false, true]) {
  test(change ? "Changed release preserves Bolivia until reselection" : "Offline Peru note and explicit Bolivia download", async ({ page, context, request }) => {
    await expect(await request.post(`${control}/seed`)).toBeOK();
    const health = await request.get("/api/health");
    await expect(health).toBeOK();
    expect(await health.json()).toMatchObject({ db_ok: true, active_release: "v1.1" });
    const calls: string[] = [];
    const offlineCalls: string[] = [];
    let offline = false;
    context.on("request", r => {
      const path = new URL(r.url()).pathname;
      if (offline && path.startsWith("/api/")) offlineCalls.push(path);
      if (path.startsWith("/api/pack/")) calls.push(path);
    });
    const first = page.waitForResponse(download);
    const reader = await downloadPeruPack(page);
    const essentials = await first;
    await expectPackBytes(essentials);
    expect((await essentials.json()).files.map((f: { doc_id: string }) => f.doc_id))
      .toEqual(["Lake_Titicaca", "Peru"]);
    await page.goto(reader);
    await sidebar(page).getByRole("link", { name: "Library" }).click();
    await page.getByRole("link", { name: /^Peru\b/ }).click();
    await expect(page.getByRole("heading", { name: "Peru", level: 2 })).toBeVisible();
    await waitForServiceWorker(page);
    await context.setOffline(true);
    offline = true;
    const note = "Compare the two shores of Lake Titicaca.";
    await page.getByLabel("Write a study note").fill(note);
    await page.getByRole("button", { name: "Save Note" }).click();
    const saved = page.getByRole("listitem").filter({ hasText: note });
    await expect(saved).toBeVisible();
    await page.reload();
    await expect(saved).toBeVisible();
    await page.getByRole("button", { name: /Bolivia\s*Requires Internet/ }).first().click();
    await page.getByRole("button", { name: "Save to Pending Queue" }).click();
    await expect(page.getByText("Saved to Pending")).toBeVisible();
    await page.getByRole("button", { name: "Close" }).click();
    await sidebar(page).getByRole("link", { name: /Pending/ }).click();
    await expect(bolivia(page)).toContainText("Waiting for Internet");
    await page.reload();
    await expect(bolivia(page)).toContainText("Waiting for Internet");
    await expect(now(page)).toBeDisabled();
    expect(offlineCalls).toEqual([]);
    offline = false;
    if (change) await expect(await request.post(`${control}/change-release`)).toBeOK();
    await context.setOffline(false);
    await expect(now(page)).toBeEnabled();
    expect(calls).toEqual(["/api/pack/download"]);

    if (change) {
      const rejection = page.waitForResponse(download);
      await now(page).click();
      const rejected = await rejection;
      expect(rejected.status()).toBe(404);
      expect(await rejected.json()).toEqual({ detail: "decision_not_found" });
      await expect(bolivia(page).getByRole("alert")).toContainText("Open Guided Route");
      await page.reload();
      await expect(bolivia(page)).toContainText("Waiting to download");
      await now(page).click();
      await expect(bolivia(page).getByRole("alert")).toContainText("Open Guided Route");
      expect(calls).toHaveLength(2);
      await page.goto("/explore");
      await page.getByLabel("Start").selectOption({ label: "Peru" });
      await page.getByLabel("Goal").selectOption({ label: "Lake Titicaca" });
      await page.getByRole("button", { name: "Suggest Route" }).click();
      await bolivia(page).getByRole("button", { name: "Save to Pending Queue" }).click();
      await expect(bolivia(page)).toContainText("Saved to Pending");
      await sidebar(page).getByRole("link", { name: /Pending/ }).click();
    }
    await downloadBolivia(page);
    expect(calls).toEqual(Array(change ? 3 : 2).fill("/api/pack/download"));
  });
}
