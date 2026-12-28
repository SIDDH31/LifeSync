import { expect, test } from "@playwright/test";
import { createDemo } from "../src/lib/demo";

// Serve the real hosted build with a fictional session and intercept all API traffic.
if (process.env.NEXT_PUBLIC_LIFESYNC_PILOT === "1") {
  for (const path of ["/login/", "/register/"]) {
    test("GitHub sign-in starts from " + path, async ({ page }) => {
      await page.route("**/api/v1/**", async (route) => {
        const req = route.request();
        const url = new URL(req.url()).pathname;
        if (url.endsWith("/auth/csrf"))
          return route.fulfill({
            json: { authenticated: false, csrf_token: "fixture" },
          });
        if (url.endsWith("/auth/providers"))
          return route.fulfill({ json: ["google", "github"] });
        if (url.endsWith("/auth/github") && req.method() === "POST")
          return route.fulfill({ json: { url: "/provider-test/" } });
        return route.abort();
      });
      await page.route("**/provider-test/", (route) =>
        route.fulfill({ body: "Provider reached" }),
      );
      await page.goto(path);
      await page.getByRole("button", { name: "Continue with GitHub" }).click();
      await expect(page).toHaveURL(/provider-test/);
    });
  }
  for (const width of [390, 1440]) {
    test(
      "one-message consent and reviewed cloud plan at " + width,
      async ({ page }) => {
        await page.addInitScript(() =>
          Object.defineProperty(window, "LanguageModel", { value: undefined }),
        );
        await page.setViewportSize({ width, height: 850 });
        const demo = createDemo();
        const sent: unknown[] = [];
        let saved: unknown;
        await page.route("**/api/v1/**", async (route) => {
          const req = route.request();
          const url = new URL(req.url());
          const path = url.pathname.slice("/api/v1".length) + url.search;
          if (path === "/auth/csrf")
            return route.fulfill({
              json: { authenticated: true, csrf_token: "fixture" },
            });
          if (req.method() === "GET") {
            const data = await demo.read<Record<string, unknown>>(path);
            return route.fulfill({
              json: path === "/me" ? { ...data, cloud_coach: true } : data,
            });
          }
          const body = req.postDataJSON();
          if (path === "/coach") {
            sent.push(body);
            const answer =
              body.mode === "ask"
                ? { source: "cloud_ai", answer: "Rehearse once with a timer." }
                : {
                    source: "cloud_ai",
                    outline: {
                      title: "Pottery fair",
                      steps: [
                        {
                          title: "Contact pottery vendors",
                          criterion: "Confirm three stalls.",
                          minutes: 15,
                        },
                      ],
                    },
                  };
            return route.fulfill({
              json:
                sent.length > 2
                  ? {
                      source: "unavailable",
                      cloud_failure: sent.length === 4 ? "truncated" : null,
                    }
                  : answer,
            });
          }
          if (path === "/goals") {
            saved = body;
            return route.fulfill({
              json: await demo.write("POST", path, body),
            });
          }
          return route.abort();
        });
        await page.goto("/recommendations/?mode=ask");
        const consent = page.getByRole("checkbox", {
          name: /Use Cloud AI once/,
        });
        const chat = page.getByLabel("Message Planify");
        async function submit(message: string) {
          await chat.fill(message);
          await chat.press("Enter");
        }
        await expect(
          page.getByRole("button", { name: "Ask", exact: true }),
        ).toHaveAttribute("aria-pressed", "true");
        await expect(consent).not.toBeChecked();
        await submit("Which deadline comes first?");
        await expect(page.getByText(/earliest deadline/)).toBeVisible();
        expect(sent).toEqual([]);
        await consent.check();
        await submit("How can I prepare a talk?");
        await expect(
          page.getByText("Rehearse once with a timer."),
        ).toBeVisible();
        await expect(consent).not.toBeChecked();
        await page.getByRole("button", { name: "Plan", exact: true }).click();
        await consent.check();
        await submit("Organize a pottery fair in five days");
        await expect(
          page.getByLabel("Draft title 1", { exact: true }),
        ).toHaveValue("Contact pottery vendors");
        await expect(consent).not.toBeChecked();
        expect(sent).toEqual([
          {
            cloud_consent: true,
            mode: "ask",
            message: "How can I prepare a talk?",
          },
          {
            cloud_consent: true,
            mode: "plan",
            message: "Organize a pottery fair in five days",
          },
        ]);
        await page.getByText("Review and edit tasks").click();
        await expect(page.getByText(/Cloud AI draft/)).toBeVisible();
        await page
          .getByLabel("Step 1", { exact: true })
          .fill("Confirm pottery vendors");
        await page.getByRole("button", { name: "Save goal and tasks" }).click();
        await expect(page.getByText("View goals")).toBeVisible();
        expect(saved).toMatchObject({ source: "cloud_ai" });
        await page.getByRole("button", { name: "Ask", exact: true }).click();
        await consent.check();
        await submit("How can I protect my breaks?");
        await expect(page.getByText(/Cloud AI couldn’t provide/)).toBeVisible();
        await expect(page.getByText(/your 5-minute break/)).toBeVisible();
        await consent.check();
        await submit("how to plan reading the ai engineering book b publisher");
        await expect(
          page.getByText(/Cloud AI stopped before finishing/),
        ).toBeVisible();
        await expect(page.locator(".planify-answer").last()).toContainText(
          "Read AI Engineering",
        );
        await expect(page.locator(".planify-answer").last()).toContainText(
          "chatbot",
        );
        await expect(consent).not.toBeChecked();
        expect(sent).toHaveLength(4);
        await expect(page.locator("body")).toHaveJSProperty(
          "scrollWidth",
          width,
        );
      },
    );
  }
}
