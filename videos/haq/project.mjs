/** The Haq hackathon video. Films the static demo (docs/) and the title pages in stage/. */
const ROOT = new URL("../../", import.meta.url);
const DEMO = new URL("docs/index.html", ROOT).href, STAGE = new URL("stage/index.html", import.meta.url).href;

export const config = { url: STAGE, displayUrl: "haq", viewport: { width: 1920, height: 1080 }, zoom: 1.3, locale: "en-IN", colorScheme: "light", voice: { provider: "kokoro", voice: "af_heart", speed: 1 } };

const show = (page, id) => page.evaluate((x) => window.stage.show(x), id);

export async function prepare({ page }) {
  await page.goto(STAGE, { waitUntil: "load" });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(500);
}

async function go(d, page, url, ready, after) {
  await d.cut(async () => {
    await page.goto(url, { waitUntil: "load" });
    await page.locator(ready).first().waitFor({ state: "attached", timeout: 8000 });
    if (after) await after({ timeout: 8000 });
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(700);
  }, { keep: 0.1 });
}

export async function run(d, { page }) {
  const stage = (fn, x) => page.evaluate(([f, v]) => window.stage[f](v), [fn, x]);
  const demo = (id, ready) => go(d, page, DEMO, "main h1", async (o) => { await page.locator(`[data-id="${id}"]`).click(o); await page.locator(ready).first().waitFor({ state: "visible", timeout: 8000 }); });
  await d.glide(1916, 1076, 500);
  await d.until("paper", -0.3);
  await show(page, "paper");
  await d.until("canal", -0.3);
  await show(page, "canal");
  await d.until("canal", 0.9);
  await stage("cut");
  await d.until("zero", -0.2);
  await stage("zero");
  await d.until("why", 0.3);
  await show(page, "paper");
  await d.until("why", 1.6);
  await stage("late");
  await d.until("scale", -0.3);
  await show(page, "scale");
  await d.until("most", 0);
  await stage("bar");
  await d.until("open", -0.3);
  await show(page, "close");
  await d.until("hard", -0.3);
  await show(page, "hard");
  await d.until("hard", 0);
  for (const i of [0, 1, 2]) { await stage("hard", i); await d.hold(1.5); }

  await d.until("app", -0.4);
  await demo("test-13", "#f-area");
  await d.point(page.locator(".view"), { ms: 500 });
  await d.until("fill", -0.2);
  await d.zoom(page.locator("#f-area"), { scale: 1.55, seconds: 3 });
  for (const [i, k] of ["area", "khasra"].entries()) { await d.until("fill", i * 1.1); await d.point(page.locator(`#f-${k} input`), { ms: 450 }); }
  await d.until("fill", 2.4);
  await d.point(page.locator(".sig"), { ms: 450 });
  await d.until("names", 0.2);
  await d.point(page.locator("#f-holders input"), { ms: 600 });
  await d.until("names", 3.6);
  await d.click(page.locator('[data-k="holders"]'), { ms: 500, zoom: false });
  await d.until("village", 0);
  await d.click(page.locator("#i-village"), { ms: 500, zoom: false });
  await d.until("village", 2.4);
  await page.fill("#i-village", "हर्राटोला");
  await d.click(page.locator('[data-k="village"]'), { ms: 400, zoom: false });
  await d.until("rest", 0);
  const fixed = { parent: "घासीराम टेकाम", dependents: "बिसाहिन बाई टेकाम, फूलमती टेकाम", address: "हर्राटोला, पोस्ट महुआडांड" };
  for (const k of ["parent", "dependents", "address", "gp", "tehsil"]) { if (fixed[k]) await page.fill(`#i-${k}`, fixed[k]); await page.locator(`[data-k="${k}"]`).click(); await d.hold(0.18); }
  await d.until("ready", -0.5);
  await d.click(page.locator('[data-k="district"]'), { ms: 300, zoom: false });
  await d.until("ready", 0.8);
  await d.point(page.locator(".ror h3"), { ms: 500 });
  await d.until("letter", -0.2);
  await d.reveal(page.locator(".out textarea"), { offset: 90 });

  await d.until("block", -0.4);
  await demo("test-12", ".stop");
  await d.until("block", 2.4);
  await d.point(page.locator(".stop"), { ms: 600 });
  await d.until("compare", -0.4);
  await demo("test-14", ".gap");
  await d.until("compare", 3.2);
  await d.point(page.locator("figure button").nth(0), { ms: 500 });
  await d.until("compare", 5.4);
  await d.point(page.locator("figure button").nth(1), { ms: 500 });
  await d.until("gap", -0.1);
  await d.point(page.locator(".gap"), { ms: 600 });

  await d.until("second", -0.3);
  await go(d, page, STAGE, "#qa img", () => show(page, "second"));
  await d.glide(1916, 1076, 400);
  await d.until("ask1", 1.4);
  await stage("ask", 0);
  await d.until("ask2", 1.8);
  await stage("ask", 1);
  await d.until("stain", 0);
  await demo("dev-02", "#f-holders");
  await d.point(page.locator("#f-holders input"), { ms: 700 });
  await d.until("results", -0.3);
  await go(d, page, STAGE, "#results h1", () => show(page, "results"));
  await d.glide(1916, 1076, 300);
  await d.until("num", 0);
  await stage("row", 0);
  await d.until("three", 0);
  await stage("row", 1);
  await d.until("close", -0.3);
  await show(page, "forest");
  await d.until("end", -0.2);
  await show(page, "close");
}
