const { test, expect } = require("@playwright/test");
const fs = require("node:fs/promises");

async function nameSet(page, action, name) {
  await page.locator("#" + action + "-set").click();
  await page.locator("#set-name").fill(name);
  await page.locator("#confirm-set").click();
}

test("editing a built-in creates a copy, additive selection and management respect Apply", async ({
  page,
  context,
}) => {
  await page.goto("/systems.html");
  const active = page.locator("#active-set");
  const count = page.locator("#library-count");
  const apply = page.locator("#apply-systems");
  const other = await context.newPage();
  await other.goto("/index.html");
  await active.selectOption("Popular classics");
  await expect(count).toContainText("58 included");
  await page.locator('tr[data-system="atari.lynx"] input').uncheck();
  await expect(active).toHaveValue("Custom set 1");
  await nameSet(page, "rename", "Travel");
  await expect(other.locator("#coverage-total")).toHaveText("58");
  await apply.click();
  await expect(other.locator("#coverage-total")).toHaveText("57");
  await nameSet(page, "new", "Arcade");
  await expect(count).toContainText("0 included");
  await page.locator('tr[data-system="atari.st"] input').check();
  await page.locator("#source-set").selectOption("Travel");
  await page.locator("#add-set").click();
  await expect(count).toContainText("58 included");
  await page.locator("#source-set").selectOption("Popular classics");
  await expect(page.locator("#add-set")).toHaveText("Add 1");
  await page.locator("#add-set").click();
  await expect(count).toContainText("59 included");
  await nameSet(page, "copy", "Extra");
  await apply.click();
  await page.reload();
  await expect(active).toHaveValue("Extra");
  await page.locator("#delete-set").click();
  await page.locator("#confirm-set").click();
  await expect(active).toHaveValue("All systems");
  await page.locator("#discard-systems").click();
  await expect(active).toHaveValue("Extra");
  await active.selectOption("Travel");
  await expect(count).toContainText("57 included");
  await active.selectOption("Popular classics");
  await expect(count).toContainText("58 included");
  await expect(page.locator("#rename-set")).toBeHidden();
});

test("settings backup restores named sets, pending edits and legacy exclusions", async ({ page }) => {
  await page.goto("/systems.html");
  await page.locator("#active-set").selectOption("Popular classics");
  await nameSet(page, "copy", "Pocket");
  await page.locator("#apply-systems").click();
  await page.locator('tr[data-system="atari.lynx"] input').uncheck();
  await page.locator("#library-group").selectOption("popularity");
  await page.locator("#library-popularity").selectOption("3");
  await page.locator("#library-sort").selectOption("popularity");
  await page.locator("#collapse-groups").click();
  await page.goto("/index.html");
  await page.locator("#mapping-settings summary").click();
  await page.locator("#placement").selectOption("all");
  await page.locator("#backup-settings summary").click();
  await page.locator("#appearance-button").click();
  await page.getByRole("menuitemradio", { name: "Plum" }).click();
  const download = page.waitForEvent("download");
  await page.locator("#export-settings").click();
  const data = JSON.parse(await fs.readFile(await (await download).path(), "utf8"));
  expect(data.palette).toBe("plum");
  expect(data.systems.sets.active).toBe("Pocket");
  async function restore() {
    await page.locator("#settings-file").setInputFiles({
      name: "settings.json",
      mimeType: "application/json",
      buffer: Buffer.from(JSON.stringify(data)),
    });
    await page.locator("#confirm-restore").click();
    await expect(page.locator("#backup-status")).toHaveText("Settings restored.");
  }
  await page.evaluate(() => {
    localStorage.clear();
    sessionStorage.clear();
  });
  await restore();
  await expect(page.locator("html")).toHaveAttribute("data-palette", "plum");
  await expect(page.locator("#placement")).toHaveValue("all");
  await expect(page.locator("#coverage-total")).toHaveText("58");
  await page.goto("/systems.html");
  await expect(page.locator("#active-set")).toHaveValue("Pocket");
  await expect(page.locator("#library-popularity")).toHaveValue("3");
  await expect(page.locator("#library-group")).toHaveValue("popularity");
  await expect(page.locator("#library-sort")).toHaveValue("popularity");
  await expect(page.locator("#library-table tr[data-system]")).toHaveCount(0);
  await expect(page.locator("#library-count")).toContainText("57 included");
  await page.goto("/index.html");
  delete data.views.library.popularity;
  data.views.library.group = "category";
  data.views.library.sort = "name";
  delete data.palette;
  data.format = "retro-system-mapper/settings-v1";
  data.mapping.placement = "overlap";
  data.systems = { excluded: ["atari.lynx"], draft: [{ system: "sega.saturn", include: false }] };
  await restore();
  await expect(page.locator("html")).toHaveAttribute("data-palette", "forest");
  await expect(page.locator("#coverage-total")).toHaveText("230");
  await page.goto("/systems.html");
  await expect(page.locator("#active-set")).toHaveValue("Custom set 1");
  await expect(page.locator("#library-count")).toContainText("229 included");
});

