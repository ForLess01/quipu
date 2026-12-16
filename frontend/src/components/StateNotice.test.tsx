import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StateNotice } from "./StateNotice";

describe("StateNotice", () => {
  it("loading renders its title inside a single busy status region with the quipu motif", () => {
    const { container } = render(<StateNotice kind="loading" title="Loading your library…" />);
    const status = screen.getByRole("status");
    expect(status).toHaveTextContent("Loading your library…");
    expect(status).toHaveAttribute("aria-busy", "true");
    expect(screen.getAllByRole("status")).toHaveLength(1);
    expect(container.querySelector("[data-quipu-loader]")).not.toBeNull();
    expect(container.querySelector(".animate-spin")).toBeNull();
  });

  it("keeps children and action for the other kinds", () => {
    render(
      <StateNotice kind="error" title="Could not load" action={<button type="button">Retry</button>}>
        Details here
      </StateNotice>,
    );
    expect(screen.getByRole("alert")).toHaveTextContent("Could not load");
    expect(screen.getByText("Details here")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument();
  });
});
