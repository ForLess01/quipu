import { defineConfig } from "@playwright/test";

const baseURL = "http://127.0.0.1:14765";
const apiURL = "http://127.0.0.1:18765";

export default defineConfig({
  testDir: "e2e-real",
  workers: 1,
  retries: 0,
  reporter: "list",
  timeout: 60_000,
  expect: { timeout: 10_000 },
  use: { baseURL, browserName: "chromium", serviceWorkers: "allow" },
  webServer: [
    {
      cwd: "../backend",
      command: "uv run --no-sync python -B -m tests.e2e.serve_guided",
      url: `${apiURL}/openapi.json`,
      env: { QUIPU_E2E_API_PORT: new URL(apiURL).port },
      gracefulShutdown: { signal: "SIGTERM", timeout: 5000 },
    },
    {
      command: `pnpm exec vite preview --host 127.0.0.1 --port ${new URL(baseURL).port} --strictPort --bypass-lock`,
      env: { QUIPU_E2E_API_URL: apiURL },
      url: baseURL,
    },
  ],
});