test("another tab cannot silently replace local set edits", async ({ page, context }) => {
  await page.goto("/systems.html");
  const second = await context.newPage();
  await second.goto("/systems.html");
  await page.locator('tr[data-system="atari.lynx"] input').uncheck();
  await second.locator("#active-set").selectOption("Essentials");
  await second.locator("#apply-systems").click();
  await expect(page.locator("#apply-systems")).toBeDisabled();
  await expect(page.locator("#set-help")).toContainText("another tab");
  await nameSet(page, "copy", "Recovered");
  await page.locator("#apply-systems").click();
  await expect(second.locator("#active-set")).toHaveValue("Recovered");
  await expect(second.locator("#library-count")).toContainText("57 included");
  await page.locator("#delete-set").click();
  await page.locator("#confirm-set").click();
  await page.locator("#apply-systems").click();
  await page.reload();
  await expect(page.locator("#active-set")).toHaveValue("All systems");
  await expect(page.locator("#active-set option")).toHaveCount(8);
});

test("preservation sets load separately and add only missing systems", async ({ page }) => {
  await page.goto("/systems.html");
  const active = page.locator("#active-set");
  const count = page.locator("#library-count");
  const source = page.locator("#source-set");
  const add = page.locator("#add-set");
  for (const [name, size] of [
    ["TOSEC-ISO", 34],
    ["TOSEC", 118],
    ["Redump", 42],
    ["No-Intro", 94],
  ]) {
    await active.selectOption(name);
    await expect(count).toHaveText(size + " included · " + (231 - size) + " excluded");
    await expect(page.locator("#delete-set")).toBeHidden();
  }
  await source.selectOption("Redump");
  await expect(add).toHaveText("Add 23");
  await add.click();
  await expect(active).toHaveValue("Custom set 1");
  await expect(count).toContainText("117 included");
  await source.selectOption("TOSEC");
  await expect(add).toHaveText("Add 34");
  await add.click();
  await source.selectOption("TOSEC-ISO");
  await expect(add).toBeDisabled();
  await expect(count).toContainText("151 included");
  await page.locator("#apply-systems").click();
  await page.goto("/index.html");
  await expect(page.locator("#coverage-total")).toHaveText("151");
  await page.goto("/systems.html");
  await active.selectOption("TOSEC-ISO");
  await page.locator("#apply-systems").click();
  await page.goto("/index.html");
  await expect(page.locator("#coverage-total")).toHaveText("34");
});

