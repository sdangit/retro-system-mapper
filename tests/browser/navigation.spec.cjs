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
    '#by-handheld td[data-device="cube-xx"] [data-system="atari.lynx"] a[href*="collection="]',
  );
  await expect(entry).toContainText(/portrait/i);
  await entry.evaluate((link) => link.scrollIntoView({ block: "center" }));
  const startY = await page.evaluate(() => scrollY);
  expect(startY).toBeGreaterThan(0);
  await entry.click();
  const picker = page.getByRole("combobox", { name: "Choose handheld" });
  const mode = page.getByLabel("Source video mode");
  await expect(picker).toHaveValue("cube-xx");
  await expect(picker.getByRole("option", { name: /Predator Atlas 8/i })).toHaveCount(1);
  await expect(page.getByRole("combobox", { name: "Original system" })).toHaveValue("Atari Lynx");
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
  await expect(picker).toHaveValue("cube-xx");
  await expect(selected).toHaveAttribute("data-device", "cube-xx");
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
  await expect(page.getByLabel("Edit primaries")).toBeVisible();
  await expect(placements).toHaveCount(0);
  await expect(page.locator('#matrix tr[data-system="atari.lynx"]')).toHaveCount(0);
});
