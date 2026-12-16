import { defineConfig } from "@playwright/test";

/**
 * Offline E2E gates (docs/17 T-FE-02, T-FE-05, T-E2E-01..04).
 * Run `pnpm build && pnpm exec playwright test` (the `e2e` script does both): the specs drive the
 * production build served by `vite preview`, so the service worker and manifest are the real ones.
 * The backend is not needed: `/api/**` is mocked per context by `e2e/fixtures/mockApi.ts`.
 */
export default defineConfig({
  testDir: "e2e",
  testMatch: /.*\.spec\.ts/,
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [["list"]],
  timeout: 60_000,
  expect: { timeout: 10_000 },
  use: {
    baseURL: "http://localhost:4173",
    serviceWorkers: "allow",
  },
  webServer: {
    command: "pnpm exec vite preview --port 4173 --strictPort --bypass-lock",
    url: "http://localhost:4173",
    reuseExistingServer: false,
    timeout: 30_000,
  },
  projects: [{ name: "chromium", use: { browserName: "chromium" } }],
});
