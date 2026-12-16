import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

import { expect, test } from "@playwright/test";

const dist = resolve(import.meta.dirname, "../dist");

test("T-FE-02: the production build ships sw.js and a manifest with 192 and 512 icons", () => {
  expect(existsSync(resolve(dist, "sw.js")), "dist/sw.js (run `pnpm build` first)").toBe(true);
  const manifestPath = resolve(dist, "manifest.webmanifest");
  expect(existsSync(manifestPath), "dist/manifest.webmanifest").toBe(true);
  const manifest = JSON.parse(readFileSync(manifestPath, "utf8")) as { icons: Array<{ src: string; sizes: string }> };
  const sizes = manifest.icons.map((i) => i.sizes);
  expect(sizes).toContain("192x192");
  expect(sizes).toContain("512x512");
  for (const icon of manifest.icons) {
    expect(existsSync(resolve(dist, icon.src.replace(/^\//, ""))), `icon ${icon.src}`).toBe(true);
  }
});
