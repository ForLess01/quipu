import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

import { BACKGROUND_COLOR, pwaManifest, THEME_COLOR } from "./pwaManifest";

const root = resolve(import.meta.dirname, "../..");

describe("web manifest config", () => {
  it("is named Quipu and installable", () => {
    expect(pwaManifest.name).toBe("Quipu");
    expect(pwaManifest.display).toBe("standalone");
    expect(pwaManifest.start_url).toBe("/");
  });

  it("lists 192 and 512 icons that exist in public/", () => {
    const sizes = (pwaManifest.icons ?? []).map((i) => i.sizes);
    expect(sizes).toContain("192x192");
    expect(sizes).toContain("512x512");
    for (const icon of pwaManifest.icons ?? []) {
      expect(existsSync(resolve(root, "public", icon.src.replace(/^\//, "")))).toBe(true);
    }
  });

  it("ships the apple-touch icon and favicon", () => {
    for (const f of ["apple-touch-icon.png", "favicon.svg", "favicon-32.png"]) {
      expect(existsSync(resolve(root, "public", f))).toBe(true);
    }
  });

  it("takes its colors from the design tokens", () => {
    const css = readFileSync(resolve(root, "src/styles/tokens.css"), "utf8");
    expect(css.toLowerCase()).toContain(`--q-sapphire-700: ${THEME_COLOR.toLowerCase()}`);
    expect(css.toLowerCase()).toContain(`--q-slate-50: ${BACKGROUND_COLOR.toLowerCase()}`);
    expect(pwaManifest.theme_color).toBe(THEME_COLOR);
    expect(pwaManifest.background_color).toBe(BACKGROUND_COLOR);
  });
});
