const { test, expect } = require("@playwright/test");
const { readFile } = require("node:fs/promises");
const { resolve } = require("node:path");

test("the initial controls reserve the final table position", async ({ page }) => {
  // Take the first measurement before the inline scripts run, even on a fast local server.
  for (const [file, selector] of [
    ["index", "#by-handheld table"],
    ["systems", "#library-table"],
  ]) {
    const url = "/" + file + ".html";
    const html = await readFile(resolve(__dirname, "../../dist", file + ".html"), "utf8");
    await page.route(url, (route) =>
      route.fulfill({
        contentType: "text/html; charset=utf-8",
        body: html.replace(
          "</main>",
          `</main><script>
        window.firstTop = document.querySelector("${selector}").getBoundingClientRect().top;
      </script>`,
        ),
      }),
    );
    await page.goto(url);
    const delta = await page
      .locator(selector)
      .evaluate((node) => node.getBoundingClientRect().top - window.firstTop);
    expect(Math.abs(delta), file).toBeLessThanOrEqual(2);
    await expect(page.locator(".theme-control")).toBeVisible();
  }
});

test.describe("static reports", () => {
  test.use({ javaScriptEnabled: false });
  test("the system lists and category filter work without scripts", async ({ page }) => {
    await page.goto("/index.html");
    await expect(page.locator("#group")).toBeVisible();
    await page.selectOption("#group", "Handhelds");
    await expect(page.locator('#by-handheld li[data-kind="console"]').first()).toBeHidden();
    await expect(page.locator('#by-handheld li[data-kind="handheld"]').first()).toBeVisible();
    await page.goto("/systems.html");
    await expect(page.locator("#library-table .group-row").first()).toContainText("Consoles");
    await expect(page.locator("#library-table tr[data-system]").first()).toBeVisible();
    await page.goto("/display.html");
    await expect(page.locator("#comparison-report")).toBeVisible();
  });
});
