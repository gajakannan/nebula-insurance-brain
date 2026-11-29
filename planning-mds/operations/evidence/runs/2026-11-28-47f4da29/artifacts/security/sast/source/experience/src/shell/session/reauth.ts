import { ApiError, SessionExpiredError } from "../api/apiClient";
import { listen } from "./channel";
import { discardQueue, useBlockedQueue } from "./blockedQueue";
import { fetchSession, applySession } from "./sessionService";
import { useSessionStore } from "./sessionStore";

/** Popup re-authentication (ADR-0082 D8, S0004). The completion signal is accepted only from
 * this origin, only while a popup is pending, and only with the pending `ref`. */

const POPUP_NAME = "nebula-reauth";
export const CLOSE_GRACE_MS = 2000;
let pendingRef: string | null = null;
let popup: Window | null = null;
let watcher: ReturnType<typeof setInterval> | null = null;
let unlisten: (() => void) | null = null;
let goHome: () => void = () => window.location.assign("/");

/** The router registers how to reach Home after a different person signs in. */
export function setHomeNavigator(navigate: () => void): void {
  goHome = navigate;
}

export function newRef(): string {
  const bytes = new Uint8Array(16); // 128 random bits
  crypto.getRandomValues(bytes);
  return btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function currentRoute(): string {
  return window.location.pathname;
}

export function loginUrl(params: Record<string, string>): string {
  return `/api/auth/login?${new URLSearchParams(params).toString()}`;
}

/** Same page, full redirect: the lost-input fallback (S0004 AC6). */
export function signInOnThisPage(): void {
  window.location.assign(loginUrl({ return_to: currentRoute() }));
}

/** Forgets a pending popup (used when the page state is reset, and by tests). */
export function abandonReauth(): void {
  stopWatching();
}

function stopWatching(): void {
  if (watcher) clearInterval(watcher);
  watcher = null;
  unlisten?.();
  unlisten = null;
  pendingRef = null;
  popup = null;
  window.removeEventListener("message", onWindowMessage);
}

function onWindowMessage(event: MessageEvent): void {
  if (event.origin !== window.location.origin) return;
  if (popup && event.source !== popup) return;
  const data = event.data as { type?: unknown; ref?: unknown } | null;
  if (data?.type === "nebula.reauth" && typeof data.ref === "string") void completeReauth(data.ref);
}

export function startReauth(open: typeof window.open = window.open.bind(window)): string | null {
  const queue = useBlockedQueue.getState();
  stopWatching();
  const ref = newRef();
  const opened = open(
    loginUrl({ mode: "popup", reauth: ref, return_to: currentRoute() }),
    POPUP_NAME,
    "popup,width=520,height=720",
  );
  if (!opened) {
    queue.setPhase("popup", true); // blocked: offer "Sign in on this page"
    return null;
  }
  pendingRef = ref;
  popup = opened;
  queue.setPhase("popup");
  window.addEventListener("message", onWindowMessage);
  unlisten = listen((message) => {
    if (message.type === "nebula.reauth") void completeReauth(message.ref);
  });
  watcher = setInterval(() => {
    if (!popup?.closed) return;
    // The page closes itself right after it signals, so a closed popup is not yet a failure:
    // give a late signal a moment to arrive before offering the fallback.
    if (watcher) clearInterval(watcher);
    watcher = null;
    setTimeout(() => {
      if (pendingRef !== ref) return; // completed in the meantime
      stopWatching();
      useBlockedQueue.getState().setPhase("popup", true); // closed without completing
    }, CLOSE_GRACE_MS);
  }, 500);
  return ref;
}

/** While a popup is pending, the background poll stands aside: it would apply the new session
 * (and its cache reset) underneath the re-authentication that is about to read it. */
export function reauthPending(): boolean {
  return pendingRef !== null;
}

/** Resolves a signal. A wrong `ref`, or none pending, is ignored. */
export async function completeReauth(ref: string): Promise<void> {
  if (!pendingRef || ref !== pendingRef) return;
  const mine = useSessionStore.getState().session?.principal.id;
  stopWatching();
  try {
    // A cache reset triggered by another tab's message can abort this read: read once more.
    const next = await fetchSession().catch((error: unknown) => {
      if (error instanceof DOMException && error.name === "AbortError") return fetchSession();
      throw error;
    });
    const change = await applySession(next);
    if (change === "principal" || (mine && next.principal.id !== mine)) {
      // A different person signed in: nothing from the previous session survives.
      discardQueue(new SessionExpiredError());
      goHome();
      return;
    }
    const { reads, mutations } = useBlockedQueue.getState();
    for (const read of reads) read.retry().then(read.resolve, read.reject); // GETs once
    useBlockedQueue.setState({ reads: [] });
    if (mutations.length > 0) useBlockedQueue.getState().setPhase("reconfirm");
    else useBlockedQueue.getState().clear();
  } catch (error) {
    useBlockedQueue.getState().setPhase("popup", true);
    if (!(error instanceof ApiError)) throw error;
  }
}

export async function submitBlocked(id: string): Promise<void> {
  const queue = useBlockedQueue.getState();
  const entry = queue.mutations.find((m) => m.id === id);
  if (!entry) return;
  queue.removeMutation(id);
  let settled;
  try {
    settled = { ok: true as const, value: await entry.run() };
  } catch (error) {
    settled = { ok: false as const, error };
  }
  entry.onSettled.forEach((cb) => cb(settled));
  if (useBlockedQueue.getState().mutations.length === 0) useBlockedQueue.getState().clear();
}

export function cancelBlocked(id: string): void {
  const queue = useBlockedQueue.getState();
  const entry = queue.mutations.find((m) => m.id === id);
  queue.removeMutation(id);
  entry?.onSettled.forEach((cb) => cb({ ok: false, error: new Error("cancelled") }));
  if (useBlockedQueue.getState().mutations.length === 0) useBlockedQueue.getState().clear();
}
