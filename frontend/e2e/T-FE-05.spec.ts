import { expect, test, type Page } from "@playwright/test";

import { downloadPeruPack } from "./helpers";
import { installApiMock } from "./fixtures/mockApi";

const VIEWPORTS = [
  { name: "mobile 375x812", width: 375, height: 812, mobile: true },
  { name: "desktop 1280x800", width: 1280, height: 800, mobile: false },
] as const;

/** A tiny valid-looking PDF: only the `%PDF-` signature and a size matter to the app. */
const SAMPLE_PDF = { name: "Course notes with a very long file name that must wrap inside the card.pdf", mimeType: "application/pdf", buffer: Buffer.from(`%PDF-1.4\n${" ".repeat(1024)}`) };

const MIN_TARGET = 48;
const MIN_GAP = 8;
const SELECTOR = 'button, a[href], input, select, textarea, [role="tab"]';

interface Box {
  label: string;
  left: number;
  top: number;
  right: number;
  bottom: number;
  width: number;
  height: number;
  /** Id of the nearest fixed/sticky ancestor layer, or "flow" for normal content. */
  layer: string;
  path: string;
}

/** Bounding boxes of every visible interactive element, with an ancestor path for nesting checks. */
async function targets(page: Page): Promise<Box[]> {
  return page.evaluate((selector) => {
    const els = Array.from(document.querySelectorAll<HTMLElement>(selector));
    const out: Box[] = [];
    interface Box {
      label: string; left: number; top: number; right: number; bottom: number; width: number; height: number; layer: string; path: string;
    }
    for (const el of els) {
      if (!el.checkVisibility({ visibilityProperty: true, opacityProperty: true })) continue;
      if ((el as HTMLInputElement).type === "hidden") continue;
      const r = el.getBoundingClientRect();
      if (r.width === 0 || r.height === 0) continue;
      let layer = "flow";
      let path = "";
      for (let n: HTMLElement | null = el; n; n = n.parentElement) {
        const position = getComputedStyle(n).position;
        if (layer === "flow" && (position === "fixed" || position === "sticky")) layer = `${position}:${n.tagName}:${n.getAttribute("aria-label") ?? n.className.slice(0, 20)}`;
        path = `${Array.prototype.indexOf.call(n.parentElement?.children ?? [], n)}/${path}`;
      }
      const label = (el.getAttribute("aria-label") || el.textContent || el.tagName).trim().slice(0, 40);
      out.push({ label: `${el.tagName.toLowerCase()} "${label}"`, left: r.left, top: r.top, right: r.right, bottom: r.bottom, width: r.width, height: r.height, layer, path });
    }
    return out;
  }, SELECTOR);
}

function touchViolations(boxes: Box[]): string[] {
  const problems: string[] = [];
  for (const b of boxes) {
    if (b.width < MIN_TARGET - 0.01 || b.height < MIN_TARGET - 0.01) {
      problems.push(`${b.label} is ${b.width.toFixed(1)}x${b.height.toFixed(1)}`);
    }
  }
  for (let i = 0; i < boxes.length; i++) {
    for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i];
      const b = boxes[j];
      if (a.path.startsWith(b.path) || b.path.startsWith(a.path)) continue; // nested, not adjacent
      // Content scrolls under fixed/sticky layers; overlap between layers is checked at the end of the scroll.
      if (a.layer !== b.layer) continue;
      const dx = Math.max(a.left - b.right, b.left - a.right, 0);
      const dy = Math.max(a.top - b.bottom, b.top - a.bottom, 0);
      const gap = Math.hypot(dx, dy);
      if (gap < MIN_GAP - 0.01) problems.push(`${a.label} and ${b.label} are ${gap.toFixed(1)}px apart`);
    }
  }
  return problems;
}

/** At the end of the scroll, nothing in the normal flow that is on screen may sit under a fixed or sticky layer. */
async function coveredAtEnd(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const main = document.querySelector("main");
    if (!main) return [];
    main.scrollTop = main.scrollHeight;
    const hidden: string[] = [];
    const area = main.getBoundingClientRect();
    for (const el of document.querySelectorAll<HTMLElement>('main button, main a[href], main input, main select, main textarea, main [role="tab"]')) {
      if (!el.checkVisibility({ visibilityProperty: true })) continue;
      const r = el.getBoundingClientRect();
      if (r.width === 0 || r.height === 0 || r.bottom <= area.top || r.top >= area.bottom) continue;
      if (r.top < area.top || r.bottom > area.bottom) continue; // partly scrolled out of the content area
      const x = Math.min(Math.max(r.left + r.width / 2, 1), window.innerWidth - 1);
      const y = Math.min(Math.max(r.top + r.height / 2, 1), window.innerHeight - 1);
      const top = document.elementFromPoint(x, y);
      if (top && !el.contains(top) && !top.contains(el)) {
        hidden.push(`${(el.getAttribute("aria-label") || el.textContent || el.tagName).trim().slice(0, 40)} is covered by ${top.tagName.toLowerCase()} "${(top.textContent ?? "").trim().slice(0, 30)}"`);
      }
    }
    main.scrollTop = 0;
    return hidden;
  });
}

