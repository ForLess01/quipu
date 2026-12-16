import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { makePack } from "../../test/packFixtures";
import { fakeClient, makePlan, makeSearch, renderApp } from "../../test/renderApp";

async function client() {
  const pack = await makePack("pk1", [["d1", "alpha"], ["d2", "beta"]]);
  return fakeClient({
    search: vi.fn(async () => makeSearch()),
    packPlan: vi.fn(async () => makePlan()),
    packDownload: vi.fn(async () => pack),
  });
}

describe("pack download telemetry", () => {
  it("records one pack_verified event only when the student opted in", async () => {
    const { db, services } = await renderApp("/planner/automation_peru", { client: await client() });
    await (await services.getTelemetry()).setConsent(true);
    await userEvent.click(await screen.findByRole("button", { name: "Download Offline Pack" }));
    expect(await screen.findByText("Ready Offline")).toBeInTheDocument();
    await waitFor(async () => expect(await db.getAll("telemetry_outbox")).toHaveLength(1));
    const [row] = await db.getAll("telemetry_outbox");
    expect(row.payload).toMatchObject({
      event_type: "pack_verified",
      decision_id: "a".repeat(32),
      doc_id: "d1",
      outcome: "opened_local",
    });
  });

  it("records nothing while telemetry is OFF", async () => {
    const { db } = await renderApp("/planner/automation_peru", { client: await client() });
    await userEvent.click(await screen.findByRole("button", { name: "Download Offline Pack" }));
    expect(await screen.findByText("Ready Offline")).toBeInTheDocument();
    expect(await db.getAll("telemetry_outbox")).toHaveLength(0);
  });
});
