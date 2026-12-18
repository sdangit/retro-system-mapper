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
  await g350.locator(".game-note summary").click();
  await expect(g350.getByText(/Some games need console keypad/)).toBeVisible();
  await page.locator("#edit-primaries").check();
  await g350.locator(".edit-entry").click();
  await page.locator("#primary-target").selectOption("g350");
  await page.locator("#apply-primary").click();
  await expect(g350).toHaveAttribute("data-state", "primary");
  await page.locator("#edit-primaries").uncheck();
  await g350.locator("a").click();
  await expect(page.locator("#detail-list")).toContainText("FBNeo maps Start to 1");
  await expect(page.locator('#devices [data-device="g350"]')).toContainText("Primary · manual");
});