async function expectNoOverflow(page: Page, where: string) {
  const { scroll, inner } = await page.evaluate(() => ({
    scroll: document.documentElement.scrollWidth,
    inner: window.innerWidth,
  }));
  expect(scroll, `${where}: scrollWidth ${scroll} > innerWidth ${inner}`).toBeLessThanOrEqual(inner);
}

for (const vp of VIEWPORTS) {
  test.describe(`T-FE-05 ${vp.name}`, () => {
    test.use({ viewport: { width: vp.width, height: vp.height }, hasTouch: vp.mobile, isMobile: vp.mobile });

    test(`T-FE-05: no horizontal overflow and ${vp.mobile ? "48px targets with 8px gaps" : "layout fits"} on every main screen`, async ({ page, context }) => {
      await installApiMock(context);
      const readerPath = await downloadPeruPack(page);
      expect(readerPath).toMatch(/^\/reader\//);

      const screens: Array<{ where: string; open: () => Promise<void> }> = [
        { where: "/explore", open: async () => { await page.goto("/explore"); await expect(page.getByRole("heading", { name: "Explore" })).toBeVisible(); } },
        {
          where: "/explore with a guided route",
          open: async () => {
            await page.goto("/explore");
            await page.getByLabel("Start").selectOption({ label: "Peru" });
            await page.getByLabel("Goal").selectOption({ label: "Lake Titicaca" });
            await page.getByRole("button", { name: "Suggest Route" }).click();
            await expect(page.getByRole("heading", { name: "Essential readings" })).toBeVisible();
          },
        },
        {
          where: "/explore with Add Course PDF open and a file chosen",
          open: async () => {
            await page.goto("/explore");
            await page.getByRole("button", { name: "Add Course PDF" }).click();
            await page.getByLabel("Choose PDF").setInputFiles(SAMPLE_PDF);
            await expect(page.getByRole("button", { name: "Save on This Device" })).toBeEnabled();
            await page.getByRole("button", { name: "Save on This Device" }).click();
            await expect(page.getByText(/stays on this device only/)).toBeVisible();
            await page.getByLabel("Editor key").fill("test-key");
            await page.getByRole("button", { name: "Confirm Upload" }).click();
            await expect(page.getByText("E2E Course Notes")).toBeVisible();
          },
        },
        {
          where: "/library with My PDFs",
          open: async () => {
            await page.goto("/library");
            await expect(page.getByRole("heading", { name: "My PDFs" })).toBeVisible();
            await expect(page.getByRole("button", { name: /^Open Course notes/ })).toBeVisible();
          },
        },
        { where: "/library", open: async () => { await page.goto("/library"); await expect(page.getByText("Verify Integrity (SHA-256)")).toBeVisible(); } },
        { where: "/pending", open: async () => { await page.goto("/pending"); await expect(page.getByRole("heading", { name: "Pending" })).toBeVisible(); } },
        { where: "/settings", open: async () => { await page.goto("/settings"); await expect(page.getByRole("switch", { name: /telemetry/i })).toBeVisible(); } },
        {
          where: "/planner/automation_peru with results",
          open: async () => {
            await page.goto("/planner/automation_peru");
            await expect(page.getByRole("button", { name: "Pin as Essential" }).first()).toBeVisible();
          },
        },
        {
          where: "/planner with AI Inspector ON",
          open: async () => {
            await page.goto("/planner/automation_peru");
            await page.getByRole("button", { name: "AI Inspector: OFF" }).click();
            await expect(page.getByRole("button", { name: "Collapse AI Inspector" })).toBeVisible();
          },
        },
        { where: "reader", open: async () => { await page.goto(readerPath); await expect(page.getByRole("region", { name: "Study Notes" })).toBeVisible(); } },
        {
          where: "/admin unlocked",
          open: async () => {
            await page.goto("/admin");
            await page.getByLabel("Admin key").fill("test-key");
            await page.getByRole("button", { name: "Unlock Console" }).click();
            await expect(page.getByRole("tab", { name: "Telemetry & Quarantine" })).toBeVisible();
          },
        },
      ];

      const failures: string[] = [];
      for (const screen of screens) {
        await screen.open();
        const where = `${screen.where} @ ${vp.name}`;
        const { scroll, inner } = await page.evaluate(() => ({ scroll: document.documentElement.scrollWidth, inner: window.innerWidth }));
        if (scroll > inner) failures.push(`${where}: scrollWidth ${scroll} > innerWidth ${inner}`);
        if (vp.mobile) {
          failures.push(...touchViolations(await targets(page)).map((p) => `${where}: ${p}`));
          failures.push(...(await coveredAtEnd(page)).map((p) => `${where}: ${p}`));
        }
      }
      // Remaining admin tabs.
      for (const tab of ["Champion vs Challenger", "Model Registry & Rollback", "Pipelines & Live Chaos Tests"]) {
        await page.getByRole("tab", { name: tab }).click();
        const where = `/admin tab ${tab} @ ${vp.name}`;
        const { scroll, inner } = await page.evaluate(() => ({ scroll: document.documentElement.scrollWidth, inner: window.innerWidth }));
        if (scroll > inner) failures.push(`${where}: scrollWidth ${scroll} > innerWidth ${inner}`);
        if (vp.mobile) failures.push(...touchViolations(await targets(page)).map((p) => `${where}: ${p}`));
      }
      await expectNoOverflow(page, vp.name);
      expect(failures, failures.join("\n")).toEqual([]);
    });
  });
}
