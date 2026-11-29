import { defineConfig } from "@playwright/test";

// S0009 (BUILD-01): the same specs and fixtures run in Chromium and Firefox, one project after
// the other (workers: 1) against one stack, so recorder counts stay per project. The report
// records each browser's version and per-spec result.
const chromiumPath = process.env.PW_CHROMIUM_PATH; // optional: a locally installed Chromium

export default defineConfig({
  testDir: "./e2e",
  timeout: 120_000,
  expect: { timeout: 15_000 },
  workers: 1,
  fullyParallel: false,
  retries: 0,
  reporter: [["list"], ["json", { outputFile: "e2e/results/report.json" }]],
  use: {
    baseURL: "http://localhost:4173",
    trace: "retain-on-failure",
  },
  webServer: {
    command: "pnpm exec vite preview --port 4173 --strictPort",
    url: "http://localhost:4173",
    env: { BRAIN_ENGINE_URL: "http://localhost:8101" },
    reuseExistingServer: false,
    timeout: 60_000,
  },
  projects: [
    {
      name: "chromium",
      use: {
        browserName: "chromium",
        launchOptions: chromiumPath ? { executablePath: chromiumPath } : {},
      },
    },
    { name: "firefox", use: { browserName: "firefox" } },
  ],
});
