const { test, expect } = require("@playwright/test");

test("open a table placement at the top and cycle handhelds without losing its mode", async ({ page }) => {
  await page.goto("/index.html");
  // A non-bundled handheld makes the explorer load a model before replacing its static report.
  await page.getByText("Edit my handhelds", { exact: true }).click();
  const addPicker = page.locator("#collection-picker");
  if (!(await addPicker.evaluate((el) => el.open))) await addPicker.locator("summary").click();
  await page.getByLabel("Find a handheld").fill("Predator Atlas 8");
  await page.getByRole("button", { name: "Add handheld", exact: true }).click();
  await expect(page.locator("#owned-models")).toContainText("Predator Atlas 8");
  const entry = page.locator(
    '#by-handheld td[data-device="rc-anbernic-rg-rotate"] [data-system="atari.lynx"] a[href*="collection="]',
  );
  await expect(entry).toContainText(/portrait/i);
  await entry.evaluate((link) => link.scrollIntoView({ block: "center" }));
  const startY = await page.evaluate(() => scrollY);
  expect(startY).toBeGreaterThan(0);
  await entry.click();
  const picker = page.getByRole("combobox", { name: "Choose handheld" });
  const mode = page.getByLabel("Source video mode");
  await expect(picker).toHaveValue("rc-anbernic-rg-rotate");
  await expect(picker.getByRole("option", { name: /Predator Atlas 8/i })).toHaveCount(1);
  await expect(page.getByRole("combobox", { name: "System", exact: true })).toHaveValue("Atari Lynx");
  await expect(mode).toHaveValue("1");
  expect(new URL(page.url()).hash).toBe("");
  expect(await page.evaluate(() => scrollY)).toBe(0);

  const selected = page.locator('#devices button[aria-pressed="true"]');
  const next = page.getByRole("button", { name: "Next handheld" });
  await next.scrollIntoViewIfNeeded();
  await next.focus();
  const previewY = await page.evaluate(() => scrollY);
  const nextDevice = await picker.evaluate(
    (select) => select.options[(select.selectedIndex + 1) % select.length].value,
  );
  await next.press("Enter");
  await expect(picker).toHaveValue(nextDevice);
  await expect(selected).toHaveAttribute("data-device", await picker.inputValue());
  await expect(page.locator("#device-name")).toHaveText(await picker.locator("option:checked").innerText());
  await expect(mode).toHaveValue("1");
  await expect(next).toBeFocused();
  expect(Math.abs((await page.evaluate(() => scrollY)) - previewY)).toBeLessThanOrEqual(1);
  await page.getByRole("button", { name: "Previous handheld" }).click();
  await expect(picker).toHaveValue("rc-anbernic-rg-rotate");
  await expect(selected).toHaveAttribute("data-device", "rc-anbernic-rg-rotate");
});

test("changing systems keeps the handheld and recalls each playback layout", async ({ page }) => {
  const params = new URLSearchParams({
    system: "nintendo.game-boy-advance",
    collection: JSON.stringify(["rg-ds", "odin-3"]),
  });
  await page.goto("/display.html?" + params);
  const handheld = page.getByRole("combobox", { name: "Choose handheld" });
  await handheld.selectOption("odin-3");
  const original = page.getByRole("combobox", { name: "System", exact: true });
  const layout = page.locator("#playback-layout");
  async function choose(name) {
    await original.fill(name);
    await original.press("Enter");
    await expect(original).toHaveValue(name);
    await expect(handheld).toHaveValue("odin-3");
  }

  await original.fill("Nintendo DS");
  await page.getByRole("option", { name: "Nintendo DS", exact: true }).click();
  await expect(handheld).toHaveValue("odin-3");
  await layout.selectOption("stacked");
  await choose("Nintendo 3DS");
  await expect(layout).toHaveValue("stacked");
  await layout.selectOption("side_by_side");
  await choose("Nintendo DS");
  await expect(layout).toHaveValue("stacked");

  params.delete("system");
  await page.goto("/display.html?" + params);
  await choose("Nintendo 3DS");
  await expect(layout).toHaveValue("side_by_side");
  await layout.selectOption("");
  await choose("Nintendo Game Boy Advance");
  await expect(layout).toBeHidden();
  await choose("Nintendo DS");
  await expect(layout).toHaveValue("stacked");
  await choose("Nintendo 3DS");
  await expect(layout).toHaveValue("");
});

