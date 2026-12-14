import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests",
  workers: 1,
  timeout: 60_000,
  use: { baseURL: "http://127.0.0.1:3000", viewport: { width: 1366, height: 900 },
    channel: process.env.SHELFPILOT_BROWSER ?? "msedge" },
});
