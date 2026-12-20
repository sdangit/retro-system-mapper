const { test, expect } = require("@playwright/test");
const { AxeBuilder } = require("@axe-core/playwright");

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    if (localStorage.getItem("retro-system-mapper:criteria:v2:/index.html")) return;
    localStorage.setItem(
      "retro-system-mapper:collection:v2:/",
      JSON.stringify({
        ids: ["rc-anbernic-rg-ds-plus", "rc-anbernic-rg-dds"],
        order: "individual",
      }),
    );
    localStorage.setItem(
      "retro-system-mapper:criteria:v2:/index.html",
      JSON.stringify({
        picks: {},
        priority: "controls",
        scaling: "aspect",
        allowDifferent: true,
        useOnePanel: true,
        minimum: 60,
        placement: "overlap",
      }),
    );
  });
  await page.goto("/index.html");
});

test("vertical arcade games explain near misses and verify a change without applying it", async ({
  page,
}) => {
  for (const core of ["fbneo", "mame"]) {
    await page.locator("#system-search").fill(core);
    const item = page.locator('#outside li[data-system="arcade.' + core + '-vertical"]');
    await expect(item.locator(".placement-hint")).toBeVisible();
    await expect(item.locator(".placement-hint")).toContainText("3.75 percentage points short");
    await item.locator(".system-name").click();
    const dialog = page.locator("#unplaced-info");
    await expect(dialog.locator(".diagnosis-summary")).toContainText("56.25%");
    const suggestion = dialog.locator(".placement-suggestion");
    await expect(suggestion).toContainText("from 60% to 56%");
    await expect(suggestion).toContainText("Would be primary · Anbernic RG DS Plus · upper panel");
    await expect(suggestion).toContainText("Would also fit · Anbernic RG DDS · lower panel");
    const cards = dialog.locator(".device-checks section");
    await expect(cards.first()).toContainText("upper panel / lower panel");
    await expect(cards.last()).toContainText("upper panel · 45%");
    await expect(cards.last().locator("a")).toHaveAttribute("href", /layout=lower/);
    await expect(dialog.getByText("Full review")).toHaveAttribute(
      "href",
      "review.html#arcade." + core + "-vertical",
    );
    expect(await dialog.evaluate((el) => el.scrollWidth - el.clientWidth)).toBeLessThanOrEqual(1);
    if (core === "fbneo") {
      const result = await new AxeBuilder({ page })
        .include("#unplaced-info")
        .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
        .analyze();
      expect(result.violations.map((v) => v.id)).toEqual([]);
    }
    await dialog.getByRole("button", { name: "Mapping settings" }).click();
    await expect(page.locator("#minimum")).toHaveValue("60");
    await expect(page.locator("#minimum")).toBeFocused();
  }
  await page.locator("#minimum").fill("57");
  await page.locator("#minimum").blur();
  await expect(page.locator('#outside li[data-system="arcade.mame-vertical"]')).toHaveCount(1);
  await page.locator("#minimum").fill("56");
  await page.locator("#minimum").blur();
  const row = page.locator('#matrix tr[data-system="arcade.mame-vertical"]');
  await expect(row.locator("td")).toHaveText(["Primary", "Also fits"]);
});

test("hidden explanations keep matrix access and disabled panels suggest only a verified change", async ({
  page,
}) => {
  await page.locator("#mapping-settings summary").click();
  await page.locator("#use-one-panel").uncheck();
  await page.locator("#filter-toggle").click();
  await page.locator("#reason-visibility").selectOption("hide");
  await page.locator("#system-search").fill("fbneo");
  await page.locator('.view-links a[href="#matrix"]').click();
  const row = page.locator('#matrix tr[data-system="arcade.fbneo-horizontal"]');
  await expect(row.locator(".placement-hint")).toHaveCount(0);
  await row.locator("td button").last().click();
  const dialog = page.locator("#unplaced-info");
  await expect(dialog.locator("h3").first()).toHaveText("Anbernic RG DDS");
  await expect(dialog.locator(".placement-suggestion")).toContainText("Allow single-screen games");
  await dialog.getByText("Close").click();
  await page.locator('#matrix tr[data-system="arcade.fbneo-vertical"] .system-name').click();
  await expect(dialog.locator(".placement-suggestion")).toHaveCount(0);
});

