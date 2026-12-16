import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ApiError } from "../../api";
import { fakeClient, makeOverview, renderApp } from "../../test/renderApp";

const KEY = "s3cret-admin-key";

const CT = {
  batch_summary: {}, iforest_report: {},
  champion_vs_challenger: { n: 800, delta_top5_pp: -0.52, bootstrap_ci95_lo_pp: -1.2, bootstrap_ci95_hi_pp: 0.1, mcnemar_p: 0.2 },
  gate_decision: { verdict: "REJECT", rule: 4, reason: "poisoned", promoted: false },
  new_release_id: "v1.2.0",
};

async function unlock(client = fakeClient({ adminOverview: vi.fn(async () => makeOverview()) })) {
  const r = await renderApp("/admin", { client });
  await userEvent.type(screen.getByLabelText("Admin key"), KEY);
  await userEvent.click(screen.getByRole("button", { name: "Unlock Console" }));
  return { ...r, client };
}

describe("Admin", () => {
  it("asks for the key and sends it only as the X-Admin-Key argument", async () => {
    const { client } = await unlock();
    await screen.findByRole("tab", { name: "Telemetry & Quarantine" });
    expect(client.adminOverview).toHaveBeenCalledWith(KEY);
  });

  it("shows the environment header and four tabs", async () => {
    await unlock();
    expect(await screen.findByText(/^Environment: .+ · Active: v1\.1\.0$/)).toBeInTheDocument();
    for (const name of ["Telemetry & Quarantine", "Champion vs Challenger", "Model Registry & Rollback", "Pipelines & Live Chaos Tests"]) {
      expect(screen.getByRole("tab", { name })).toBeInTheDocument();
    }
  });

  it("never persists the key in IndexedDB, localStorage or sessionStorage", async () => {
    const { db } = await unlock();
    await screen.findByRole("tab", { name: "Telemetry & Quarantine" });
    expect(JSON.stringify({ ...localStorage })).not.toContain(KEY);
    expect(JSON.stringify({ ...sessionStorage })).not.toContain(KEY);
    for (const store of ["packs", "documents", "notes", "pending_queue", "telemetry_outbox", "app_state"] as const) {
      expect(JSON.stringify(await db.getAll(store))).not.toContain(KEY);
    }
  });

  it.each([401, 403])("a %i shows a clear key error", async (status) => {
    const adminOverview = vi.fn(async () => Promise.reject(new ApiError(status, status === 401 ? "admin_key_required" : "admin_key_invalid")));
    await unlock(fakeClient({ adminOverview }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/admin key/i);
    expect(screen.queryByRole("tab", { name: "Telemetry & Quarantine" })).toBeNull();
  });

  it("shows quarantine stats", async () => {
    await unlock();
    expect(await screen.findByText("Quarantined by anomaly check")).toBeInTheDocument();
  });

  it("runs the poisoned batch and shows REJECTED", async () => {
    const adminCtRun = vi.fn(async () => CT);
    await unlock(fakeClient({ adminOverview: vi.fn(async () => makeOverview()), adminCtRun }));
    await userEvent.click(await screen.findByRole("tab", { name: "Pipelines & Live Chaos Tests" }));
    await userEvent.click(screen.getByRole("button", { name: "Run CT — 20x Poisoned Batch" }));
    expect(await screen.findByText("REJECTED")).toBeInTheDocument();
    expect(adminCtRun).toHaveBeenCalledWith(KEY, "poisoned_batch");
    await userEvent.click(screen.getByRole("tab", { name: "Champion vs Challenger" }));
    expect(screen.getByRole("img", { name: /95% CI/ })).toBeInTheDocument();
    expect(screen.getByText(/McNemar p = 0\.2/)).toBeInTheDocument();
  });

  it("runs the clean batch too", async () => {
    const adminCtRun = vi.fn(async () => ({ ...CT, gate_decision: { verdict: "WAIT", rule: 2, reason: "n", promoted: false } }));
    await unlock(fakeClient({ adminOverview: vi.fn(async () => makeOverview()), adminCtRun }));
    await userEvent.click(await screen.findByRole("tab", { name: "Pipelines & Live Chaos Tests" }));
    await userEvent.click(screen.getByRole("button", { name: "Run CT — Clean Batch" }));
    await waitFor(() => expect(adminCtRun).toHaveBeenCalledWith(KEY, "clean_batch"));
    expect(await screen.findByText("WAIT")).toBeInTheDocument();
  });

  it("rollback requires a reason and reports the audit entry", async () => {
    const adminRollback = vi.fn(async () => ({ previous_active: "v1.1.0", new_active: "v1.0.0", audit_id: 7 }));
    await unlock(fakeClient({ adminOverview: vi.fn(async () => makeOverview()), adminRollback }));
    await userEvent.click(await screen.findByRole("tab", { name: "Model Registry & Rollback" }));
    const button = screen.getByRole("button", { name: "Rollback to Previous Stable" });
    expect(button).toBeDisabled();
    await userEvent.type(screen.getByLabelText("Reason for rollback"), "bad release");
    await userEvent.click(button);
    expect(adminRollback).toHaveBeenCalledWith(KEY, { target_release_id: "v1.0.0", expected_active_release: "v1.1.0", reason: "bad release" });
    expect(await screen.findByText(/Audit entry #7/)).toBeInTheDocument();
  });
});