test("system exclusions survive navigation as a draft and affect placements only after Apply", async ({
  page,
}) => {
  await page.goto("/systems.html");
  await page.getByLabel("Search systems").fill("Atari Lynx");
  const include = page.getByRole("checkbox", { name: "Include Atari Lynx", exact: true });
  const apply = page.getByRole("button", { name: "Apply changes" });
  // Tapping the edge of the inclusion cell toggles the checkbox without opening the system link.
  await page.locator('tr[data-system="atari.lynx"] .include-cell').click({ position: { x: 2, y: 2 } });
  await expect(include).not.toBeChecked();
  await expect(apply).toBeEnabled();
  const nav = page.getByRole("navigation", { name: "Site navigation" });
  const placements = page.locator('#by-handheld td [data-system="atari.lynx"] a[href*="collection="]');
  await nav.getByRole("link", { name: "My handhelds" }).click();
  await expect(placements.first()).toBeVisible();
  await nav.getByRole("link", { name: "System explorer" }).click();
  await expect(include).not.toBeChecked();
  await expect(apply).toBeEnabled();
  await apply.click();
  await expect(page.getByRole("status")).toHaveText("Selection saved.");
  await page.reload();
  await expect(include).not.toBeChecked();
  await expect(apply).toBeDisabled();
  await nav.getByRole("link", { name: "My handhelds" }).click();
  await expect(page.getByRole("button", { name: "Edit primaries" })).toBeVisible();
  await expect(placements).toHaveCount(0);
  await expect(page.locator('#matrix tr[data-system="atari.lynx"]')).toHaveCount(0);
});

test("DS screen emphasis follows the original screen across wide and vertical handhelds", async ({
  page,
}) => {
  await page.goto("/index.html");
  await page.locator("#mapping-settings summary").click();
  const sizes = page.getByRole("combobox", { name: "Screen sizes" });
  await expect(sizes).toBeVisible();
  await expect(sizes).toBeDisabled();
  await page.getByLabel("Allow dual-screen games on single-screen handhelds").check();
  await expect(sizes).toBeEnabled();
  await sizes.selectOption("upper");
  const params = new URLSearchParams({
    system: "nintendo.ds",
    device: "odin-3",
    layout: "side_by_side",
    collection: JSON.stringify(["odin-3", "rc-retroid-pocket-6", "rc-zero-40", "cube-xx", "rg477v"]),
  });
  await page.goto("/display.html?" + params);
  const details = page.locator("#detail-list");
  await expect(page.locator("#metric-a")).toHaveText("83.3%");
  await expect(details).toContainText("1440 × 1080 px");
  await expect(details).toContainText("Direct touch");
  const slider = page.getByRole("slider", { name: "Screen balance" });
  await expect(slider).toHaveValue("0");
  await expect(page.locator("#balance-marks i")).toHaveCount(0);
  await slider.click({ position: { x: (await slider.boundingBox()).width / 2, y: 10 } });
  await expect(slider).toHaveValue("50");
  await expect(page.locator("#metric-a")).toHaveText("66.7%");
  await slider.press("Home");
  await slider.press("ArrowRight");
  await expect(slider).toHaveValue("1");
  await expect(page.locator("#metric-a")).not.toHaveText("83.3%");
  await slider.press("End");
  await page.locator("#preview-handheld").selectOption("rc-retroid-pocket-6");
  await page.locator("#views").getByRole("button", { name: "Integer scale" }).click();
  await expect(page.locator("#metric-b")).toHaveText("2× / 5×");
  await expect(page.locator("#metric-a")).toHaveText("68.7%");
  await expect(page.locator(".composed-pictures span").first()).toContainText("Upper");
  await page.locator("#preview-handheld").selectOption("rc-zero-40");
  await page.locator("#playback-layout").selectOption("stacked");
  await expect(slider).toBeDisabled();
  await expect(slider).toHaveAttribute("aria-valuetext", "Upper 1× · Lower 1×");
  await expect(page.locator("#metric-b")).toHaveText("1×");
  await page.locator("#preview-handheld").selectOption("cube-xx");
  await expect(details).toContainText("Virtual stylus");
  await expect(slider).toHaveValue("100");
  await page.locator("#preview-handheld").selectOption("odin-3");
  await page.locator("#playback-layout").selectOption("side_by_side");
  for (const expected of ["3× / 4×", "3×", "4× / 3×", "5× / 2×"]) {
    await slider.press("ArrowLeft");
    await expect(page.locator("#metric-b")).toHaveText(expected);
  }
  await slider.press("End");
  await page.getByRole("button", { name: "Use mapping setting" }).click();
  await expect(slider).toHaveValue("0");
  await page.locator("#preview-handheld").selectOption("rg477v");
  await page.locator("#views").getByRole("button", { name: "Aspect fit" }).click();
  await expect(page.locator("#balance-marks i")).toHaveCount(4);
  for (let i = 0; i < 4; i++) await slider.press("Shift+ArrowRight");
  await expect(slider).toHaveAttribute("aria-valuetext", "Upper 3× · Lower 2×");
  await page.goto("/index.html");
  await page.locator("#mapping-settings summary").click();
  await expect(page.locator("#screen-emphasis")).toHaveValue("upper");
});

