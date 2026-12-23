const { test, expect } = require("@playwright/test");

test("Astrocade game notes leave G350 eligible for overlap and manual primary", async ({ page }) => {
  await page.addInitScript(() => {
    if (location.pathname !== "/index.html") return;
    localStorage.setItem(
      "retro-system-mapper:collection:v2:/",
      JSON.stringify({ ids: ["g350", "rg477v", "pocket-nova"], order: "individual" }),
    );
    localStorage.setItem(
      "retro-system-mapper:criteria:v2:/index.html",
      JSON.stringify({
        picks: {},
        priority: "controls",
        scaling: "aspect",
        minimum: 60,
        placement: "overlap",
      }),
    );
  });
  await page.goto("/index.html");
  const item = (id) => page.locator(`#by-handheld td[data-device="${id}"] li[data-system="bally.astrocade"]`);
  await expect(item("rg477v")).toHaveAttribute("data-state", "primary");
  await expect(item("pocket-nova")).toHaveAttribute("data-state", "secondary");
  const g350 = item("g350");
  await expect(g350).toHaveAttribute("data-state", "secondary");
  await g350.locator(".system-disclosure summary").click();
  await expect(g350.getByText(/Some games need console keypad/)).toBeVisible();
  await page.locator("#edit-primaries").click();
  await g350.locator(".edit-entry").click();
  await page.locator("#primary-target").selectOption("g350");
  await page.locator("#apply-primary").click();
  await expect(g350).toHaveAttribute("data-state", "primary");
  await page.locator("#edit-primaries").click();
  await g350.locator("a").click();
  await expect(page.locator("#detail-list")).not.toContainText("FBNeo maps Start to 1");
  await expect(page.locator("#evidence #control-notes")).toContainText("FBNeo maps Start to 1");
  await expect(page.locator('#devices [data-device="g350"]')).toContainText("Primary · manual");
  await expect(page.locator('#devices [data-device="g350"] .manual-pin')).toBeVisible();
});

test("one disclosure combines collapsed details and skips hidden sections", async ({ page }) => {
  await page.goto("/systems.html");
  await page.locator("#active-set").selectOption("All systems");
  await page.locator("#apply-systems").click();
  await page.goto("/index.html");
  const filters = page.locator("#filter-toggle");
  const modes = page.locator("#mode-visibility");
  const notes = page.locator("#note-visibility");
  const item = page.locator('#by-handheld li[data-system="runtime.coolbar"]').first();
  const row = page.locator('#matrix tbody tr[data-system="runtime.coolbar"]').first();
  await filters.click();
  await modes.selectOption("collapse");
  await filters.click();
  await item.locator("summary").click();
  await expect(item.locator(".system-disclosure .mode-suffix")).toBeVisible();
  await expect(item.locator(".system-disclosure .game-note")).toBeVisible();
  await filters.click();
  await notes.selectOption("hide");
  for (const target of [item, row]) {
    await expect(target.locator(".game-note")).toHaveCount(0);
    await expect(target.locator("summary")).toHaveAttribute("aria-label", /^Display modes for /);
  }
  await modes.selectOption("hide");
  await page.reload();
  await expect(modes).toHaveValue("hide");
  await expect(notes).toHaveValue("hide");
  await expect(item.locator("summary, .game-note, .mode-suffix")).toHaveCount(0);
  await expect(item.locator("a.system-name")).toBeVisible();
  await filters.click();
  await notes.selectOption("show");
  await expect(item.locator(".game-note")).toBeVisible();
  await expect(item.locator("summary")).toHaveCount(0);
  await page.locator("#placement-filter-all").click();
  await expect(modes).toHaveValue("auto");
  await expect(page.locator("#reason-visibility")).toHaveValue("show");
  await expect(page.locator("#placement-filter-all")).toBeDisabled();
  await expect(notes).toHaveValue("collapse");
  await expect(item.locator("summary")).toHaveAttribute("aria-label", /^Game notes for /);
});

test("control notes follow the handheld without moving or resizing the preview", async ({ page }) => {
  const params = new URLSearchParams({
    system: "sony.ps4",
    collection: JSON.stringify(["rg477v", "pocket-nova", "g350"]),
  });
  await page.goto("/display.html?" + params);
  const picker = page.locator("#preview-handheld");
  const notes = page.locator("#evidence #control-notes");
  const dimensions = () =>
    page
      .locator(".preview, #stage, #panel")
      .evaluateAll((nodes) => nodes.map((node) => [node.offsetWidth, node.offsetHeight, node.offsetTop]));
  await picker.selectOption("rg477v");
  await expect(notes).toContainText("Digital triggers");
  await expect(page.locator("#detail-list")).not.toContainText("Digital triggers");
  const original = await dimensions();
  expect(original).toHaveLength(3);
  for (const [width, height] of original) {
    expect(width).toBeGreaterThan(0);
    expect(height).toBeGreaterThan(0);
  }
  await picker.selectOption("pocket-nova");
  await expect(notes).toBeHidden();
  await expect(notes.locator("p")).toBeEmpty();
  expect(await dimensions()).toEqual(original);
  await picker.selectOption("g350");
  await expect(notes).toBeVisible();
  expect(await dimensions()).toEqual(original);
});
