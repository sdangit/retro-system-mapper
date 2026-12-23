const { test, expect } = require("@playwright/test");

test("partial Plus searches match both spelled and symbolic model names", async ({ page }) => {
  await page.goto("/index.html");
  await page.locator("#collection > summary").click();
  const search = page.getByLabel("Find a handheld");
  if (!(await search.isVisible())) await page.locator("#collection-picker > summary").click();
  const results = page.locator("#model-results");
  for (const query of ["ds p", "ds pl", "ds plu", "ds plus", "ds+", "RG DS +"]) {
    await search.fill(query);
    await expect(results).toContainText("Anbernic RG DS Plus");
  }
  for (const query of ["lite p", "lite plus", "lite+"]) {
    await search.fill(query);
    await expect(results).toContainText("Retroid Pocket Duo Lite+");
  }
});

test("collection order keeps aspect labels and actions aligned in either mode", async ({ page }) => {
  await page.goto("/index.html");
  const editor = page.getByText("Edit my handhelds", { exact: true });
  await editor.click();
  const list = page.locator("#owned-models");
  const device = (id) => list.locator(`[data-key="${id}"]`);
  const grouping = page.getByLabel("Group by aspect ratio");
  const keys = () =>
    list.locator(".order-row:not(.order-group)").evaluateAll((nodes) => nodes.map((n) => n.dataset.key));
  const original = await keys();
  await expect(list.getByRole("button")).toHaveCount(0);
  const reorder = page.getByRole("button", { name: "Reorder", exact: true });
  await reorder.click();
  for (const grouped of [true, false]) {
    await grouping.setChecked(grouped);
    await expect(device("pocket-nova").locator(".order-aspect")).toHaveText("4:3");
    await expect(device("rc-thor").locator(".order-aspect")).toHaveText("16:9");
    await expect(list.locator(".order-group")).toHaveCount(grouped ? 3 : 0);
    const box1 = await device("pocket-nova")
      .getByRole("button", { name: /^Remove/ })
      .boundingBox();
    const box2 = await device("rc-thor")
      .getByRole("button", { name: /^Remove/ })
      .boundingBox();
    expect(Math.abs(box1.x - box2.x)).toBeLessThan(1);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(
      1,
    );
  }
  const up = device("pocket-nova").getByRole("button", { name: /^Move up,/ });
  await up.focus();
  await up.press("Enter");
  await expect(up).toBeFocused();
  expect((await keys()).indexOf("pocket-nova")).toBe(original.indexOf("pocket-nova") - 1);
  await grouping.check();
  const group = device("group-4:3");
  const moveGroup = group.getByRole("button", { name: /^Move up,/ });
  await moveGroup.click();
  await expect(group.getByRole("button", { name: /^Move down,/ })).toBeFocused();
  expect((await keys()).indexOf("pocket-nova")).toBe(0);
  await page.getByRole("button", { name: "Sort by aspect ratio" }).click();
  expect((await keys())[0]).toBe("rc-anbernic-rg-rotate");
  // A singleton in grouped order can be removed, and focus stays in the collection.
  await expect(device("rc-anbernic-rg-rotate").getByRole("button")).toHaveCount(1);
  await device("rc-anbernic-rg-rotate")
    .getByRole("button", { name: /Remove/ })
    .click();
  await expect(device("rc-anbernic-rg-rotate")).toHaveCount(0);
  await expect(device("pocket-nova").getByRole("button", { name: /^Remove/ })).toBeFocused();
  await page.getByRole("button", { name: "Done", exact: true }).click();
  await expect(list.getByRole("button")).toHaveCount(0);
  await reorder.click();
  await editor.click();
  await editor.click();
  await expect(reorder).toHaveAttribute("aria-expanded", "false");
  await expect(list.getByRole("button")).toHaveCount(0);
  await page.reload();
  await page.getByText("Edit my handhelds", { exact: true }).click();
  await expect(device("rc-anbernic-rg-rotate")).toHaveCount(0);
});

test("removing all handhelds requires confirmation and leaves the picker ready to add", async ({ page }) => {
  await page.goto("/index.html");
  const editor = page.getByText("Edit my handhelds", { exact: true });
  await editor.click();
  const start = page.getByRole("button", { name: "Remove all handhelds…" });
  const cancel = page.getByRole("button", { name: "Cancel", exact: true });
  const rows = page.locator("#owned-models .order-row:not(.order-group)");
  const count = await rows.count();
  await start.click();
  await expect(page.getByText(`Remove all ${count} handhelds?`)).toBeVisible();
  await expect(cancel).toBeFocused();
  await cancel.click();
  await expect(start).toBeFocused();
  await expect(rows).toHaveCount(count);
  await start.click();
  await page.getByRole("button", { name: "Remove all", exact: true }).click();
  await expect(rows).toHaveCount(0);
  await expect(start).toBeHidden();
  await expect(page.getByLabel("Find a handheld")).toBeFocused();
  await page.reload();
  await editor.click();
  await expect(page.getByText("Your collection is empty.")).toBeVisible();
  await page.getByRole("button", { name: "Add handheld", exact: true }).click();
  await expect(rows).toHaveCount(1);
  await expect(start).toBeVisible();
});

test("starter handhelds share the same order and assignments across all three views", async ({ page }) => {
  const ids = [
    "rc-anbernic-rg-rotate",
    "rc-anbernic-rg-476h",
    "pocket-nova",
    "rc-retroid-pocket-6",
    "rc-thor",
  ];
  await page.goto("/index.html");
  const headers = page.locator("#by-handheld thead th[data-device]");
  await expect(headers.locator(".placement-counts")).toHaveText([
    "★ 7 ◎ 0",
    "★ 37 ◎ 6",
    "★ 6 ◎ 37",
    "★ 8 ◎ 0",
    "★ 4 ◎ 0",
  ]);
  expect(await headers.evaluateAll((nodes) => nodes.map((node) => node.dataset.device))).toEqual(ids);
  await expect(page.locator("#coverage-full")).toHaveText("58");
  await expect(page.locator(".assignment-key strong")).toHaveText(["58", "43"]);
  await page.goto("/systems.html");
  await expect(page.locator('tr[data-system="nintendo.ds"] .primary-cell')).toHaveText("AYN Thor");
  await page.goto("/display.html?system=nintendo.ds");
  await expect(page.locator("#preview-handheld")).toHaveValue("rc-thor");
  await expect(page.locator("#paired-preview .paired-frame")).toHaveCount(2);
  expect(
    await page.locator("#devices .card").evaluateAll((nodes) => nodes.map((node) => node.dataset.device)),
  ).toEqual(ids);
});

test("a saved former starter collection still loads all six handhelds", async ({ page }) => {
  const ids = ["cube-xx", "pocket-classic", "g350", "rg477v", "pocket-nova", "rg-sp"];
  await page.goto("/index.html");
  await page.evaluate(
    (ids) =>
      localStorage.setItem("retro-system-mapper:collection:v2:/", JSON.stringify({ ids, order: "grouped" })),
    ids,
  );
  await page.reload();
  const headers = page.locator("#by-handheld thead th[data-device]");
  await expect(headers).toHaveCount(6);
  expect(await headers.evaluateAll((nodes) => nodes.map((node) => node.dataset.device))).toEqual(ids);
  await page.goto("/display.html?system=nintendo.game-boy-advance&device=rg-sp");
  await expect(page.locator("#preview-handheld")).toHaveValue("rg-sp");
  await expect(page.locator("#devices .card")).toHaveCount(6);
});
