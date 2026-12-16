import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import { describe, expect, it } from "vitest";

import { extractUiStrings, findSpanish } from "./spanishScan";

const srcRoot = resolve(import.meta.dirname, "..");

function walk(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const full = join(dir, name);
    if (statSync(full).isDirectory()) {
      return relative(srcRoot, full) === "test" ? [] : walk(full);
    }
    return /\.(ts|tsx)$/.test(name) && !/\.test\.(ts|tsx)$/.test(name) ? [full] : [];
  });
}

describe("T-FE-03: no Spanish UI strings in frontend/src", () => {
  it("detector flags Spanish text", () => {
    expect(findSpanish("Buscar en la Biblioteca")).toEqual(
      expect.arrayContaining(["Buscar", "Biblioteca"]),
    );
    expect(findSpanish("Configuración")).toContain("Configuración");
    expect(findSpanish("Sin conexión")).toContain("sin conexión");
    expect(findSpanish("canción")).toContain("accented Spanish character");
  });

  it("detector accepts the English UI copy", () => {
    for (const ok of [
      "Search Local Library",
      "Offline · Local Library",
      "Back Online",
      "Download Offline Pack",
      "Settings",
      "Pending",
    ]) {
      expect(findSpanish(ok)).toEqual([]);
    }
  });

  it("detector extracts string literals and JSX text", () => {
    const strings = extractUiStrings(`const a = "Buscar"; return <p>Guardar ahora</p>;`);
    expect(strings).toEqual(expect.arrayContaining(["Buscar", "Guardar ahora"]));
  });

  it("finds 0 Spanish strings in non-test sources", () => {
    const files = walk(srcRoot);
    expect(files.length).toBeGreaterThan(0);
    const offenders: string[] = [];
    for (const file of files) {
      for (const s of extractUiStrings(readFileSync(file, "utf8"))) {
        const hits = findSpanish(s);
        if (hits.length) offenders.push(`${relative(srcRoot, file)}: "${s}" -> ${hits.join(", ")}`);
      }
    }
    expect(offenders).toEqual([]);
  });
});
