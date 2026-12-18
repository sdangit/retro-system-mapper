const { test, expect } = require("@playwright/test");

function display(page, system, devices, options = {}) {
  const params = new URLSearchParams({
    system,
    collection: JSON.stringify(devices),
    ...options,
  });
  return page.goto("/display.html?" + params);
}

test("visible area follows scaling and crop independently of mapping", async ({ page }) => {
  await display(
    page,
    "nintendo.game-boy-advance",
    ["rc-r36s", "rc-rg-35xx-pro", "rc-konkr-pocket-block", "rc-trimui-brick-pro", "rc-mangmi-air-y-pro"],
    { device: "rc-mangmi-air-y-pro", scaling: "integer" },
  );
  const card = page.locator('#devices [data-device="rc-mangmi-air-y-pro"]');
  const details = page.locator("#detail-list");
  await expect(card).toContainText("Aspect · 88.9% · 4.04″");
  await expect(card.locator(".current-size")).toHaveText("Integer 5× · 78.1% · 3.79″");
  await expect(card).toContainText("Largest image · 6.62 in²");
  await expect(details).toContainText("4.20″ · 381 PPI");
  await expect(details).toContainText("3.15″ × 2.10″ · 80.0 × 53.3 mm");
  const primary = page.locator("#devices .placement-role").filter({ hasText: "★ Primary" });
  const saved = await primary.locator("..").getAttribute("data-device");
  await page.locator("#crop-enabled").check();
  await page.locator("#crop-limit").fill("6");
  await expect(card.locator(".current-size")).toHaveText("Integer 6× · 100% · 4.20″");
  await expect(details).toContainText("4.20″ diagonal · 8.47 in²");
  await page.locator("#views").getByText("Aspect fit").click();
  await expect(card.locator(".current-size")).toHaveText("Aspect · 88.9% · 4.04″");
  await expect(primary.locator("..")).toHaveAttribute("data-device", saved);
});

test("dual panels and composed layouts measure only their pictures", async ({ page }) => {
  await display(page, "nintendo.ds", ["rg-ds", "cube-xx"], { layout: "stacked" });
  const details = page.locator("#detail-list");
  await expect(details).toContainText("15.36 in²");
  await expect(page.locator(".largest-image")).toContainText("15.36 in²");
  await page.locator("#views").getByText("Integer scale").click();
  await expect(details).toContainText("9.83 in²");
  await page.locator('#devices [data-device="cube-xx"]').click();
  await expect(details).toContainText("Combined visible area");
  await expect(details).toContainText("Upper estimate");
  await expect(details).toContainText("Lower estimate");
});

test("a lower-panel preview uses its own diagonal and unknown sizes cannot win", async ({ page }) => {
  await display(page, "nintendo.game-boy-advance", ["rc-3ds", "rc-k56"], { layout: "lower" });
  await expect(page.locator("#detail-list")).toContainText("3.02″ · 132 PPI");
  await expect(page.locator('#devices [data-device="rc-k56"]')).toContainText("Size unavailable");
  await expect(page.locator(".largest-image")).toHaveCount(0);
});

test("largest image moves with scaling and recognizes equal panels", async ({ page }) => {
  await display(page, "nintendo.game-boy-advance", ["rc-r36s", "rc-rg-35xx-pro", "rc-konkr-pocket-block"]);
  const winners = page.locator("#devices .largest-image");
  await expect(winners).toHaveCount(2);
  await page.locator("#views").getByText("Integer scale").click();
  await expect(winners).toHaveCount(1);
  await expect(winners.locator("..")).toHaveAttribute("data-device", "rc-konkr-pocket-block");
  await page.locator("#crop-enabled").check();
  await page.locator("#crop-limit").fill("6");
  await expect(winners).toHaveCount(2);
  await page.locator("#crop-enabled").uncheck();
  await expect(winners).toHaveCount(1);
});
