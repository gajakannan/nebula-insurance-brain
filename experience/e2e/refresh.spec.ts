import { expect, test } from "@playwright/test";
import { IDP, latestSession, reviewItem, recorder, recorderLog, resetRecorder, seed, signIn, sql } from "./support";

const basic = "Basic " + Buffer.from("brain:brain-dev-client-secret").toString("base64");

async function refreshGrant(token: string): Promise<{ status: number; error?: string }> {
  const response = await fetch(`${IDP}/application/o/token/`, {
    method: "POST",
    headers: { Authorization: basic, "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ grant_type: "refresh_token", refresh_token: token }),
  });
  const body = (await response.json().catch(() => ({}))) as { error?: string };
  return { status: response.status, error: body.error };
}

test.beforeEach(resetRecorder);

// S0009 AC2: with the access token forced to its renewal margin, 20 parallel requests make
// exactly one refresh grant; the rotated refresh token is the one revoked at logout, and
// authentik then refuses it (AC3, revocation available).
test("one refresh grant for a burst, and the rotated token is the one revoked", async ({ page }) => {
  await signIn(page, seed.alice.username);
  const { id } = latestSession(seed.alice);
  await resetRecorder();
  sql(`UPDATE browser_session SET access_expires_at = now() + interval '30 seconds' WHERE id = '${id}'`);

  const statuses = await page.evaluate(async (item) => {
    const responses = await Promise.all(
      Array.from({ length: 20 }, () => fetch(`/api/reviews/${item}`)),
    );
    return responses.map((r) => r.status);
  }, reviewItem(seed.alice, 0));
  expect(statuses).toHaveLength(20);
  expect(statuses.every((s) => s !== 401)).toBe(true);

  const grants = (await recorderLog()).filter((e) => e.grant_type === "refresh_token");
  expect(grants).toHaveLength(1);
  expect(grants[0].status).toBe(200);
  const rotated = grants[0].issued!; // authentik rotates the refresh token on every grant
  expect(rotated).toBeTruthy();
  expect(grants[0].refresh).not.toBe(rotated);

  await page.getByRole("button", { name: "Sign out" }).click();
  await page.waitForURL(/\/signed-out/);
  const revoked = (await recorderLog()).filter((e) => e.revoked);
  expect(revoked).toHaveLength(1);
  expect(revoked[0].revoked).toBe(rotated); // the token held after rotation
  expect(revoked[0].status).toBeLessThan(300);

  const { value } = await recorder<{ value: string | null }>(`token?hash=${rotated}`);
  expect(value).toBeTruthy();
  const replay = await refreshGrant(value!);
  expect(replay.status).toBeGreaterThanOrEqual(400); // authentik refuses the revoked token
  expect(replay.error).toBe("invalid_grant");
});

// S0009 AC3: a failing revocation endpoint still ends the session, is recorded, and the
// signed-out page says so; the response never claims success.
test("a failed revocation ends the session, is recorded and is shown", async ({ page }) => {
  await signIn(page, seed.alice.username);
  const { id } = latestSession(seed.alice);
  await recorder("fault", { path: "/revoke/", mode: "503", count: 5 });
  await page.getByRole("button", { name: "Sign out" }).click();
  await page.waitForURL(/\/signed-out/);
  await expect(page.getByText(/could not revoke your sign-in/)).toBeVisible();
  expect(sql(`SELECT end_reason FROM browser_session WHERE id = '${id}'`)).toBe("logout");
  expect(sql(`SELECT token_ciphertext IS NULL FROM browser_session WHERE id = '${id}'`)).toBe("t");
  const payload = sql(
    `SELECT payload->'revocation'->>'status' || '/' || (payload->'revocation'->>'reason') ` +
      `FROM session_event WHERE session_id = '${id}' AND event_type = 'logout'`,
  );
  expect(payload).toBe("failed/idp_unreachable");
  await recorder("fault", {});
});
