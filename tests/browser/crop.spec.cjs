const { test, expect } = require("@playwright/test");

test("crop and scaling identify different Game Boy primaries", async ({ page }) => {
  const params = new URLSearchParams({
    system: "nintendo.game-boy",
    scaling: "integer",
    collection: JSON.stringify([
      "rc-r36s",
      "rc-rg-35xx-pro",
      "rc-konkr-pocket-block",
      "rc-trimui-brick-pro",
      "rc-mangmi-air-y-pro",
    ]),
  });
  await page.addInitScript(() => {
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
  await page.goto("/display.html?" + params);
  const compare = page.locator("#crop-enabled");
  const limit = page.locator("#crop-limit");
  const preview = page.locator("#devices .preview-role");
  const status = page.locator("#comparison-status");
  const integer = page.locator("#views").getByText("Integer scale");
  async function expectUncropped() {
    await expect(preview).toHaveText("☆ Integer primary");
    await expect(status).toContainText("Integer primary · KONKR Pocket Block");
    await expect(page.locator("#devices")).not.toContainText("· applied");
  }

  await expect(page.locator('#devices [data-device="rc-mangmi-air-y-pro"]')).toContainText("★ Primary");
  await expectUncropped();
  await compare.check();
  await limit.fill("6");
  await expect(preview).toHaveText("☆ Primary with crop");
  await expect(status).toContainText("Primary with crop · TRIMUI Brick Pro");
  await limit.fill("0");
  await expectUncropped();
  await limit.fill("6");
  await expect(preview).toHaveText("☆ Primary with crop");
  await compare.uncheck();
  await expectUncropped();
  await page.reload();
  await expect(compare).not.toBeChecked();
  await expectUncropped();
  await page.locator("#views").getByText("Aspect fit").click();
  await expect(preview).toHaveCount(0);
  await expect(status).toBeEmpty();
  await integer.click();
  await expectUncropped();
});
