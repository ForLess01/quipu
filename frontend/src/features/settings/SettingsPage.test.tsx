import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import type { TelemetrySyncResponse } from "../../api";
import { enqueue } from "../../offline";
import { fakeClient, renderApp } from "../../test/renderApp";

describe("Settings", () => {
  it("telemetry is OFF by default and Sync is not offered", async () => {
    await renderApp("/settings");
    const toggle = await screen.findByRole("switch", { name: "Share anonymized telemetry to improve Quipu" });
    expect(toggle).toHaveAttribute("aria-checked", "false");
    expect(screen.getByText("Telemetry: OFF")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Sync Telemetry Now" })).toBeNull();
  });

  it("shows storage, versions and the IT Console link", async () => {
    await renderApp("/settings");
    expect(await screen.findByText(/Saved packs:/)).toBeInTheDocument();
    expect(screen.getByText(/App version: 0\.1\.0/)).toBeInTheDocument();
    expect(screen.getByText(/Active local release: None yet/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "IT Console" })).toHaveAttribute("href", "/admin");
  });

  it("opting in offers Sync and shows accepted and already received counts", async () => {
    const telemetrySync = vi.fn(async (): Promise<TelemetrySyncResponse> => ({ results: [] }));
    const { services } = await renderApp("/settings", { client: fakeClient({ telemetrySync }) });
    await userEvent.click(await screen.findByRole("switch", { name: /Share anonymized telemetry/ }));
    const sync = await screen.findByRole("button", { name: "Sync Telemetry Now" });
    const telemetry = await services.getTelemetry();
    await telemetry.record({
      decision_id: "a".repeat(32), doc_id: "d1", event_type: "open_attempt", interaction_origin: "search_local", outcome: "opened_local",
    });
    const eventId = (await (await services.getDb()).getAll("telemetry_outbox"))[0].event_id;
    telemetrySync.mockResolvedValueOnce({ results: [{ event_id: eventId, status: "already_received", reason: null }] });
    await userEvent.click(sync);
    expect(await screen.findByText(/Accepted: 0 · Already received: 1/)).toBeInTheDocument();
  });

  it("turning telemetry OFF purges the outbox and keeps Pending", async () => {
    const { services, db } = await renderApp("/settings", {
      seed: async (db) => void (await enqueue(db, { kind: "doc", item_id: "Peru", estimated_bytes: 1 })),
    });
    const toggle = await screen.findByRole("switch", { name: /Share anonymized telemetry/ });
    await userEvent.click(toggle);
    const telemetry = await services.getTelemetry();
    await telemetry.record({
      decision_id: "a".repeat(32), doc_id: "d1", event_type: "open_attempt", interaction_origin: "search_local", outcome: "opened_local",
    });
    expect(await db.count("telemetry_outbox")).toBe(1);
    await userEvent.click(toggle);
    await waitFor(async () => expect(await db.count("telemetry_outbox")).toBe(0));
    expect(await db.count("pending_queue")).toBe(1);
    await waitFor(() => expect(toggle).toHaveAttribute("aria-checked", "false"));
  });

  it("Sync Telemetry Now is disabled offline with a reason", async () => {
    await renderApp("/settings", { online: false });
    await userEvent.click(await screen.findByRole("switch", { name: /Share anonymized telemetry/ }));
    expect(await screen.findByRole("button", { name: "Sync Telemetry Now" })).toBeDisabled();
    expect(screen.getByText(/Requires Internet/)).toBeInTheDocument();
  });
});
