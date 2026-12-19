const { test, expect } = require("@playwright/test");

test("opening display modes does not pin the hover highlight", async ({ page }) => {
  await page.goto("/index.html");
  const filters = page.locator("#filter-toggle");
  await filters.click();
  await page.locator("#mode-visibility").selectOption("collapse");
  await filters.click();

  const table = page.locator("#by-handheld .table-scroll");
  const item = table.locator("li[data-system]:has(.system-disclosure .mode-suffix)").first();
  const disclosure = item.locator(".system-disclosure > summary");
  await disclosure.click();
  await expect(item.locator(".system-disclosure")).toHaveAttribute("open", "");
  await expect(item).toHaveClass(/system-highlight/);

  const id = await item.getAttribute("data-system");
  const other = table.locator(`td li[data-system]:not([data-system="${id}"])`).first();
  await other.hover();
  await expect(other).toHaveClass(/system-highlight/);
  await expect(item).not.toHaveClass(/system-highlight/);

  // Moving into empty space must clear the highlight without a click or blur.
  await page.getByRole("heading", { name: "My handhelds" }).hover();
  await expect(disclosure).toBeFocused();
  await expect(table.locator(".system-highlight")).toHaveCount(0);
  await expect(table.locator("[data-offscreen]")).toHaveCount(0);

  await page.keyboard.press("Tab");
  await expect(item.locator(".system-disclosure a").first()).toBeFocused();
  await expect(item).toHaveClass(/system-highlight/);
  await page.keyboard.press("Shift+Tab");
  await page.keyboard.press("Enter");
  await expect(item.locator(".system-disclosure")).not.toHaveAttribute("open", "");
  await expect(disclosure).toBeFocused();
  await expect(item).toHaveClass(/system-highlight/);
});
