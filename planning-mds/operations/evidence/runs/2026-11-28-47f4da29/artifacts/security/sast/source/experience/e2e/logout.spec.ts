import { execFileSync } from "node:child_process";
import { expect, test } from "@playwright/test";
import { IDP, latestSession, recorder, resetRecorder, seed, signIn, sql } from "./support";

test.beforeEach(resetRecorder);

function restartEngine(): void {
  execFileSync("docker", ["restart", "brain-e2e-engine-1"]);
  for (let attempt = 0; attempt < 60; attempt += 1) {
    try {
      execFileSync("curl", ["-fsS", "http://localhost:8101/openapi.json"], { stdio: "ignore" });
      return;
    } catch {
      execFileSync("sleep", ["2"]);
    }
  }
  throw new Error("the engine did not come back");
}

// S0005 AC7, success: the identity provider returns the browser to the BFF within two minutes.
test("end-session completed, and the next sign-in asks for credentials", async ({ page }) => {
  await signIn(page, seed.alice.username);
  const { id } = latestSession(seed.alice);
  await page.getByRole("button", { name: "Sign out" }).click();
  await page.waitForURL(/\/signed-out\?end_session=completed/);
  await expect(page.getByText("You were also signed out at the identity provider.")).toBeVisible();
  expect(sql(`SELECT end_session_outcome FROM browser_session WHERE id = '${id}'`)).toBe("completed");
  expect(
    sql(`SELECT count(*) FROM session_event WHERE session_id = '${id}' AND event_type = 'end_session_completed'`),
  ).toBe("1");
  await page.getByRole("link", { name: "Sign in" }).click();
  await page.waitForURL((url) => url.port === "9010");
  await page.waitForTimeout(2000); // it must stay on the login page, not slip back signed in
  expect(new URL(page.url()).port).toBe("9010");
});

// S0005 AC7, unconfirmed: the final return navigation never happens.
test("an aborted return is swept to unconfirmed and the next load warns", async ({ page }) => {
  await signIn(page, seed.alice.username);
  const { id } = latestSession(seed.alice);
  await page.route("**/api/auth/end-session/return*", (route) => route.abort());
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect
    .poll(() => sql(`SELECT end_session_outcome FROM browser_session WHERE id = '${id}'`))
    .toBe("pending");
  sql(`UPDATE browser_session SET end_session_requested_at = now() - interval '3 minutes' WHERE id = '${id}'`);
  await page.unroute("**/api/auth/end-session/return*");
  // any BFF session read sweeps the stale pending row (here: signing in again)
  await signIn(page, seed.alice.username);
  expect(sql(`SELECT end_session_outcome FROM browser_session WHERE id = '${id}'`)).toBe("unconfirmed");
  expect(
    sql(`SELECT count(*) FROM session_event WHERE session_id = '${id}' AND event_type = 'end_session_unconfirmed'`),
  ).toBe("1");
  // a pending record older than two minutes on any shell load shows the warning
  await page.evaluate(() =>
    sessionStorage.setItem(
      "nebula.signout",
      JSON.stringify({ revocation: "succeeded", end_session: "pending", started_at: Date.now() - 180_000 }),
    ),
  );
  await page.reload();
  await expect(page.getByRole("alert")).toContainText("could not confirm");
});

// S0005 AC7, failed: the identity provider publishes no end-session endpoint.
test("no end-session endpoint is recorded as failed", async ({ page }) => {
  await recorder("strip-end-session", { on: true });
  restartEngine(); // the engine caches discovery for an hour
  try {
    await signIn(page, seed.alice.username);
    const { id } = latestSession(seed.alice);
    await page.getByRole("button", { name: "Sign out" }).click();
    await page.waitForURL(/\/signed-out/);
    await expect(page.getByRole("alert")).toContainText("could not confirm");
    expect(sql(`SELECT end_session_outcome FROM browser_session WHERE id = '${id}'`)).toBe("failed");
    expect(
      sql(`SELECT payload->'end_session'->>'reason' FROM session_event WHERE session_id = '${id}' AND event_type = 'logout'`),
    ).toBe("no_endpoint");
  } finally {
    await recorder("strip-end-session", { on: false });
    restartEngine();
  }
  void IDP;
});
