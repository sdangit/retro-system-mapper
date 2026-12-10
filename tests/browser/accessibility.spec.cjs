const { test, expect } = require("@playwright/test");
const { AxeBuilder } = require("@axe-core/playwright");

for (const view of ["index", "display", "systems"]) {
  test(view + " controls reflow and pass automated accessibility checks", async ({ page }) => {
    await page.goto("/" + view + ".html");
    if (view === "index") {
      await page
        .getByRole("searchbox", { name: "Filter systems by name or folder alias" })
        .fill("Atari Lynx");
      await page.getByText("Edit my handhelds", { exact: true }).click();
      const search = page.getByLabel("Find a handheld");
      if (!(await search.isVisible())) await page.locator("#collection-picker > summary").click();
      await search.fill("Predator Atlas");
      await page.getByRole("button", { name: "Reorder" }).click();
      await page.locator("#mapping-settings summary").click();
      await page.locator("#placement-filter summary").click();
    } else if (view === "systems") {
      await page.getByLabel("Search systems").fill("Atari Lynx");
    } else {
      const picker = page.getByRole("combobox", { name: "Original system" });
      await picker.fill("Atari Lynx");
      await picker.press("ArrowDown");
      await expect(picker).toHaveAttribute("aria-expanded", "true");
      await picker.press("Enter");
      await expect(picker).toHaveValue("Atari Lynx");
      await expect(picker).toHaveAttribute("aria-expanded", "false");
    }
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth),
    ).toBeLessThanOrEqual(1);
    const result = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
      .analyze();
    const failures = result.violations.map(({ id, nodes }) => ({
      id,
      count: nodes.length,
      example: nodes[0].target,
      reason: nodes[0].failureSummary,
    }));
    expect(failures).toEqual([]);
  });
}
