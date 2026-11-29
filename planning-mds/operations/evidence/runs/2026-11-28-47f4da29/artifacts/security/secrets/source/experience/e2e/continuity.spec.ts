import { expect, test } from "@playwright/test";
import {
  ageSession,
  decisionCount,
  latestSession,
  resetRecorder,
  reviewItem,
  seed,
  signIn,
  sql,
} from "./support";

test.beforeEach(resetRecorder);

async function blockedDecision(page: import("@playwright/test").Page, person: typeof seed.alice) {
  await signIn(page, person.username, `/reviews/${reviewItem(person, 2)}`);
  await expect(page.getByTestId("field-list")).toBeVisible();
  ageSession(latestSession(person).id);
  await page.getByLabel("Corrected value").fill("$3,000,000");
  await page.getByRole("button", { name: "Correct" }).click();
  await expect(page.getByText("Your session has ended")).toBeVisible();
  await expect(page.getByTestId("receipt-message")).toContainText("Not submitted");
  expect(decisionCount(reviewItem(person, 2))).toBe(0); // the engine has not received it
  await expect(page.getByLabel("Corrected value")).toHaveValue("$3,000,000"); // input kept
}

async function reauthenticate(page: import("@playwright/test").Page) {
  const popupPromise = page.context().waitForEvent("page");
  await page.getByRole("button", { name: "Sign in again" }).click();
  await popupPromise; // authentik still has the same person's session: the popup completes on its own
  await expect(page.getByText("Confirm before sending")).toBeVisible();
}

// S0009 AC5: the decision reaches the engine only on "Submit now".
test("a blocked decision is sent only after re-confirmation", async ({ page }) => {
  const posts: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().includes("/decisions")) posts.push(r.url());
  });
  await blockedDecision(page, seed.alice);
  await reauthenticate(page);
  expect(decisionCount(reviewItem(seed.alice, 2))).toBe(0); // re-authentication alone sends nothing
  expect(posts).toHaveLength(1);
  await page.getByRole("button", { name: "Submit now" }).click();
  await expect(page.getByTestId("receipt-message")).toContainText("Recorded: 1 applied");
  expect(decisionCount(reviewItem(seed.alice, 2))).toBe(1);
  expect(posts).toHaveLength(2); // the blocked attempt and the one confirmed request
  expect(
    sql(`SELECT count(*) FROM audit_event WHERE actor_principal_id = '${seed.alice.principal_id}' AND event_type LIKE '%authorization%'`),
  ).not.toBe("0"); // the engine checked authority for it
});

// S0009 AC5: the grant was revoked during the gap: refused in context, never retried.
test("a decision whose grant was revoked meanwhile is refused without retry", async ({ page }) => {
  const posts: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().includes("/decisions")) posts.push(r.url());
  });
  await blockedDecision(page, seed.bob);
  await reauthenticate(page);
  sql(`UPDATE membership SET revoked_at = now() WHERE principal_id = '${seed.bob.principal_id}'`);
  try {
    await page.getByRole("button", { name: "Submit now" }).click();
    await expect(page.getByTestId("receipt-message")).toContainText("Not recorded");
    expect(decisionCount(reviewItem(seed.bob, 2))).toBe(0);
    expect(posts).toHaveLength(2); // blocked + one confirmed attempt; no retry
  } finally {
    sql(`UPDATE membership SET revoked_at = NULL WHERE principal_id = '${seed.bob.principal_id}'`);
  }
});
