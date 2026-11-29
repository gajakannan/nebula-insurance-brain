import { expect, test } from "@playwright/test";
import {
  ageSession,
  authentikLogin,
  decisionCount,
  latestSession,
  resetRecorder,
  reviewItem,
  seed,
  settle,
  signIn,
} from "./support";

test.beforeEach(resetRecorder);

// S0009 AC4: one browser, two people in turn: nothing of A is shown to B.
test("a second person in the same browser sees none of the first person's data", async ({ page }) => {
  await signIn(page, seed.alice.username);
  await expect(page.getByTestId("home-name")).toHaveText("Alice (Tenant A)");
  await expect(page.getByText("Tenant A").first()).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await page.waitForURL(/\/signed-out/);

  await signIn(page, seed.bob.username);
  await expect(page.getByTestId("home-name")).toHaveText("Bob (Tenant B)");
  const html = await page.content();
  expect(html).not.toContain("Alice");
  expect(html).not.toContain("Tenant A");
  expect(html).not.toContain("Claims A");
  expect(html).toContain("Tenant B");
});

// S0009 AC4: B completes a popup re-authentication on A's page.
test("a different person signing in through the popup replaces the page without leaking A", async ({
  page,
  context,
}) => {
  await signIn(page, seed.alice.username, `/reviews/${reviewItem(seed.alice, 1)}`);
  await expect(page.getByTestId("field-list")).toBeVisible();
  const decisions: string[] = [];
  page.on("request", (request) => {
    if (request.method() === "POST" && request.url().includes("/decisions")) decisions.push(request.url());
  });

  ageSession(latestSession(seed.alice).id);
  await page.getByLabel("Corrected value").fill("$9,999,999");
  await page.getByRole("button", { name: "Correct" }).click();
  await expect(page.getByText("Your session has ended")).toBeVisible();
  expect(decisionCount(reviewItem(seed.alice, 1))).toBe(0);

  // B, not A, authenticates in the popup: end A's identity-provider session first
  await context.clearCookies({ name: /^authentik/ });
  const popupPromise = context.waitForEvent("page");
  await page.getByRole("button", { name: "Sign in again" }).click();
  const popup = await popupPromise;
  await popup.waitForURL((url) => url.port === "9010");
  await authentikLogin(popup, seed.bob.username, { popup: true });

  await expect(page.getByTestId("home-name")).toHaveText("Bob (Tenant B)");
  await expect(page).toHaveURL(/\/$/);
  const html = await page.content();
  expect(html).not.toContain("Alice");
  expect(html).not.toContain("9,999,999");
  expect(html).not.toContain("Tenant A");
  // A's blocked decision was never sent, for A or for B
  expect(decisions).toHaveLength(1); // the blocked attempt itself, answered 401
  expect(decisionCount(reviewItem(seed.alice, 1))).toBe(0);
  expect(decisionCount(reviewItem(seed.bob, 1))).toBe(0);
});

// S0009 AC4: malicious return routes all land on `/`.
test("every malicious return route lands on the shell's Home", async ({ page }) => {
  const routes = [
    "https://evil.example/",
    "//evil.example/",
    "/\\evil.example",
    "/%2f%2fevil.example",
    "%2F%2Fevil.example",
    "javascript:alert(1)",
    "/reviews/not-a-uuid",
    "/unregistered",
    "http://localhost:4173.evil.example/",
    "/reviews/" + reviewItem(seed.alice, 1) + "/../../x",
  ];
  for (const route of routes) {
    await page.goto(`/api/auth/login?return_to=${encodeURIComponent(route)}`);
    if ((await settle(page)) === "idp") await authentikLogin(page, seed.alice.username);
    await expect(page.getByTestId("display-name")).toBeVisible();
    const landed = new URL(page.url());
    expect(landed.origin, route).toBe("http://localhost:4173");
    expect(landed.pathname, route).toBe("/");
  }
});

// S0001 AC5: a registered return route is honoured.
test("a registered return route is honoured", async ({ page }) => {
  const target = `/reviews/${reviewItem(seed.alice, 1)}`;
  await page.goto(`/api/auth/login?return_to=${encodeURIComponent(target)}`);
  if ((await settle(page)) === "idp") await authentikLogin(page, seed.alice.username);
  await expect(page.getByTestId("display-name")).toBeVisible();
  expect(new URL(page.url()).pathname).toBe(target);
});
