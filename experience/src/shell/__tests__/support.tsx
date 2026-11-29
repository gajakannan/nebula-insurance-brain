import { QueryClient } from "@tanstack/react-query";
import { vi } from "vitest";
import { initI18n } from "../../i18n";
import { abandonReauth } from "../session/reauth";
import { useBlockedQueue } from "../session/blockedQueue";
import { bindQueryClient, resetHygiene } from "../session/hygiene";
import { useSessionStore } from "../session/sessionStore";
import type { BrowserSession } from "../session/types";

initI18n();

export const CSRF = "A".repeat(43);
const USER = "11111111-1111-4111-8111-111111111111";
const TENANT = "22222222-2222-4222-8222-222222222222";
const KB = "33333333-3333-4333-8333-333333333333";

export function makeSession(overrides: Partial<BrowserSession> = {}): BrowserSession {
  const now = Date.now();
  return {
    contract: "browser-session/v1",
    principal: { id: USER, display_name: "Alice A", kind: "USER", issuer: "https://idp.test/" },
    session: {
      idle_expires_at: new Date(now + 30 * 60_000).toISOString(),
      absolute_expires_at: new Date(now + 8 * 3_600_000).toISOString(),
      idle_warning_seconds: 120,
      server_time: new Date(now).toISOString(),
    },
    csrf_token: CSRF,
    memberships: [
      {
        tenant_id: TENANT,
        tenant_name: "Acme",
        knowledge_base_id: KB,
        knowledge_base_name: "Claims",
        role: "TenantMember",
      },
    ],
    grant_revision: "a".repeat(64),
    active_knowledge_base: null,
    flags: { "review-panel": true },
    ...overrides,
  };
}

export const IDS = { USER, TENANT, KB };

export interface Call {
  url: string;
  method: string;
  headers: Record<string, string>;
  body: unknown;
  credentials?: RequestCredentials;
}

type Reply = Response | ((call: Call) => Response | Promise<Response>);

export function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": status >= 400 ? "application/problem+json" : "application/json" },
  });
}

export function problem(status: number, code: string): Response {
  return json({ type: "about:blank", title: code, status, code, traceId: "t" }, status);
}

/** Replaces `fetch` with a router over `METHOD path` keys; every call is recorded. */
export function stubFetch(routes: Record<string, Reply | Reply[]>) {
  const calls: Call[] = [];
  const queues = new Map<string, Reply[]>();
  const fn = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const call: Call = {
      url: String(input),
      method: init?.method ?? "GET",
      headers: Object.fromEntries(Object.entries((init?.headers as Record<string, string>) ?? {})),
      body: init?.body ? JSON.parse(String(init.body)) : undefined,
      credentials: init?.credentials,
    };
    calls.push(call);
    const key = `${call.method} ${call.url.replace(/^\/api/, "")}`;
    const entry = routes[key];
    if (entry === undefined) throw new Error(`unexpected request: ${key}`);
    let reply: Reply;
    if (Array.isArray(entry)) {
      const queue = queues.get(key) ?? [...entry];
      queues.set(key, queue);
      reply = queue.length > 1 ? queue.shift()! : queue[0];
    } else {
      reply = entry;
    }
    const signal = init?.signal;
    const aborted = new Promise<never>((_, reject) => {
      signal?.addEventListener("abort", () =>
        reject(new DOMException("The operation was aborted.", "AbortError")),
      );
    });
    const response = typeof reply === "function" ? reply(call) : reply.clone();
    return Promise.race([Promise.resolve(response), aborted]);
  });
  vi.stubGlobal("fetch", fn);
  return { calls, fn };
}

export async function resetShell(): Promise<void> {
  abandonReauth();
  vi.unstubAllGlobals();
  useBlockedQueue.getState().clear();
  useSessionStore.getState().clear("loading");
  const client = new QueryClient();
  bindQueryClient(client);
  await resetHygiene();
}

import { QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { buildRoutes } from "../router";

export function renderShell(path = "/", session: BrowserSession | null = makeSession()) {
  const client = new QueryClient();
  bindQueryClient(client);
  if (session) useSessionStore.getState().setSession(session);
  const router = createMemoryRouter(buildRoutes(), { initialEntries: [path] });
  const view = render(
    <QueryClientProvider client={client}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
  return { ...view, router, client };
}
