import { ApiError, apiRequest, bindApiHooks, UnauthenticatedError } from "../api/apiClient";
import { postMessageToTabs } from "./channel";
import { parseBrowserSession } from "./contracts";
import { resetHygiene } from "./hygiene";
import { useSessionStore } from "./sessionStore";
import type { BrowserSession, KnowledgeBaseRef } from "./types";

export type SessionChange = "none" | "principal" | "knowledge-base" | "grants";

/** What changed between two snapshots decides whether hygiene runs (S0005 AC5). */
export function classifyChange(previous: BrowserSession | null, next: BrowserSession): SessionChange {
  if (!previous) return "none";
  if (previous.principal.id !== next.principal.id) return "principal";
  const was = previous.active_knowledge_base;
  const now = next.active_knowledge_base;
  if (was?.knowledge_base_id !== now?.knowledge_base_id || was?.tenant_id !== now?.tenant_id) {
    return "knowledge-base";
  }
  if (previous.grant_revision !== next.grant_revision) return "grants";
  return "none";
}

/** Applies a fresh snapshot: hygiene finishes before anything for the new state renders. */
export async function applySession(next: BrowserSession): Promise<SessionChange> {
  const store = useSessionStore.getState();
  const change = classifyChange(store.session, next);
  if (change !== "none") {
    await resetHygiene();
    if (change === "principal") postMessageToTabs({ type: "principal-changed" });
  }
  useSessionStore.getState().setSession(next);
  return change;
}

export interface FetchOptions {
  /** `true` for the 30-second poll, which must not extend the idle deadline. */
  background?: boolean;
}

/** `GET /session`. An invalid body is a retryable error, never "signed out". */
export async function fetchSession(options: FetchOptions = {}): Promise<BrowserSession> {
  const body = await apiRequest<unknown>("/session", { background: options.background });
  const session = parseBrowserSession(body);
  if (!session) throw new ApiError(502, "invalid_session_body", "invalid session body");
  return session;
}

export async function refreshSession(options: FetchOptions = {}): Promise<SessionChange> {
  return applySession(await fetchSession(options));
}

export async function loadSession(): Promise<"ready" | "unauthenticated" | "error"> {
  useSessionStore.getState().setStatus("loading");
  try {
    await refreshSession();
    return "ready";
  } catch (error) {
    if (error instanceof UnauthenticatedError) return "unauthenticated";
    useSessionStore.getState().setStatus("error");
    return "error";
  }
}

export async function chooseKnowledgeBase(target: KnowledgeBaseRef | null): Promise<void> {
  const body = await apiRequest<unknown>("/session/active-knowledge-base", {
    method: "PUT",
    label: "Change active knowledge base",
    body: { contract: "active-knowledge-base-update/v1", active_knowledge_base: target },
  });
  const session = parseBrowserSession(body);
  if (!session) throw new ApiError(502, "invalid_session_body", "invalid session body");
  await applySession(session);
}

bindApiHooks({ refreshSession: async () => void (await refreshSession()) });
