import { expect, test } from "@playwright/test";
import {
  ageSession,
  latestSession,
  seed,
  signIn,
  sql,
  TOKEN_PATTERN,
} from "./support";

// S0009 AC1 (and S0001 AC2/AC3): after sign-in, renewal and logout, no access, refresh or ID
// token appears in any cookie, storage API, URL, response body or header the browser sees on the
// shell's origin, and the session cookie has the required attributes.
test("no token reaches the browser, and the session cookie is locked down", async ({
  page,
  context,
}) => {
  const urls: string[] = [];
  const leaks: string[] = [];
  page.on("request", (request) => urls.push(request.url()));
  page.on("response", async (response) => {
    if (new URL(response.url()).port !== "4173") return;
    const headers = JSON.stringify(response.headers());
    if (TOKEN_PATTERN.test(headers)) leaks.push(`header ${response.url()}`);
    const type = response.headers()["content-type"] ?? "";
    if (!/json|text|html|javascript/.test(type)) return;
    const body = await response.text().catch(() => "");
    if (!/\.(js|css)$/.test(response.url()) && TOKEN_PATTERN.test(body)) leaks.push(`body ${response.url()}`);
  });

  await signIn(page, seed.alice.username);

  // renewal: push the access token to its margin, then make one call
  const { id } = latestSession(seed.alice);
  sql(`UPDATE browser_session SET access_expires_at = now() + interval '30 seconds' WHERE id = '${id}'`);
  const status = await page.evaluate(async () => (await fetch("/api/session")).status);
  expect(status).toBe(200);
  expect(sql(`SELECT renewal_count FROM browser_session WHERE id = '${id}'`)).toBe("1");

  const cookies = await context.cookies("http://localhost:4173");
  const session = cookies.find((c) => c.name === "__Host-nebula_session");
  expect(session, "the session cookie exists").toBeDefined();
  expect(session).toMatchObject({ secure: true, httpOnly: true, sameSite: "Lax", path: "/" });
  expect(session!.domain).toBe("localhost"); // host-only: no Domain attribute
  expect(session!.value.length).toBeGreaterThanOrEqual(43); // 256 bits, base64url
  expect(TOKEN_PATTERN.test(session!.value)).toBe(false);
  // cookies are shared across ports on localhost; authentik's own session cookie is not ours
  for (const cookie of cookies.filter((c) => !c.name.startsWith("authentik"))) {
    expect(TOKEN_PATTERN.test(cookie.value), cookie.name).toBe(false);
  }

  const storage = await page.evaluate(async () => ({
    local: Object.keys(localStorage),
    session: Object.keys(sessionStorage),
    databases: (await indexedDB.databases()).map((d) => d.name),
    caches: await caches.keys(),
    values: JSON.stringify([{ ...localStorage }, { ...sessionStorage }]),
  }));
  expect(storage.local).toEqual([]);
  expect(storage.session).toEqual([]);
  expect(storage.databases).toEqual([]);
  expect(storage.caches).toEqual([]);
  expect(TOKEN_PATTERN.test(storage.values)).toBe(false);

  await page.getByRole("button", { name: "Sign out" }).click();
  await page.waitForURL(/\/signed-out/);
  const after = await page.evaluate(() => ({
    local: Object.keys(localStorage),
    session: Object.keys(sessionStorage),
  }));
  expect(after.local).toEqual([]);
  expect(after.session.filter((key) => key !== "nebula.signout")).toEqual([]);

  expect(urls.filter((u) => TOKEN_PATTERN.test(decodeURIComponent(u)))).toEqual([]);
  expect(urls.filter((u) => /[?&](access_token|refresh_token|id_token)=/.test(u))).toEqual([]);
  expect(leaks).toEqual([]);
  // the server holds the tokens, encrypted; the cookie is only a lookup key
  expect(sql(`SELECT token_ciphertext IS NULL FROM browser_session WHERE id = '${id}'`)).toBe("t");
  void ageSession;
});
