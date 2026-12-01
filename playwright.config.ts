import { defineConfig } from "@playwright/test";

// The tests run their own servers and database, so they never change your data.
const BACKEND_URL = "http://127.0.0.1:8100";
const DASHBOARD_URL = "http://localhost:5174";

export default defineConfig({
  testDir: "e2e",
  outputDir: "e2e/test-results",
  reporter: "list",
  workers: 1,
  use: { baseURL: DASHBOARD_URL },
  webServer: [
    {
      command:
        "uv run -m backend.reset && uv run -m uvicorn backend.main:app --port 8100 --timeout-graceful-shutdown 1",
      url: `${BACKEND_URL}/api/health`,
      env: { UNDERCOVER_DB: "e2e/e2e.db" },
    },
    {
      command: "npx vite dashboard --port 5174 --strictPort",
      url: DASHBOARD_URL,
      env: { BACKEND_URL },
    },
  ],
});
