import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { AppRoutes } from "./AppRoutes";

function renderAt(path: string, pendingCount = 0) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AppRoutes pendingCount={pendingCount} />
    </MemoryRouter>,
  );
}

const STUDENT_ITEMS = [
  ["Explore", "/explore"],
  ["Library", "/library"],
  ["Pending", "/pending"],
  ["Settings", "/settings"],
] as const;

describe("navigation", () => {
  it.each(["Primary", "Sidebar"])(
    "%s navigation has exactly the four student destinations",
    (label) => {
      renderAt("/explore");
      const nav = screen.getByRole("navigation", { name: label });
      const links = within(nav).getAllByRole("link");
      const items = links
        // The sidebar also carries the brand link; it is not a destination.
        .filter((a) => a.getAttribute("data-nav-item") !== null)
        .map((a) => [a.textContent?.replace(/\d+$/, "").trim(), a.getAttribute("href")]);
      expect(items).toEqual(STUDENT_ITEMS.map(([n, h]) => [n, h]));
    },
  );

  it("never links to /admin from any navigation", () => {
    renderAt("/explore");
    for (const nav of screen.getAllByRole("navigation")) {
      for (const link of within(nav).queryAllByRole("link")) {
        expect(link.getAttribute("href")).not.toMatch(/admin/);
      }
    }
  });

  it("marks the current destination with aria-current", () => {
    renderAt("/library");
    const nav = screen.getByRole("navigation", { name: "Primary" });
    expect(within(nav).getByRole("link", { name: /Library/ })).toHaveAttribute(
      "aria-current",
      "page",
    );
    expect(within(nav).getByRole("link", { name: /Explore/ })).not.toHaveAttribute(
      "aria-current",
    );
  });

  it("shows a count badge on Pending only when the count is positive", () => {
    const { unmount } = renderAt("/explore", 3);
    const nav = screen.getByRole("navigation", { name: "Primary" });
    expect(within(nav).getByRole("link", { name: /Pending/ })).toHaveTextContent("3");
    expect(within(nav).getByLabelText("3 pending items")).toBeInTheDocument();
    unmount();

    renderAt("/explore", 0);
    const nav0 = screen.getByRole("navigation", { name: "Primary" });
    expect(within(nav0).queryByLabelText(/pending items/)).not.toBeInTheDocument();
  });

  it("shows the brand mark in the sidebar", () => {
    renderAt("/explore");
    const sidebar = screen.getByRole("navigation", { name: "Sidebar" });
    expect(sidebar.querySelector('img[src="/quipu-mark-light.svg"]')).not.toBeNull();
    expect(sidebar.querySelector('img[src="/quipu-mark-dark.svg"]')).not.toBeNull();
  });
});
