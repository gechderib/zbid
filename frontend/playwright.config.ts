import { defineConfig, devices } from "@playwright/test";

/**
 * End-to-end tests run against a live stack (frontend + backend + seeded demo data), e.g. the
 * Docker Compose dev stack or `make up`. They never start a server themselves.
 *
 *   E2E_BASE_URL   where the app is served (default http://localhost:5173)
 *   E2E_PHONE      9-digit phone of a seeded bidder account   } the logged-in tests are
 *   E2E_PASSWORD   that account's password                    } skipped when these are unset
 *   E2E_CHROMIUM   optional path to a Chromium binary, if `npx playwright install` isn't used
 */
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:5173",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  // The app is mobile-only, so every test runs in a phone-sized Chromium.
  projects: [
    {
      name: "mobile",
      use: {
        ...devices["Pixel 7"],
        launchOptions: { executablePath: process.env.E2E_CHROMIUM || undefined },
      },
    },
  ],
});
