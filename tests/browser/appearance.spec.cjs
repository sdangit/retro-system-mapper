const { test, expect } = require("@playwright/test");
const { AxeBuilder } = require("@axe-core/playwright");

test("appearance follows the system or saves an explicit choice across views", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/index.html");
  const trigger = page.getByRole("button", { name: /^Appearance,/ });
  const menu = page.getByRole("menu", { name: "Appearance" });
  const option = (name) => menu.getByRole("menuitemradio", { name, exact: true });
  await expect(trigger).toHaveAccessibleName("Appearance, currently System, Forest");
  await expect(page.locator("html")).toHaveCSS("color-scheme", "dark");
  await trigger.click();
  await expect(option("System")).toBeFocused();
  await expect(option("System")).toHaveAttribute("aria-checked", "true");
  expect((await new AxeBuilder({ page }).include(".theme-control").analyze()).violations).toEqual([]);
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  await expect(trigger).toBeFocused();
  await expect(menu).toBeHidden();
  await expect(page.locator("html")).toHaveCSS("color-scheme", "light");
  await page.goto("/display.html");
  await expect(trigger).toHaveAccessibleName("Appearance, currently Light, Forest");
  await trigger.click();
  await option("Dark").click();
  await trigger.click();
  await expect(option("Dark")).toHaveAttribute("aria-checked", "true");
  await page.keyboard.press("Escape");
  await expect(trigger).toBeFocused();
  await trigger.click();
  await option("System").click();
  await page.emulateMedia({ colorScheme: "light" });
  await expect(page.locator("html")).toHaveCSS("color-scheme", "light");
  await trigger.click();
  await page.locator(".brand").click();
  await expect(menu).toBeHidden();
});

test("palette and mode are independent and shared across pages and tabs", async ({ page, context }) => {
  await page.goto("/index.html");
  const second = await context.newPage();
  await second.goto("/systems.html");
  const trigger = page.locator("#appearance-button");
  const menu = page.locator("#appearance-menu");
  const choose = async (name) => {
    await trigger.click();
    await menu.getByRole("menuitemradio", { name, exact: true }).click();
  };
  await choose("Ocean");
  await expect(second.locator("html")).toHaveAttribute("data-palette", "ocean");
  await page.emulateMedia({ colorScheme: "light" });
  const paper = () => page.locator("body").evaluate((node) => getComputedStyle(node).backgroundColor);
  const light = await paper();
  await page.emulateMedia({ colorScheme: "dark" });
  await expect.poll(paper).not.toBe(light);
  await choose("Light");
  await expect.poll(paper).toBe(light);
  await page.goto("/display.html");
  await expect(trigger).toHaveAccessibleName("Appearance, currently Light, Ocean");
  await trigger.click();
  await expect(menu.getByRole("menuitemradio", { checked: true })).toHaveCount(2);
  await expect(menu.getByText("Ember")).toBeInViewport({ ratio: 0.95 });
  await page.keyboard.press("End");
  await page.keyboard.press("Enter");
  await expect(trigger).toHaveAccessibleName("Appearance, currently Light, Ember");
  await expect(second.locator("html")).toHaveAttribute("data-palette", "ember");
  await choose("Forest");
  await expect.poll(paper).not.toBe(light);
});

test("set dialog contains wheel scrolling and cancel returns focus", async ({ page }) => {
  await page.goto("/systems.html");
  const trigger = page.locator("#new-set");
  await trigger.click();
  const dialog = page.locator("#set-dialog");
  await expect(dialog).toBeVisible();
  const start = await page.evaluate(() => scrollY);
  await page.mouse.move(3, 5);
  await page.mouse.wheel(0, 420);
  await dialog.hover();
  await page.mouse.wheel(0, 420);
  await page.evaluate(
    () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
  );
  expect(await page.evaluate(() => scrollY)).toBe(start);
  await page.locator("#cancel-set").click();
  await expect(dialog).toBeHidden();
  await expect(trigger).toBeFocused();
});

test("the preview follows the palette while the bezel and test grid stay constant", async ({ page }) => {
  await page.goto("/display.html");
  await page.locator("#pattern").click();
  const preview = () =>
    page.evaluate(() => {
      const style = (selector) => getComputedStyle(document.querySelector(selector));
      return {
        backdrop: style(".preview-track").backgroundColor,
        controls: style(".preview-handhelds").backgroundColor,
        caption: style(".preview-foot").color,
        pressed: style("#pattern").backgroundColor,
        bezel: style("#panel").backgroundColor,
        grid: style(".grid-art").background,
      };
    });
  const forest = await preview();
  await page.locator("#appearance-button").click();
  await page.getByRole("menuitemradio", { name: "Plum" }).click();
  const plum = await preview();
  for (const key of ["backdrop", "controls", "caption", "pressed"]) expect(plum[key]).not.toBe(forest[key]);
  expect(plum.bezel).toBe(forest.bezel);
  expect(plum.grid).toBe(forest.grid);
  await expect(page.locator(".grid-art")).toBeVisible();
});
