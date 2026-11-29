import { registerRequest } from "../session/hygiene";
import { useBlockedQueue, type BlockedMutation } from "../session/blockedQueue";
import { useSessionStore } from "../session/sessionStore";

/** The only `fetch` caller in the shell (ADR-0082 D12). It uses `credentials: same-origin`,
 * adds `X-CSRF-Token` to state-changing calls, registers every request with the hygiene
 * registry, never sets `Authorization`, and never retries a state-changing method. */

export const API_BASE = "/api";
const UNSAFE = new Set(["POST", "PUT", "PATCH", "DELETE"]);

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message);
  }
}

/** The session ended and the request was held for re-authentication (S0004). */
export class SessionExpiredError extends ApiError {
  constructor(public blocked?: BlockedMutation) {
    super(401, "session_expired", "session expired");
  }
}

export class UnauthenticatedError extends ApiError {
  constructor() {
    super(401, "unauthenticated", "unauthenticated");
  }
}

export interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  /** Shown in the re-confirmation list when the request is blocked by session expiry. */
  label?: string;
  /** A status check that must not extend the idle deadline (PM assumption A5). */
  background?: boolean;
  responseType?: "json" | "arrayBuffer";
  /** Set by re-confirmation: the request is already past the expiry gate. */
  reconfirmed?: boolean;
}

type Hooks = { refreshSession: () => Promise<void> };
let hooks: Hooks = { refreshSession: async () => undefined };
export function bindApiHooks(next: Hooks): void {
  hooks = next;
}

let sequence = 0;

async function problemCode(response: Response): Promise<{ code: string; title: string }> {
  try {
    const body = await response.json();
    return { code: String(body.code ?? "unknown"), title: String(body.title ?? response.statusText) };
  } catch {
    return { code: "unknown", title: response.statusText };
  }
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const method = options.method ?? "GET";
  const unsafe = UNSAFE.has(method);
  const headers: Record<string, string> = {};
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  if (unsafe) {
    const csrf = useSessionStore.getState().session?.csrf_token;
    if (csrf) headers["X-CSRF-Token"] = csrf;
  }
  if (options.background) headers["X-Nebula-Activity"] = "background";

  const controller = new AbortController();
  const unregister = registerRequest(controller);
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      credentials: "same-origin",
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      signal: controller.signal,
    });
  } finally {
    unregister();
  }

  if (response.ok) {
    return (options.responseType === "arrayBuffer"
      ? await response.arrayBuffer()
      : await response.json()) as T;
  }

  const { code, title } = await problemCode(response);
  if (response.status === 401 && code === "session_expired") {
    return handleExpired<T>(path, options, method);
  }
  if (response.status === 401) {
    useSessionStore.getState().clear("signed-out");
    throw new UnauthenticatedError();
  }
  if (response.status === 403 && code === "csrf_rejected") {
    await hooks.refreshSession().catch(() => undefined); // a fresh token for the next attempt
  }
  throw new ApiError(response.status, code, title);
}

function handleExpired<T>(path: string, options: RequestOptions, method: string): Promise<T> {
  const queue = useBlockedQueue.getState();
  if (options.reconfirmed) {
    queue.open();
    return Promise.reject(new SessionExpiredError());
  }
  if (UNSAFE.has(method)) {
    const entry: BlockedMutation = {
      id: `m${++sequence}`,
      label: options.label ?? `${method} ${path}`,
      method,
      path,
      body: options.body,
      run: () => apiRequest(path, { ...options, reconfirmed: true }),
      onSettled: [],
    };
    queue.addMutation(entry);
    queue.open();
    return Promise.reject(new SessionExpiredError(entry)); // never sent again on its own
  }
  return new Promise<T>((resolve, reject) => {
    queue.addRead({
      id: `r${++sequence}`,
      retry: () => apiRequest<T>(path, { ...options, reconfirmed: true }),
      resolve: resolve as (value: unknown) => void,
      reject,
    });
    queue.open();
  });
}
