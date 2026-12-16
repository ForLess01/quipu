import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { QuipuLoader } from "./QuipuLoader";

describe("QuipuLoader", () => {
  it("is a status region whose label is visible text, not only an aria attribute", () => {
    render(<QuipuLoader label="Finding readings…" />);
    const status = screen.getByRole("status");
    expect(status).toHaveTextContent("Finding readings…");
    expect(screen.getByText("Finding readings…")).toBeVisible();
  });

  it("keeps the cord drawing out of the accessibility tree", () => {
    const { container } = render(<QuipuLoader label="Loading" />);
    const svg = container.querySelector("svg");
    expect(svg).not.toBeNull();
    expect(svg).toHaveAttribute("aria-hidden", "true");
  });
});
