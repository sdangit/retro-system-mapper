const { test, expect } = require("@playwright/test");

// These cases exercise partial and niche systems outside the starter selection.
test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    const key = "retro-system-mapper:system-sets:v1:/";
    if (!localStorage.getItem(key))
      localStorage.setItem(key, JSON.stringify({ active: "All systems", custom: [] }));
  });
});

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
  await expect(cell.locator(".manual-pin")).toBeVisible();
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

test("manual picks survive removing and re-adding a handheld until reset", async ({ page }) => {
  await page.goto("/index.html");
  const summary = page.locator("#manual-summary");
  const pin = page.locator('#by-handheld [data-system="bally.astrocade"] .system-name .manual-pin');
  const edit = page.locator("#edit-primaries");
  const choose = page.locator(
    '#by-handheld [data-system="bally.astrocade"][data-state="primary"] .system-name',
  );
  await edit.click();
  await choose.click();
  await page.locator("#primary-target").selectOption("pocket-nova");
  await page.locator("#apply-primary").click();
  await expect(pin).toBeVisible();
  await expect(page.locator('#matrix [data-system="bally.astrocade"] .fit-button .manual-pin')).toHaveCount(
    1,
  );
  await expect(summary).toContainText("1 active · 0 inactive");
  const editor = page.getByText("Edit my handhelds", { exact: true });
  await editor.click();
  await page.getByRole("button", { name: "Reorder", exact: true }).click();
  await page.getByRole("button", { name: /^Remove .*Pocket Nova$/i }).click();
  await expect(summary).toContainText("0 active · 1 inactive");
  await expect(pin).toHaveCount(0);
  await editor.click();
  await choose.click();
  await expect(page.locator("#primary-inactive")).toContainText("Handheld removed");
  await expect(page.locator("#primary-target")).toHaveValue("pocket-nova");
  await page.locator("#apply-primary").click();
  await page.reload();
  await summary.click();
  await expect(page.locator("#manual-list")).toContainText("Pocket Nova");
  await page.locator("#manual-reset").click();
  await page.locator("#manual-cancel").click();
  await editor.click();
  const search = page.getByLabel("Find a handheld");
  if (!(await search.isVisible())) await page.locator("#collection-picker > summary").click();
  await search.fill("Pocket Nova");
  await page.locator("#model-results").selectOption("pocket-nova");
  await page.getByRole("button", { name: "Add handheld", exact: true }).click();
  await expect(pin).toHaveCount(1);
  await expect(summary).toContainText("1 active · 0 inactive");
  await summary.click();
  await page.locator("#manual-list button").click();
  await page.locator("#manual-apply").click();
  await expect(summary).toBeHidden();
  await page.reload();
  await expect(edit).toBeVisible();
  await expect(pin).toHaveCount(0);
});

test("reset all includes inactive picks and supports individual undo", async ({ page }) => {
  await page.goto("/index.html");
  await page.evaluate(() =>
    localStorage.setItem(
      "retro-system-mapper:criteria:v2:/index.html",
      JSON.stringify({
        picks: { '["bally.astrocade",""]': "pocket-nova", '["nintendo.ds",""]': "rc-anbernic-rg-dds" },
      }),
    ),
  );
  await page.reload();
  const summary = page.locator("#manual-summary");
  await page.locator("#edit-primaries").click();
  await expect(summary).toContainText("1 active · 1 inactive");
  await summary.click();
  await page.locator("#manual-reset").click();
  await page.locator("#manual-list li").filter({ hasText: "Pocket Nova" }).getByRole("button").click();
  await page.locator("#manual-apply").click();
  await expect(summary).toContainText("1 active · 0 inactive");
  await summary.click();
  await page.locator("#manual-reset").click();
  await page.locator("#manual-apply").click();
  await expect(summary).toBeHidden();
  await expect(page.locator("#edit-primaries")).toBeFocused();
  await expect(page.locator("#primary-changes")).toHaveText("2 changes");
  await page.locator("#revert-primaries").click();
  await expect(summary).toContainText("1 active · 1 inactive");
});

test("editing footer follows scrolling and reverts only this session's primary changes", async ({ page }) => {
  await page.goto("/index.html");
  const edit = page.locator("#edit-primaries");
  const footer = page.locator("#primary-session");
  const count = footer.locator("#primary-changes");
  const revert = footer.locator("#revert-primaries");
  const finish = footer.locator("#finish-primaries");
  const choose = async (id) => {
    await page
      .locator('#by-handheld [data-system="bally.astrocade"][data-state="primary"] .system-name')
      .click();
    await page.locator("#primary-target").selectOption(id);
    await page.locator("#apply-primary").click();
  };
  const savedPick = () =>
    page.evaluate(() => {
      const { picks } = JSON.parse(localStorage.getItem("retro-system-mapper:criteria:v2:/index.html"));
      return Object.entries(picks).find(([key]) => JSON.parse(key)[0] === "bally.astrocade")?.[1];
    });
  await expect(footer).toBeHidden();
  await edit.click();
  await expect(count).toHaveText("0 changes");
  await expect(revert).toBeDisabled();
  await choose("pocket-nova");
  await expect(count).toHaveText("1 change");
  expect(await savedPick()).toBe("pocket-nova");
  await page.evaluate(() => {
    window.scrollTo(0, document.documentElement.scrollHeight / 2);
    const table = document.querySelector("#by-handheld .table-scroll");
    table.scrollLeft = table.scrollWidth;
  });
  await expect(edit).not.toBeInViewport();
  await expect(footer).toBeInViewport({ ratio: 1 });
  await expect(finish).toBeInViewport({ ratio: 1 });
  await expect(revert).toBeInViewport({ ratio: 1 });
  await finish.click();
  await expect(footer).toBeHidden();
  await expect(edit).toHaveText("Edit primaries");
  expect(await savedPick()).toBe("pocket-nova");
  await edit.click();
  await expect(count).toHaveText("0 changes");
  await choose("");
  await expect(count).toHaveText("1 change");
  await choose("pocket-nova");
  await expect(revert).toBeDisabled();
  await choose("rc-anbernic-rg-476h");
  await choose("");
  await expect(count).toHaveText("1 change");
  await page.reload();
  await expect(count).toHaveText("1 change");
  await revert.click();
  expect(await savedPick()).toBe("pocket-nova");
  await expect(count).toHaveText("0 changes");
  await expect(revert).toBeDisabled();
  await expect(finish).toBeFocused();
  await edit.click();
  await expect(footer).toBeHidden();
});

test("reverting skips assignments replaced in another tab", async ({ page, context }) => {
  await page.goto("/index.html");
  await page.locator("#edit-primaries").click();
  await page
    .locator('#by-handheld [data-system="bally.astrocade"][data-state="primary"] .system-name')
    .click();
  await page.locator("#primary-target").selectOption("pocket-nova");
  await page.locator("#apply-primary").click();
  await expect(page.locator("#primary-changes")).toHaveText("1 change");
  const other = await context.newPage();
  await other.goto("/index.html");
  await other.locator("#manual-summary").click();
  await other.locator("#manual-reset").click();
  await other.locator("#manual-apply").click();
  await expect(page.locator("#primary-changes")).toHaveText("0 changes");
  await expect(page.locator("#revert-primaries")).toBeDisabled();
  await expect(page.locator("#manual-summary")).toBeHidden();
});
