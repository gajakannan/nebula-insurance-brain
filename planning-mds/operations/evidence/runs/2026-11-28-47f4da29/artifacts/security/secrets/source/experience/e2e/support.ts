import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { expect, test, type BrowserContext, type Page } from "@playwright/test";

const here = path.dirname(fileURLToPath(import.meta.url));

export interface Person {
  username: string;
  principal_id: string;
  tenant_id: string;
  knowledge_base_id: string;
  items: { id: string; batch: string }[];
}
export const seed = JSON.parse(readFileSync(path.join(here, ".seed.json"), "utf8")) as {
  alice: Person;
  bob: Person;
};

/** One open review item per test and browser project: decisions are permanent, so each spec
 * takes its own (`slot` is the spec's number; Firefox uses the upper half). */
export function reviewItem(person: Person, slot: number): string {
  const offset = test.info().project.name === "firefox" ? 5 : 0;
  return person.items[slot + offset].id;
}

export const IDP = "http://localhost:9010";
export const RECORDER = "http://localhost:9021";
export const PASSWORD = "devpassword";

/** Runs SQL against the e2e database and returns the rows as text (`|`-separated). */
export function sql(query: string): string {
  return execFileSync(
    "docker",
    ["exec", "brain-e2e-postgres-1", "psql", "-U", "brain", "-d", "brain", "-At", "-c", query],
    { encoding: "utf8" },
  ).trim();
}

export async function recorder<T = unknown>(
  action: string,
  body?: Record<string, unknown>,
): Promise<T> {
  const response = await fetch(`${RECORDER}/__control/${action}`, {
    method: body === undefined ? "GET" : "POST",
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return (await response.json()) as T;
}

export interface RecorderEntry {
  method: string;
  path: string;
  grant_type?: string;
  refresh?: string;
  issued?: string;
  revoked?: string;
  status?: number;
  injected?: string;
}
export const recorderLog = () => recorder<RecorderEntry[]>("log");
export const resetRecorder = () => recorder("reset", {});

/** Completes authentik's login flow through its flow-executor API (the UI form does not submit
 * under automation; the executor is the same code path the form drives). */
export async function authentikLogin(
  page: Page,
  username: string,
  options: { popup?: boolean } = {},
): Promise<void> {
  const search = new URL(page.url()).search.slice(1);
  const step = (data: Record<string, string> | null) =>
    page.evaluate(
      async ([query, payload]) => {
        const csrf = (document.cookie.match(/authentik_csrf=([^;]+)/) ?? [])[1] ?? "";
        const response = await fetch(
          `/api/v3/flows/executor/default-authentication-flow/?query=${encodeURIComponent(query as string)}`,
          {
            method: payload ? "POST" : "GET",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json", "X-authentik-CSRF": csrf },
            body: payload ? JSON.stringify(payload) : undefined,
          },
        );
        return response.json();
      },
      [search, data] as const,
    );
  await step(null);
  await step({ uid_field: username });
  const done = (await step({ password: PASSWORD })) as { to?: string };
  expect(done.to, "authentik accepted the credentials").toBeTruthy();
  if (options.popup) {
    // The callback page closes the popup itself, which cuts the navigation short (and, in
    // Firefox, leaves the response unbound): start it and do not wait.
    await page.evaluate((url) => void setTimeout(() => location.assign(url), 0), `${IDP}${done.to}`);
    return;
  }
  await page.goto(`${IDP}${done.to}`);
}

/** Waits until the browser is either on the shell's signed-in frame or on authentik's login. */
export async function settle(page: Page): Promise<"shell" | "idp"> {
  const shell = page.getByTestId("display-name").waitFor().then(() => "shell" as const);
  const idp = page.waitForURL((url) => url.port === "9010").then(() => "idp" as const);
  const where = await Promise.race([shell, idp]);
  return where;
}

/** Opens `target`, signs in at authentik if asked to, and waits for the shell. */
export async function signIn(page: Page, username: string, target = "/"): Promise<void> {
  await page.goto(target);
  if ((await settle(page)) === "idp") {
    await authentikLogin(page, username);
  }
  await expect(page.getByTestId("display-name")).toBeVisible();
}

/** The newest session of a person, straight from the database. */
export function latestSession(person: Person): { id: string; ended: string; reason: string } {
  const [id, ended, reason] = sql(
    `SELECT id, coalesce(ended_at::text, ''), coalesce(end_reason, '') FROM browser_session ` +
      `WHERE principal_id = '${person.principal_id}' ORDER BY created_at DESC LIMIT 1`,
  ).split("|");
  return { id, ended, reason };
}

/** Moves a session's whole timeline into the past so the server sees it as timed out. */
export function ageSession(id: string, interval = "31 minutes"): void {
  sql(
    `UPDATE browser_session SET created_at = created_at - interval '${interval}', ` +
      `last_activity_at = last_activity_at - interval '${interval}', ` +
      `idle_expires_at = idle_expires_at - interval '${interval}', ` +
      `absolute_expires_at = absolute_expires_at - interval '${interval}' WHERE id = '${id}'`,
  );
}

export const decisionCount = (item: string) =>
  Number(sql(`SELECT count(*) FROM review_decision WHERE review_item_id = '${item}'`));

export async function cookieNames(context: BrowserContext): Promise<string[]> {
  return (await context.cookies("http://localhost:4173")).map((c) => c.name);
}

export const TOKEN_PATTERN = /eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}/;
