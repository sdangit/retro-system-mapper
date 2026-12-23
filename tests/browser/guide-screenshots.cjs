// Run after make build. Each example starts with a clean offline browser profile.
const { chromium } = require("@playwright/test");
const { resolve } = require("node:path");
const { pathToFileURL } = require("node:url");
const { mkdir } = require("node:fs/promises");
const assert = require("node:assert/strict");

const output = resolve(__dirname, "../../docs/images");
async function capture(browser) {
  async function open(path, width = 1200, height = 1000) {
    const page = await browser.newPage({
      viewport: { width, height },
      colorScheme: "light",
      reducedMotion: "reduce",
      locale: "en-US",
    });
    page.setDefaultTimeout(6000);
    const base = pathToFileURL(resolve(__dirname, "../../dist/index.html"));
    await page.goto(new URL(path, base).href);
    return page;
  }
  async function save(page, name, top, bottom, padding = 16) {
    await page.evaluate(() => {
      document.activeElement.blur();
      window.scrollTo(0, 0);
    });
    await page.mouse.move(0, 0);
    const frame = page.viewportSize();
    const y = top ? Math.max(0, Math.floor((await page.locator(top).first().boundingBox()).y - padding)) : 0;
    const last = bottom && (await page.locator(bottom).last().boundingBox());
    const end = last ? Math.ceil(last.y + last.height + padding) : frame.height;
    assert(end <= frame.height, name + " exceeds viewport: " + end);
    await page.screenshot({
      path: resolve(output, name + ".png"),
      clip: { x: 0, y, width: frame.width, height: end - y },
      animations: "disabled",
    });
    console.log(name, end - y);
    await page.close();
  }
  async function collection(ids) {
    const page = await open("index.html", 1140, 1100);
    await page.evaluate(
      (ids) =>
        localStorage.setItem(
          "retro-system-mapper:collection:v2:" + location.pathname.replace(/[^/]*$/, ""),
          JSON.stringify({ ids, order: "individual" }),
        ),
      ids,
    );
    await page.reload();
    await page.locator("#mapping-settings > summary").click();
    await page.selectOption("#priority", "controls");
    return page;
  }

  const overview = await open("index.html", 1360, 1500);
  await overview.locator("#coverage-counts").waitFor();
  await overview.fill("#system-search", "Nintendo");
  await save(overview, "my-handhelds-overview", null, "#by-handheld table");

  const editor = await open("index.html", 1200, 1150);
  await editor.locator("#collection > summary").click();
  if (!(await editor.locator("#model-query").isVisible()))
    await editor.locator("#collection-picker > summary").click();
  await editor.fill("#model-query", "Zero 40");
  await editor.click("#reorder-collection");
  await save(editor, "collection-reorder", ".page-head", "#collection");

  const library = await open("systems.html", 1230, 1150);
  await library.fill("#library-search", "Game Boy");
  await library.uncheck('tr[data-system="nintendo.game-boy-color"] input');
  await save(library, "system-selection", ".page-head", ".library-save");

  const sets = await open("systems.html", 1230, 1230);
  await sets.selectOption("#active-set", "No-Intro");
  await sets.click("#apply-systems");
  await sets.selectOption("#source-set", "Redump");
  await sets.fill("#library-search", "sony");
  assert.equal(await sets.locator("#add-set").textContent(), "Add 23");
  await save(sets, "system-set-additions", "#system-sets", "#library-table");

  const overlap = await collection(["cube-xx", "rc-zero-40"]);
  await overlap.selectOption("#placement", "all");
  await overlap.fill("#system-search", "TATE");
  await overlap.click('.view-links a[href="#matrix"]');
  await overlap
    .locator('#matrix tr[data-system="arcade.mame-vertical"] td[data-state="secondary"]')
    .waitFor();
  await save(overlap, "placement-overlap", "#mapping-settings", "#matrix table");

  const blocked = await collection(["rc-anbernic-rg-ds-plus", "rc-anbernic-rg-dds"]);
  await blocked.check("#use-one-panel");
  await blocked.fill("#system-search", "mame");
  await blocked.click('#outside li[data-system="arcade.mame-vertical"] .system-name');
  await blocked.locator("#unplaced-info .placement-suggestion").waitFor();
  await blocked.mouse.move(0, 0);
  await blocked.locator("#unplaced-info").screenshot({ path: resolve(output, "why-unplaced.png") });
  await blocked.close();

  const display = await open(
    "display.html?" +
      new URLSearchParams({
        system: "nintendo.game-boy-advance",
        device: "rg-sp",
        scaling: "integer",
        collection: JSON.stringify(["rg-sp", "rc-anbernic-rg-476h"]),
      }),
    1200,
    1010,
  );
  await display.locator("#preview-handheld").waitFor();
  await save(display, "display-integer-fit", ".page-head", ".inspector");

  const filters = await open("index.html", 1160, 1040);
  await filters.click("#filter-toggle");
  await filters.selectOption("#mode-visibility", "collapse");
  await filters.fill("#system-search", "Atari Lynx");
  await filters.click(
    '#by-handheld td[data-device=rc-anbernic-rg-rotate] li[data-system="atari.lynx"] .system-disclosure summary',
  );
  await save(filters, "table-filters", ".set-summary", "#by-handheld table");

  const arcade = await open("arcade.html", 1024);
  await arcade.fill("#arcade-lookup", "19xxu");
  await arcade.locator("#arcade-results tbody tr").nth(1).waitFor();
  await save(arcade, "arcade-lookup", ".report-section h2", "#arcade-results", 6);
}

(async () => {
  await mkdir(output, { recursive: true });
  const browser = await chromium.launch();
  try {
    await capture(browser);
  } finally {
    await browser.close();
  }
})();
