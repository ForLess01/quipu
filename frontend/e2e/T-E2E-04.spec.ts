import { expect, test } from "@playwright/test";

import { installApiMock } from "./fixtures/mockApi";
import { readStore } from "./helpers";

test("T-E2E-04: telemetry starts OFF and revoking it leaves telemetry_outbox with 0 records", async ({ page, context }) => {
  await installApiMock(context);
  await page.goto("/settings");
  const toggle = page.getByRole("switch", { name: "Share anonymized telemetry to improve Quipu" });
  await expect(toggle).toHaveAttribute("aria-checked", "false");
  await expect(page.getByText("Telemetry: OFF")).toBeVisible();
  expect(await readStore(page, "telemetry_outbox")).toHaveLength(0);

  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-checked", "true");

  // Record a real event: a verified pack download while telemetry is ON.
  await page.goto("/explore");
  await page.getByLabel("Start").selectOption({ label: "Peru" });
  await page.getByLabel("Goal").selectOption({ label: "Lake Titicaca" });
  await page.getByRole("button", { name: "Suggest Route" }).click();
  await page.getByRole("button", { name: "Download Offline Pack" }).click();
  await expect(page.getByText("Ready Offline")).toBeVisible();
  await expect.poll(async () => (await readStore(page, "telemetry_outbox")).length).toBe(1);
  const [row] = await readStore<{ payload: Record<string, unknown> }>(page, "telemetry_outbox");
  expect(Object.keys(row.payload).sort()).toEqual(
    ["decision_id", "doc_id", "elapsed_ms", "event_id", "event_type", "interaction_origin", "is_online", "local_seq", "outcome", "session_token"].sort(),
  );

  await page.goto("/settings");
  await page.getByRole("switch", { name: "Share anonymized telemetry to improve Quipu" }).click();
  await expect(page.getByText("Telemetry: OFF")).toBeVisible();
  expect(await readStore(page, "telemetry_outbox")).toHaveLength(0);
});
