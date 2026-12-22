// Exercise the public export without signing in or submitting any user data.
const assert = require("node:assert/strict");
const { chromium } = require(require.resolve("playwright", { paths: ["./apps/web"] }));
const [, , front, app] = process.argv;

(async () => {
  assert.equal(new URL(front).origin, front);
  assert.equal(new URL(app).origin, app);
  const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || "chrome" });
  try {
    for (const width of [390, 1440]) {
      const page = await browser.newPage({ viewport: { width, height: 850 }, reducedMotion: "reduce" });
      const errors = [];
      page.on("pageerror", e => errors.push(e.name));
      page.on("request", r => {
        const url = new URL(r.url());
        if (url.pathname.startsWith("/api/") || url.origin === app)
          errors.push("Unexpected account request");
      });
      await page.goto(front + "/");
      const login = page.getByRole("link", { name: "Sign in" }).first();
      assert.equal(await login.getAttribute("href"), app + "/login/");
      const start = page.getByRole("link", { name: "Start free" }).first();
      assert.equal(await start.getAttribute("href"), app + "/register/");
      await page.getByRole("link", { name: "Explore demo" }).click();
      await page.locator("textarea").first().waitFor();
      assert.equal(new URL(page.url()).origin, front);
      await page.goto(front + "/terms/");
      await page.getByRole("heading", { name: "Hosted pilot" }).waitFor();
      assert.deepEqual(errors, []);
      await page.close();
      console.log(width, "public links, demo and terms passed");
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
