import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests", testMatch: "**/*.spec.mjs", workers: 1, retries: 0,
  timeout: 620_000, expect: { timeout: 10_000 }, reporter: "list",
  outputDir: "./test-results",
  use: { browserName: "chromium", channel: "msedge", headless: true, acceptDownloads: true, actionTimeout: 15_000 },
});
