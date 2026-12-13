import { defineConfig } from "@playwright/test";

const baseURL = process.env.CUCKOO_WEB_URL;
if (!baseURL) {
  throw new Error("Set CUCKOO_WEB_URL to an isolated live-mode Compose frontend.");
}

export default defineConfig({
  testDir: "./tests/browser-acceptance",
  outputDir: "../.tools/sprint3-browser-acceptance",
  timeout: 90_000,
  use: {
    baseURL,
    viewport: { width: 1280, height: 900 },
    launchOptions: process.env.CUCKOO_CHROME_PATH
      ? { executablePath: process.env.CUCKOO_CHROME_PATH }
      : undefined,
  },
});