test("PS4 uses the DDS with a digital warning and shows distinct failures at 94%", async ({ page }) => {
  await page.locator("#system-search").fill("sony.ps4");
  const rows = page.locator('#matrix tr[data-system="sony.ps4"]');
  await expect(rows.locator("td[data-state=primary]")).toHaveCount(2);
  const dds = page.locator('#by-handheld td[data-device="rc-anbernic-rg-dds"] li[data-system="sony.ps4"]');
  await expect(dds).toHaveAttribute("data-state", "primary");
  await dds.locator("summary").click();
  await expect(dds.locator(".game-note")).toContainText("Digital triggers");
  await page.locator("#mapping-settings summary").click();
  await page.locator("#minimum").fill("94");
  await page.locator("#minimum").blur();
  const item = page.locator('#outside li[data-system="sony.ps4"]').first();
  await expect(item.locator("..").locator("..").locator("> summary")).toContainText(
    "Different blockers by handheld",
  );
  await item.locator("summary").click();
  const hint = item.locator(".placement-hint");
  await expect(hint).toContainText("RG DS Plus");
  await expect(hint).toContainText("Missing sticks (1 of 2)");
  await expect(hint).toContainText("RG DDS");
  await expect(hint).toContainText("93.75% coverage");
  await item.locator(".system-name").click();
  const cards = page.locator(".device-checks section");
  await expect(cards.first().locator(".device-blocker")).toContainText("stick clicks (1 of 2)");
  await expect(cards.last().locator(".device-blocker")).toContainText("93.75%");
  await expect(cards.last().locator(".device-blocker")).not.toContainText("Missing");
  await expect(cards.last()).toContainText("Controls pass with on/off triggers");
  await expect(page.locator(".placement-suggestion")).toContainText("94% to 93%");
});

test("coverage counts included systems once, independently of table roles and mode visibility", async ({
  page,
  context,
}) => {
  await page.locator("#mapping-settings summary").click();
  await page.locator("#minimum").fill("56");
  await page.locator("#minimum").blur();
  const coverage = page.locator("#coverage-total, #coverage-counts strong");
  const totals = ["231", "187", "4", "40"];
  await expect(coverage).toHaveText(totals);
  await expect(page.locator(".assignment-key strong")).toHaveText(["191", "154"]);
  await page.locator("#filter-toggle").click();
  await expect(page.locator('#role-filters input[value="unplaced"]')).toHaveCount(0);
  await page.getByRole("button", { name: "Show only Also fits" }).click();
  for (const value of ["collapse", "hide", "show"]) {
    await page.locator("#mode-visibility").selectOption(value);
    await expect(coverage).toHaveText(totals);
    await expect(page.locator("#unplaced-list li[data-system]")).toHaveCount(40);
    await expect(page.locator("#partial-list li[data-system]")).toHaveCount(4);
    await expect(page.locator('#outside li[data-system="nintendo.game-and-watch"]')).toHaveCount(1);
  }
  await page.locator('[aria-controls="partial-list"]').click();
  await expect(
    page.locator('#partial-list li[data-system="nintendo.game-and-watch"] .mapped-modes'),
  ).toContainText("RG DDS");
  await page.locator('[aria-controls="unplaced-list"]').click();
  await expect(page.locator("#unplaced-list > details > summary").first()).toBeVisible();
  const systems = await context.newPage();
  await systems.goto("/systems.html");
  for (const key of ["runtime.flash", "nintendo.game-and-watch", "bally.astrocade"]) {
    await systems.locator('tr[data-system="' + key + '"] input').uncheck();
  }
  await expect(coverage).toHaveText(totals);
  await systems.locator("#apply-systems").click();
  await expect(coverage).toHaveText(["228", "186", "3", "39"]);
  await expect(page.locator(".assignment-key strong")).toHaveText(["189", "153"]);
  await page.reload();
  await expect(coverage).toHaveText(["228", "186", "3", "39"]);
});

test("mixed collections keep matching panels in overlap and rank them alongside single screens", async ({
  page,
}) => {
  await page.evaluate(() =>
    localStorage.setItem(
      "retro-system-mapper:collection:v2:/",
      JSON.stringify({ ids: ["rc-anbernic-rg-ds-plus", "rc-anbernic-rg-dds", "g350"], order: "individual" }),
    ),
  );
  await page.reload();
  await page.locator("#mapping-settings summary").click();
  await page.locator("#minimum").fill("56");
  await page.locator("#minimum").blur();
  const snes = page.locator('#matrix tr[data-system="nintendo.snes"]').first();
  await expect(snes.locator("td")).toHaveText(["Primary", "Also fits", "Also fits"]);
  await expect(page.locator('#matrix tr[data-system="sony.ps4"]').first().locator("td").nth(1)).toHaveText(
    "Primary",
  );
  await page.locator("#use-one-panel").uncheck();
  await expect(snes.locator("td").last()).toHaveText("Primary");
  await expect(snes.locator("td[data-state]")).toHaveCount(1);
});
