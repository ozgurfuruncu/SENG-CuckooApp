import { defineConfig } from "@playwright/test";

const baseURL = process.env.CUCKOO_WEB_URL;
if (!baseURL || !process.env.PILOT_PROJECT)
  throw new Error("Set CUCKOO_WEB_URL and PILOT_PROJECT to an isolated Compose project.");
export default defineConfig({
  testDir: "./tests/pilot",
  outputDir: "../.tools/pilot-browser",
  timeout: 120000,
  expect: { timeout: 9000 },
  workers: 1,
  use: {
    baseURL,
    actionTimeout: 15000,
    launchOptions: process.env.CUCKOO_CHROME_PATH
      ? { executablePath: process.env.CUCKOO_CHROME_PATH }
      : undefined,
  },
  projects: [
    { name: "desktop", use: { viewport: { width: 1366, height: 900 } } },
    { name: "mobile", use: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true } },
  ],
});
