// Browser check only for the isolated, randomly named test project.
const { chromium } = require(
  require.resolve("playwright", { paths: ["./apps/web"] }),
);
const { execFileSync } = require("node:child_process");
const { setTimeout: delay } = require("node:timers/promises");
const [mode, project] = process.argv.slice(2);
if (
  !/^ls-check-[0-9a-f]{10}$/.test(project) ||
  !["register", "login"].includes(mode)
)
  throw Error("Use python local.py check");
const title = "Synthetic persistence check";
const email = "daily-check@example.com";

(async () => {
  const browser = await chromium.launch({
    channel: process.env.BROWSER_CHANNEL || "chrome",
  });
  try {
    // This temporary site uses a separate certificate verified by the Python launcher.
    const page = await browser.newPage({ ignoreHTTPSErrors: true });
    page.setDefaultTimeout(15000);
    page.on("response", (response) => {
      if (response.status() >= 400 && response.url().includes("/api/v1/auth/"))
        console.error("Auth request failed", response.status());
    });
    await page.goto("https://localhost:18443/" + mode + "/");
    await page.getByLabel("Email address").fill(email);
    await page.getByRole("button", { name: "Send code" }).click();
    await page.getByText("Get your local code").waitFor();
    let token;
    for (let i = 0; i < 8 && !token; i++) {
      await delay(500);
      try {
        const output = execFileSync(
          "docker",
          [
            "exec",
            project + "-api-1",
            "python",
            "-m",
            "deploy.services",
            "code",
          ],
          { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] },
        );
        if (output.includes(email))
          token = output.trim().match(/\d{6,10}$/)?.[0];
      } catch {
        /* Mail delivery may still be in progress. */
      }
    }
    if (!token) throw Error("Local OTP delivery failed");
    await page.getByLabel("Verification code").fill(token);
    await page.getByRole("button", { name: "Verify code" }).click();
    if (mode === "register") {
      await page.getByLabel("Display name").fill("Daily Test");
      for (let step = 1; step <= 3; step++) {
        await page
          .getByRole("button", { name: "Continue", exact: true })
          .click();
      }
      await page.getByRole("button", { name: "Open Planify" }).click();
    }
    await page.getByRole("heading", { name: "Planify", level: 1 }).waitFor();
    if (mode === "login") {
      await page.goto("https://localhost:18443/login/");
      await page.getByRole("heading", { name: /already signed in/ }).waitFor();
      await page.getByRole("button", { name: "Open Planify" }).click();
      await page.getByLabel("Message Planify").waitFor();
      console.log("Existing session resumed without a second code.");
    }
    await page
      .getByRole("navigation", { name: "Workspace" })
      .getByRole("link", { name: "Dashboard" })
      .click();
    if (mode === "register") {
      await page.locator("h1").filter({ hasText: "Daily" }).waitFor();
      await page
        .getByRole("button", { name: "Add task", exact: true })
        .first()
        .click();
      const dialog = page.getByRole("dialog");
      await dialog.getByLabel("Task title").fill(title);
      await dialog
        .getByRole("button", { name: "Add task", exact: true })
        .first()
        .click();
    }
    await page.getByText(title, { exact: true }).first().waitFor();
    await page.reload();
    await page.getByText(title, { exact: true }).first().waitFor();
    if (mode === "login") {
      await page
        .getByRole("navigation", { name: "Workspace" })
        .getByRole("link", { name: "Tasks" })
        .click();
      await page.getByLabel("Commit to today · " + title).click();
      await page.getByText("Personal forecasts are off").waitFor();
      await page.getByLabel("Start focus · " + title).click();
      await page.getByRole("timer").waitFor();
      await page.getByRole("button", { name: "Stop" }).click();
      await page.getByRole("button", { name: "Zero" }).click();
      await page.getByText("0m confirmed").waitFor();
      console.log("Task commitment and zero-minute focus review passed.");
      await page
        .getByRole("navigation", { name: "Workspace" })
        .getByRole("link", { name: "Goals", exact: true })
        .click();
      await page.getByLabel("Goal", { exact: true }).fill("Study for an exam");
      await page.getByRole("button", { name: "Preview plan" }).click();
      await page.getByLabel("Step 4", { exact: true }).waitFor();
      console.log("Four-step goal draft opened without creating tasks.");
      if (process.env.LS_TEST_CHAT === "1") {
        await page.goto("https://localhost:18443/recommendations/");
        const input = page.getByLabel("Message Planify");
        await page.getByRole("button", { name: "Study", exact: true }).click();
        await page.getByLabel("Recent study ratings").fill("1, 0, 1");
        await page
          .getByRole("button", { name: "Use for next message" })
          .click();
        await input.fill(
          "Prepare for a data structures exam in 5 days. I struggle with binary trees. I have 1 hour daily from 6 to 8 pm.",
        );
        const response = page.waitForResponse(
          (r) => r.url().endsWith("/api/v1/coach"),
          { timeout: 100000 },
        );
        await input.press("Enter");
        const answer = await response;
        const body = await answer.json();
        if (body.comparison?.version !== "study-v1" || !body.comparison.tip)
          throw Error("Missing study comparison");
        await page
          .getByText(body.comparison.tip, { exact: false })
          .first()
          .waitFor();
        if (!answer.ok() || body.source !== "local_ai")
          throw Error("Local coach unavailable " + answer.status());
        await page.getByText("Local AI", { exact: true }).waitFor();
        await page.getByRole("button", { name: "Ask", exact: true }).click();
        await input.fill("How should I practice the first step?");
        const question = page.waitForResponse(
          (r) => r.url().endsWith("/api/v1/coach"),
          { timeout: 100000 },
        );
        await input.press("Enter");
        const detail = await (await question).json();
        if (detail.comparison)
          throw Error("Study inputs unexpectedly persisted");
        if (detail.source !== "local_ai" || !detail.answer || detail.outline)
          throw Error("Missing local AI answer");
        await page.locator(".planify-answer").waitFor();
        await page.getByText("Review and edit tasks").click();
        await page.getByLabel("Step 1", { exact: true }).waitFor();
        console.log(
          "Authenticated study comparison, local model and editable plan passed.",
        );
      }
    }
    console.log(
      mode === "register"
        ? "OTP, onboarding, task creation and reload passed."
        : "Fresh login and saved task verified after recreating the containers.",
    );
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
