const { test, expect } = require("@playwright/test");
const fs = require("node:fs/promises");

test("handheld totals count matching systems once across modes and views", async ({ page }) => {
  await page.goto("/index.html");
  const search = page.locator("#system-search");
  await search.fill("Atari 7800 ProSystem");
  const totals = page.locator('th[data-device="pocket-nova"] .placement-counts');
  await expect(totals).toHaveText(["★ 0 ◎ 1", "★ 0 ◎ 1"]);
  await page.locator("#edit-primaries").click();
  const entries = page.locator('#by-handheld td[data-device="pocket-nova"] li[data-system="atari.7800"]');
  await expect(page.locator("#priority")).toHaveValue("controls");
  await expect(page.locator("#mode-visibility")).toHaveValue("auto");
  await expect(entries.locator(".system-disclosure .mode-suffix")).toBeHidden();
  await expect(entries.locator(".system-disclosure .mode-suffix")).toHaveCount(1);
  await entries.locator(".system-name").click();
  await page.locator("#primary-target").selectOption("pocket-nova");
  await page.locator("#apply-primary").click();
  await expect(entries).toHaveCount(2);
  await expect(entries.locator(".system-name .mode-suffix:visible")).toHaveCount(2);
  await expect(totals).toHaveText(["★ 1 ◎ 0", "★ 1 ◎ 0"]);
  await page.locator('.view-links a[href="#matrix"]').click();
  const pinned = page.locator('#matrix .compact-headers [data-device="pocket-nova"] .placement-counts');
  await expect(pinned).toHaveText("★ 1 ◎ 0");
  await page.locator("#filter-toggle").click();
  await page.getByRole("button", { name: "Show only Also fits" }).click();
  await expect(pinned).toHaveText("★ 0 ◎ 1");
  await page.locator("#placement-filter-all").click();
  await search.fill("no such system");
  await expect(totals).toHaveText(["★ 0 ◎ 0", "★ 0 ◎ 0"]);
  await page.locator("#mapping-settings summary").click();
  await page.locator("#placement").selectOption("single");
  await expect(totals).toHaveText(["★ 0", "★ 0"]);
  await expect(pinned).toHaveText("★ 0");
});

test("the legend counts unique systems across handhelds and separates partial from unplaced", async ({
  page,
}) => {
  await page.goto("/systems.html");
  await page.locator("#active-set").selectOption("All systems");
  await page.locator("#apply-systems").click();
  await page.goto("/index.html");
  const legend = page.locator(".assignment-key");
  const counts = legend.locator("strong");
  const search = page.locator("#system-search");
  const expected = await page.locator("#matrix tbody tr").evaluateAll((rows) => {
    const primary = new Set();
    const secondary = new Set();
    for (const row of rows) {
      const key = row.dataset.system;

      if (row.querySelector('td[data-state="primary"]')) primary.add(key);
      if (row.querySelector('td[data-state="secondary"]')) secondary.add(key);
    }
    return [primary.size, secondary.size].map(String);
  });
  await expect(counts).toHaveText(expected);
  await search.fill("Atari 7800 ProSystem");
  await expect(counts).toHaveText(["1", "1"]);
  await page.locator('.view-links a[href="#matrix"]').click();
  await expect(legend).toBeVisible();
  await expect(counts).toHaveText(["1", "1"]);
  await search.fill("nintendo.game-and-watch");
  await expect(counts.nth(0)).toHaveText("1");
  await expect(page.locator("#coverage-unplaced")).toHaveText("0");
  await page.locator("#filter-toggle").click();
  await page.getByRole("button", { name: "Show only Unplaced modes" }).click();
  await expect(counts.nth(0)).toHaveText("1");
  await expect(page.locator("#matrix tbody tr:visible:not([data-unplaced])")).toHaveCount(0);
  await search.fill("runtime.flash");
  await expect(counts).toHaveText(["0", "0"]);
  await expect(page.locator("#coverage-unplaced")).toHaveText("1");
  await page.locator("#placement-filter-all").click();
  await expect(counts).toHaveText(expected);
  await page.locator("#mapping-settings summary").click();
  await page.locator("#placement").selectOption("single");
  await expect(legend.locator('[data-key="secondary"]')).toBeHidden();
  await expect(counts.nth(0)).toHaveText(expected[0]);
});