test("a custom set predating a preset keeps its members and active status", async ({ page }) => {
  await page.addInitScript(() =>
    localStorage.setItem(
      "retro-system-mapper:system-sets:v1:/",
      JSON.stringify({
        active: "Redump",
        custom: [
          { name: "Redump", ids: ["atari.lynx"] },
          { name: "Redump (custom)", ids: [] },
        ],
      }),
    ),
  );
  await page.goto("/systems.html");
  await expect(page.locator("#active-set")).toHaveValue("Redump (custom 2)");
  await expect(page.locator("#library-count")).toHaveText("1 included · 230 excluded");
  await expect(page.locator('tr[data-system="atari.lynx"] input')).toBeChecked();
  await page.locator("#active-set").selectOption("Redump");
  await expect(page.locator("#library-count")).toContainText("42 included");
});

test("Add marks exact additions including collapsed groups and filtered systems", async ({ page }) => {
  await page.goto("/systems.html");
  await page.locator("#active-set").selectOption("No-Intro");
  const source = page.locator("#source-set");
  await source.selectOption("Redump");
  const markers = page.locator("tr[data-system] .set-addition:visible");
  await expect(markers).toHaveCount(23);
  await expect(page.locator('tr[data-system="sony.ps2"] .set-addition')).toBeVisible();
  await expect(page.locator('tr[data-system="sony.psp"] .set-addition')).toBeHidden();
  await page.locator("#collapse-groups").click();
  const grouped = await page.locator(".group-row:not(.subgroup) .set-addition").allTextContents();
  expect(grouped.reduce((n, s) => n + Number(s.match(/\d+/)[0]), 0)).toEqual(23);
  await page.locator("#expand-groups").click();
  await page.locator("#library-search").fill("sony.ps2");
  await expect(page.locator("#add-hint")).toContainText("22 hidden by filters");
  await page.locator('tr[data-system="sony.ps2"] input').check();
  await expect(markers).toHaveCount(0);
  await expect(page.locator("#add-set")).toHaveText("Add 22");
  await page.locator("#library-search").clear();
  await expect(markers).toHaveCount(22);
  await page.locator("#add-set").click();
  await expect(markers).toHaveCount(0);
  await expect(page.locator("#add-hint")).toBeEmpty();
  await expect(page.locator("#library-count")).toContainText("117 included");
});

test("popularity presets are cumulative and filtering leaves the active selection alone", async ({
  page,
}) => {
  await page.goto("/index.html");
  await expect(page.locator("#system-set-name")).toHaveText("Popular classics");
  await expect(page.locator("#coverage-total")).toHaveText("58");
  await page.goto("/systems.html");
  const active = page.locator("#active-set");
  const rating = page.locator("#library-popularity");
  const rows = page.locator("tr[data-system]");
  await expect(active).toHaveValue("Popular classics");
  await expect(page.locator(".set-addition:visible")).toHaveCount(0);
  for (const [name, level, count] of [
    ["Essentials", "4", 30],
    ["Popular classics", "3", 58],
    ["Extended classics", "2", 90],
    ["All systems", "", 231],
  ]) {
    await active.selectOption(name);
    await rating.selectOption(level);
    await expect(rows).toHaveCount(count);
    await expect(rows.locator("input:checked")).toHaveCount(count);
  }
  await active.selectOption("Essentials");
  await page.locator("#source-set").selectOption("Popular classics");
  await expect(page.locator("#add-set")).toHaveText("Add 28");
  await page.locator("#library-group").selectOption("popularity");
  await expect(page.locator(".group-row")).toHaveCount(5);
  await expect(page.locator(".group-row").first()).toContainText("5/5");
  await rating.selectOption("3");
  await expect(page.locator(".group-row")).toHaveCount(3);
  await page.locator("#library-group").selectOption("none");
  await page.locator("#library-sort").selectOption("popularity");
  await expect(rows.first()).toHaveAttribute("data-popularity", "5");
  await expect(rows.last()).toHaveAttribute("data-popularity", "3");
  await expect(active).toHaveValue("Essentials");
  await page.reload();
  await expect(rating).toHaveValue("3");
  await expect(rows).toHaveCount(58);
  await expect(rows.locator("input:checked")).toHaveCount(30);
  await page.locator("#discard-systems").click();
  await expect(active).toHaveValue("Popular classics");
});
