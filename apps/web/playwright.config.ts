import { defineConfig } from "@playwright/test";
const baseURL = process.env.LIFESYNC_E2E_ORIGIN ?? "http://127.0.0.1:4260";
export default defineConfig({
  testDir: "./tests",
  timeout: 60000,
  expect: { timeout: 12000 },
  workers: 1,
  reporter: "list",
  use: {
    baseURL,
    actionTimeout: 15000,
    channel: process.env.BROWSER_CHANNEL || "chrome",
    ignoreHTTPSErrors: !!process.env.LIFESYNC_E2E_ORIGIN,
    viewport: { width: 1366, height: 900 },
  },
  webServer: process.env.LIFESYNC_E2E_ORIGIN
    ? undefined
    : {
        command: "python -m http.server 4260 --bind 127.0.0.1 --directory out",
        url: baseURL,
        stderr: "ignore",
      },
});