test("set summary stays distinct from matches and toolbar actions", async ({ page }) => {
  const name = "My handheld and home console collection for travel and games";
  await page.addInitScript((name) => {
    localStorage.setItem(
      "retro-system-mapper:system-sets:v1:/",
      JSON.stringify({
        active: name,
        custom: [{ name, ids: ["atari.lynx", "sony.psp", "nintendo.ds"] }],
      }),
    );
  }, name);
  await page.goto("/index.html");
  await expect(page.locator("#system-set-name")).toHaveText(name);
  await expect(page.locator("#coverage-total")).toHaveText("3");
  await expect(page.getByRole("link", { name: "Manage sets" })).toHaveAttribute("href", "systems.html");
  const edit = page.locator("#edit-primaries");
  await edit.click();
  await expect(edit).toHaveText("Done editing");
  await expect(edit).toHaveAttribute("aria-pressed", "true");
  await page.locator("#system-search").fill("atari");
  await expect(page.locator("#matching-systems")).toHaveText("Showing 1 of 3 systems");
  await page.reload();
  await expect(edit).toHaveText("Done editing");
  await edit.click();
  await expect(edit).toHaveText("Edit primaries");
  const toggle = page.locator("#filter-toggle");
  await toggle.click();
  const panel = page.locator("#placement-filter");
  await expect(toggle).toHaveAttribute("aria-expanded", "true");
  const toolbarBox = await page.locator(".table-tools").boundingBox();
  const panelBox = await panel.boundingBox();
  expect(panelBox.width).toBeCloseTo(toolbarBox.width);
  expect(panelBox.y).toBeGreaterThanOrEqual(toolbarBox.y + toolbarBox.height);
  await page.locator("#group").selectOption("Consoles");
  await expect(page.locator("#matching-systems")).toHaveText("Showing 0 of 3 systems");
  await expect(page.locator("#coverage-total")).toHaveText("3");
  await page.locator("#placement-filter-all").click();
  await expect(page.locator("#matching-systems")).toBeEmpty();
  await toggle.click();
  await expect(panel).toBeHidden();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth),
  ).toBeLessThanOrEqual(1);
});

test("all qualifying handhelds includes other aspect groups without changing the primary", async ({
  page,
}) => {
  await page.goto("/index.html");
  await page.evaluate(() =>
    localStorage.setItem(
      "retro-system-mapper:collection:v2:/",
      JSON.stringify({ ids: ["cube-xx", "rc-zero-40"], order: "individual" }),
    ),
  );
  await page.reload();
  await page.locator("#mapping-settings summary").click();
  const placement = page.locator("#placement");
  const row = page.locator('#matrix tr[data-system="arcade.mame-vertical"]');
  await expect(placement).toHaveValue("overlap");
  await expect(row.locator("td")).toHaveText(["—", "Primary"]);
  await placement.selectOption("all");
  const download = page.waitForEvent("download");
  await page.locator("#export-mapping").click();
  const snapshot = JSON.parse(await fs.readFile(await (await download).path(), "utf8"));
  expect(snapshot.systems["arcade.mame-vertical"].targets).toEqual({
    "cube-xx": "secondary",
    "rc-zero-40": "primary",
  });
  await expect(row.locator("td")).toHaveText(["Also fits", "Primary"]);
  await expect(page.locator('#matrix tr[data-system="arcade.fbneo-vertical"] td')).toHaveText([
    "Also fits",
    "Primary",
  ]);
  await page.locator("#minimum").fill("76");
  await page.locator("#minimum").blur();
  await expect(row.locator("td")).toHaveText(["—", "Primary"]);
  await page.locator("#minimum").fill("60");
  await page.locator("#minimum").blur();
  await page.reload();
  await expect(placement).toHaveValue("all");
  const item = page.locator('#by-handheld td[data-device="cube-xx"] li[data-system="arcade.mame-vertical"]');
  await expect(item).toHaveAttribute("data-state", "secondary");
  await item.locator("a").first().click();
  await expect(page.locator('#devices [data-device="cube-xx"]')).toContainText("Also fits");
  await expect(page.locator('#devices [data-device="rc-zero-40"]')).toContainText("Primary");
});