test("test grid follows both screens, layout changes and system changes", async ({ page }) => {
  const params = new URLSearchParams({
    system: "nintendo.ds",
    device: "rg-ds",
    collection: JSON.stringify(["rg-ds", "odin-3"]),
  });
  await page.goto("/display.html?" + params);
  const toggle = page.getByRole("button", { name: "Test grid" });
  const grids = page.locator("#stage .grid-art:visible");
  const layout = page.locator("#playback-layout");
  const original = page.getByRole("combobox", { name: "System", exact: true });
  async function checkPair() {
    await expect(toggle).toHaveAttribute("aria-pressed", "true");
    await expect(grids).toHaveCount(2);
    await expect(page.locator("#stage b:visible")).toHaveText(["Upper", "Lower"]);
    await expect(page.locator("#stage canvas:visible")).toHaveCount(0);
    await expect(page.locator("#stage")).toHaveAccessibleName(/Calibration grid/);
  }
  await toggle.click();
  await checkPair();
  await page.locator("#views").getByText("Integer scale").click();
  await checkPair();
  await page.locator("#preview-handheld").selectOption("odin-3");
  await layout.selectOption("stacked");
  await checkPair();
  await layout.selectOption("side_by_side");
  await page.locator("#preview-emphasis").press("Home");
  await checkPair();
  expect((await grids.first().boundingBox()).width).toBeGreaterThan((await grids.last().boundingBox()).width);
  await original.fill("Nintendo Game Boy Advance");
  await original.press("Enter");
  await expect(grids).toHaveCount(1);
  await original.fill("Nintendo DS");
  await original.press("Enter");
  await checkPair();
  const pictureSizes = (locator) =>
    locator.evaluateAll((nodes) => nodes.map((node) => [node.clientWidth, node.clientHeight]));
  const gridSizes = await pictureSizes(grids);
  await toggle.click();
  await expect(grids).toHaveCount(0);
  await expect(page.locator("#stage canvas:visible")).toHaveCount(2);
  expect(await pictureSizes(page.locator("#stage canvas:visible"))).toEqual(gridSizes);
  await layout.selectOption("");
  await expect(toggle).toBeHidden();
  await page.locator("#preview-handheld").selectOption("rg-ds");
  await expect(toggle).toHaveAttribute("aria-pressed", "false");
  await expect(page.locator("#stage canvas:visible")).toHaveCount(2);
});

test("Display Explorer opens on the mode primary and respects a chosen handheld", async ({ page }) => {
  await page.goto("/display.html");
  const picker = page.locator("#preview-handheld");
  await expect(picker).toHaveValue("rc-anbernic-rg-476h");
  await picker.selectOption("pocket-nova");
  await page.reload();
  await expect(picker).toHaveValue("pocket-nova");
  await page.goto("/display.html?system=atari.lynx&mode=1");
  await expect(picker).toHaveValue("rc-anbernic-rg-rotate");
  await page.goto("/display.html?system=atari.lynx&mode=1&device=pocket-nova");
  await expect(picker).toHaveValue("pocket-nova");
});

test("potential placements follow saved rules without adding excluded systems", async ({ page, context }) => {
  const mapper = await context.newPage();
  await mapper.goto("/index.html");
  await page.goto("/display.html?system=bally.astrocade");
  const selected = page.locator('#devices [aria-pressed="true"]');
  const status = page.locator("#comparison-status");
  await expect(status).toContainText("Excluded from the current system set");
  await expect(selected).toContainText("★ Potential primary");
  const alternate = page.locator('#devices [data-device="pocket-nova"]');
  await expect(alternate).toContainText("◎ Potential also fits");
  await expect(mapper.locator("#coverage-total")).toHaveText("58");
  await expect(mapper.locator('#matrix tr[data-system="bally.astrocade"]')).toHaveCount(0);
  await mapper.locator("#mapping-settings summary").click();
  await mapper.locator("#placement").selectOption("single");
  await expect(alternate).not.toContainText("Potential also fits");
  await expect(selected).toContainText("★ Potential primary");
  await mapper.goto("/systems.html");
  await mapper.locator("#active-set").selectOption("All systems");
  await expect(selected).toContainText("★ Potential primary");
  await mapper.locator("#apply-systems").click();
  await expect(selected).toContainText("★ Primary");
  await expect(status).toBeEmpty();
});

test("excluded modes with no qualifying handheld explain the outcome", async ({ page }) => {
  await page.goto("/display.html?system=runtime.flash");
  await expect(page.locator("#comparison-status")).toContainText("would be unplaced if included");
  await expect(page.locator("#devices")).not.toContainText("Potential primary");
});

test("a saved primary still guides the preview of an excluded system", async ({ page }) => {
  await page.goto("/index.html");
  await expect(page.locator("#coverage-total")).toHaveText("58");
  await page.evaluate(() => {
    localStorage.setItem(
      "retro-system-mapper:criteria:v2:/index.html",
      JSON.stringify({ priority: "display", picks: { '["bally.astrocade",""]': "pocket-nova" } }),
    );
  });
  await page.reload();
  await expect(page.locator("#priority")).toHaveValue("display");
  await page.goto("/display.html?system=bally.astrocade");
  await expect(page.locator("#preview-handheld")).toHaveValue("pocket-nova");
  const card = page.locator('#devices [data-device="pocket-nova"]');
  await expect(card).toContainText("★ Potential primary · manual");
  await expect(card.locator(".manual-pin")).toBeVisible();
});
