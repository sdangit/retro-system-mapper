const { test, expect } = require("@playwright/test");

test("excluded systems track primaries across tabs before and after Apply", async ({ page, context }) => {
  await page.goto("/systems.html");
  const other = await context.newPage();
  await other.goto("/index.html");
  const collection = (ids) =>
    other.evaluate(
      (ids) =>
        localStorage.setItem(
          "retro-system-mapper:collection:v2:/",
          JSON.stringify({ ids, order: "individual" }),
        ),
      ids,
    );
  await collection(["g350", "rg477v", "pocket-nova"]);
  await page.locator("#library-search").fill("Bally Astrocade");
  const row = page.locator('tr[data-system="bally.astrocade"]');
  const cell = row.locator(".primary-cell");
  const box = row.locator("input");
  await expect(cell).toContainText("RG477");
  await box.uncheck();
  await expect(page.locator("#library-status")).toHaveText("1 pending exclusion · 1 mapped");
  await other.evaluate(() =>
    localStorage.setItem(
      "retro-system-mapper:criteria:v2:/index.html",
      JSON.stringify({ priority: "controls", picks: { '["bally.astrocade",""]': "g350" } }),
    ),
  );
  await expect(cell).toContainText("G350");
  await collection([]);
  await expect(cell).toHaveText("Unplaced");
  await expect(page.locator("#library-status")).toHaveText("1 pending exclusion · 1 unplaced");
  await expect(box).not.toBeChecked();
  await collection(["odin-3"]);
  await expect(cell).toContainText(/Odin/i);
  await expect(box).not.toBeChecked();
  await page.locator("#apply-systems").click();
  await expect(cell).toContainText(/Odin/i);
  await page.reload();
  await page.locator("#library-show").selectOption("excluded");
  await expect(cell).toContainText(/Odin/i);
  await collection([]);
  await expect(cell).toHaveText("Unplaced");
  await page.locator("#library-show").selectOption("unplaced");
  await expect(box).not.toBeChecked();
  await collection(["odin-3"]);
  await page.locator("#library-show").selectOption("mapped");
  await expect(cell).toContainText(/Odin/i);
  await box.check();
  await expect(cell).toContainText(/Odin/i);
  await page.locator("#apply-systems").click();
  await expect(cell).toContainText(/Odin/i);
});

test("mode details and bulk exclusion counts follow mapping filters", async ({ page }) => {
  await page.goto("/systems.html");
  const show = page.locator("#library-show");
  await show.selectOption("mapped");
  const lynx = page.locator('tr[data-system="atari.lynx"]');
  await lynx.locator("summary").click();
  await expect(lynx.locator("details")).toContainText(/portrait/i);
  await expect(lynx.locator("details div")).toHaveCount(2);
  for (const state of ["partial", "unplaced"]) {
    await show.selectOption(state);
    const cells = page.locator("tbody .primary-cell");
    expect(await cells.count()).toBeGreaterThan(0);
    await expect(page.locator('tbody .primary-cell:not([data-state="' + state + '"])')).toHaveCount(0);
    await page.locator("#exclude-matches").click();
  }
  await expect(page.locator("#library-status")).toContainText(/partially mapped · \d+ unplaced/);
  await page.locator("#discard-systems").click();
  await expect(page.locator("#apply-systems")).toBeDisabled();
});
