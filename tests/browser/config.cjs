const { defineConfig } = require("@playwright/test");
const path = require("node:path");

const origin = "http://127.0.0.1:4173";
module.exports = defineConfig({
  testDir: __dirname,
  testMatch: "*.spec.cjs",
  outputDir: "../../.cache/browser-tests",
  workers: 2,
  use: { baseURL: origin, trace: "retain-on-failure" },
  projects: [
    { name: "desktop", use: { viewport: { width: 1280, height: 800 }, colorScheme: "light" } },
    { name: "portrait", use: { viewport: { width: 320, height: 640 }, colorScheme: "dark" } },
    { name: "landscape", use: { viewport: { width: 844, height: 390 }, colorScheme: "light" } },
  ],
  webServer: {
    command: "python3 -m http.server 4173 --bind 127.0.0.1 --directory dist",
    cwd: path.resolve(__dirname, "../.."),
    url: origin + "/index.html",
    stderr: "ignore",
  },
});
