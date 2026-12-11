import { defineConfig } from "@playwright/test";

const baseURL = "http://127.0.0.1:4175";
// Live identity build (VITE_IDENTITY_API=live). Its tests stub /api/v1 with page.route,
// so no backend is needed; it checks the browser wiring, not the server.
const liveURL = "http://127.0.0.1:4176";

export default defineConfig({
  outputDir: "../.tools/lovable-browser",
  use: {
    launchOptions: process.env.CUCKOO_CHROME_PATH
      ? { executablePath: process.env.CUCKOO_CHROME_PATH }
      : undefined,
  },
  projects: [
    {
      name: "desktop",
      testDir: "./tests/browser",
      use: { baseURL, viewport: { width: 1280, height: 900 } },
    },
    {
      name: "mobile",
      testDir: "./tests/browser",
      use: {
        baseURL,
        viewport: { width: 390, height: 844 },
        isMobile: true,
        hasTouch: true,
      },
    },
    {
      name: "live-desktop",
      testDir: "./tests/browser-live",
      use: { baseURL: liveURL, viewport: { width: 1280, height: 900 } },
    },
  ],
  webServer: [
    {
      command: "npm run preview -- --host 127.0.0.1 --port 4175 --strictPort",
      url: baseURL,
    },
    {
      command:
        "npx vite build --outDir dist-live --emptyOutDir && npx vite preview --outDir dist-live --host 127.0.0.1 --port 4176 --strictPort",
      url: liveURL,
      env: { VITE_IDENTITY_API: "live", VITE_API_BASE_URL: "/api/v1" },
    },
  ],
});
