import { defineConfig, devices } from "@playwright/test";

/** Servers, database and test accounts are prepared by scripts/tasks.py (check). */
export default defineConfig({
  testDir: ".",
  timeout: 20_000,
  fullyParallel: true,
  workers: 3,
  forbidOnly: !!process.env.CI,
  reporter: "list",
  use: {
    baseURL: process.env.E2E_BASE_URL,
    locale: "es-ES",
    screenshot: "only-on-failure",
  },
  projects: [
    { name: "escritorio", use: { ...devices["Desktop Chrome"] } },
    { name: "movil", use: { ...devices["Pixel 7"] } },
  ],
});
