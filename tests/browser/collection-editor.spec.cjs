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
    await expect(device("rg477v").locator(".order-aspect")).toHaveText("4:3");
    await expect(device("pocket-classic").locator(".order-aspect")).toHaveText("31:27");
    await expect(list.locator(".order-group")).toHaveCount(grouped ? 4 : 0);
    const box1 = await device("rg477v")
      .getByRole("button", { name: /^Remove/ })
      .boundingBox();
    const box2 = await device("pocket-classic")
      .getByRole("button", { name: /^Remove/ })
      .boundingBox();
    expect(Math.abs(box1.x - box2.x)).toBeLessThan(1);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(
      1,
    );
  }
  const up = device("rg477v").getByRole("button", { name: /^Move up,/ });
  await up.focus();
  await up.press("Enter");
  await expect(up).toBeFocused();
  expect((await keys()).indexOf("rg477v")).toBe(original.indexOf("rg477v") - 1);
  await grouping.check();
  const group = device("group-4:3");
  const moveGroup = group.getByRole("button", { name: /^Move up,/ });
  await moveGroup.click();
  await expect(moveGroup).toBeFocused();
  expect((await keys()).indexOf("rg477v")).toBe(1);
  await page.getByRole("button", { name: "Sort by aspect ratio" }).click();
  expect((await keys())[0]).toBe("cube-xx");
  // A singleton in grouped order can be removed, and focus stays in the collection.
  await expect(device("cube-xx").getByRole("button")).toHaveCount(1);
  await device("cube-xx")
    .getByRole("button", { name: /Remove/ })
    .click();
  await expect(device("cube-xx")).toHaveCount(0);
  await expect(device("pocket-classic").getByRole("button", { name: /^Remove/ })).toBeFocused();
  await page.getByRole("button", { name: "Done", exact: true }).click();
  await expect(list.getByRole("button")).toHaveCount(0);
  await reorder.click();
  await editor.click();
  await editor.click();
  await expect(reorder).toHaveAttribute("aria-expanded", "false");
  await expect(list.getByRole("button")).toHaveCount(0);
  await page.reload();
  await page.getByText("Edit my handhelds", { exact: true }).click();
  await expect(device("cube-xx")).toHaveCount(0);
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
