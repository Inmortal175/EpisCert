import { defineConfig, devices } from "@playwright/test";

// Con PLAYWRIGHT_BASE_URL se prueba un stack ya levantado (p. ej. `:prod` en
// `https://host/cert`); sin ella se levanta `npm run dev`.
const externalBaseUrl = process.env.PLAYWRIGHT_BASE_URL;
const baseURL = (externalBaseUrl ?? "http://localhost:3000").replace(/\/?$/, "/");

export default defineConfig({
  testDir: "./tests/e2e",
  globalSetup: "./tests/e2e/global-setup.ts",
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  reporter: "list",
  use: {
    baseURL,
    // El edge local usa un certificado autofirmado.
    ignoreHTTPSErrors: true,
    trace: "on-first-retry",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
  webServer: externalBaseUrl
    ? undefined
    : {
        command: "npm run dev",
        url: baseURL,
        reuseExistingServer: !process.env.CI,
        timeout: 120_000,
      },
});
