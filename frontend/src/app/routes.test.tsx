import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { AppRoutes } from "./AppRoutes";

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AppRoutes />
    </MemoryRouter>,
  );
}

describe("app routes", () => {
  it.each([
    ["/explore", "Explore"],
    ["/planner/automation_peru", "Study Pack Planner"],
    ["/library", "Library"],
    ["/reader/pack-1/doc-1", "Reader"],
    ["/pending", "Pending"],
    ["/settings", "Settings"],
    ["/admin", "IT Console"],
  ])("%s renders its heading", (path, heading) => {
    renderAt(path);
    expect(
      screen.getByRole("heading", { level: 1, name: heading }),
    ).toBeInTheDocument();
  });

  it("redirects / to /explore", () => {
    renderAt("/");
    expect(
      screen.getByRole("heading", { level: 1, name: "Explore" }),
    ).toBeInTheDocument();
  });

  it("renders a not-found page for unknown routes", () => {
    renderAt("/does-not-exist");
    expect(
      screen.getByRole("heading", { level: 1, name: "Page not found" }),
    ).toBeInTheDocument();
  });
});
