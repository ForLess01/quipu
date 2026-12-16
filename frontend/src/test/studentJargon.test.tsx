import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { enqueue } from "../offline";
import { fakeClient, makePlan, makeSearch, renderApp } from "./renderApp";

const JARGON = ["Silhouette", "NMF", "McNemar", "Isolation Forest", "Q-Learning"];

function assertNoJargon() {
  const text = document.body.textContent ?? "";
  for (const term of JARGON) expect(text, term).not.toContain(term);
}

describe("T-FE-04: default Student view", () => {
  const client = () =>
    fakeClient({ search: vi.fn(async () => makeSearch()), packPlan: vi.fn(async () => makePlan()) });

  it.each(["/explore", "/library", "/pending", "/settings", "/reader/p1/d1"])(
    "%s has 0 ML terms",
    async (path) => {
      await renderApp(path, {
        client: client(),
        seed: async (db) => void (await enqueue(db, { kind: "doc", item_id: "Peru", estimated_bytes: 1 })),
      });
      await screen.findAllByRole("heading");
      assertNoJargon();
    },
  );

  it("planner with the inspector OFF has 0 ML terms and the inspector ON shows the comparison", async () => {
    await renderApp("/planner/automation_peru", { client: client() });
    await screen.findByText("RPA in Peru Banking");
    assertNoJargon();
    await userEvent.click(screen.getByRole("button", { name: "AI Inspector: OFF" }));
    expect(screen.getByText("Q-Learning vs Greedy Top-N")).toBeInTheDocument();
  });

  it("Settings shows telemetry OFF", async () => {
    await renderApp("/settings");
    expect(await screen.findByRole("switch", { name: /telemetry/ })).toHaveAttribute("aria-checked", "false");
  });
});
