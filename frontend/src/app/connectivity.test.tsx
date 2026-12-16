import { act, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AppRoutes } from "./AppRoutes";

function setOnline(value: boolean) {
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    get: () => value,
  });
}

function renderApp() {
  return render(
    <MemoryRouter initialEntries={["/explore"]}>
      <AppRoutes />
    </MemoryRouter>,
  );
}

afterEach(() => {
  vi.useRealTimers();
  setOnline(true);
});

describe("connectivity status", () => {
  it("is a polite live region", () => {
    renderApp();
    expect(screen.getByRole("status")).toHaveAttribute("aria-live", "polite");
  });

  it("announces Offline · Local Library when offline at start", () => {
    setOnline(false);
    renderApp();
    expect(screen.getByRole("status")).toHaveTextContent("Offline · Local Library");
  });

  it("switches to the offline text and then Back Online on reconnect", () => {
    setOnline(true);
    renderApp();
    const status = screen.getByRole("status");
    expect(status).not.toHaveTextContent("Offline · Local Library");

    act(() => {
      setOnline(false);
      window.dispatchEvent(new Event("offline"));
    });
    expect(status).toHaveTextContent("Offline · Local Library");

    act(() => {
      setOnline(true);
      window.dispatchEvent(new Event("online"));
    });
    expect(status).toHaveTextContent("Back Online");
    expect(status).not.toHaveTextContent("Offline · Local Library");
  });

  it("settles from Back Online to plain Online after a few seconds", () => {
    vi.useFakeTimers();
    setOnline(false);
    renderApp();
    act(() => {
      setOnline(true);
      window.dispatchEvent(new Event("online"));
    });
    expect(screen.getByRole("status")).toHaveTextContent("Back Online");
    act(() => {
      vi.advanceTimersByTime(5000);
    });
    expect(screen.getByRole("status")).not.toHaveTextContent("Back Online");
    expect(screen.getByRole("status")).toHaveTextContent("Online");
  });
});
