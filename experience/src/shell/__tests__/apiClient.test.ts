import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { ApiError, apiRequest, SessionExpiredError, UnauthenticatedError } from "../api/apiClient";
import { useBlockedQueue } from "../session/blockedQueue";
import { useSessionStore } from "../session/sessionStore";
import { CSRF, json, makeSession, problem, resetShell, stubFetch } from "./support";

beforeEach(async () => {
  await resetShell();
  useSessionStore.getState().setSession(makeSession());
});
afterEach(resetShell);

describe("apiClient", () => {
  it("sends the cookie only: same-origin credentials, no Authorization, CSRF on state changes", async () => {
    const { calls } = stubFetch({ "GET /reviews/x": json({}), "POST /reviews/y": json({ ok: 1 }) });
    await apiRequest("/reviews/x");
    await apiRequest("/reviews/y", { method: "POST", body: { a: 1 } });
    expect(calls[0].url).toBe("/api/reviews/x");
    expect(calls.every((c) => c.credentials === "same-origin")).toBe(true);
    expect(calls.every((c) => !Object.keys(c.headers).some((h) => h.toLowerCase() === "authorization"))).toBe(true);
    expect(calls[0].headers["X-CSRF-Token"]).toBeUndefined();
    expect(calls[1].headers["X-CSRF-Token"]).toBe(CSRF);
    expect(calls[1].headers["Content-Type"]).toBe("application/json");
  });

  it("marks a background status check so it does not extend the idle deadline", async () => {
    const { calls } = stubFetch({ "GET /session": json({}) });
    await apiRequest("/session", { background: true });
    await apiRequest("/session");
    expect(calls[0].headers["X-Nebula-Activity"]).toBe("background");
    expect(calls[1].headers["X-Nebula-Activity"]).toBeUndefined();
  });

  it("blocks a state change on session expiry: nothing is retried, the work is held in memory", async () => {
    const { calls } = stubFetch({ "POST /reviews/y": problem(401, "session_expired") });
    const error = await apiRequest<never>("/reviews/y", { method: "POST", body: { n: 1 }, label: "Decision" }).catch((e) => e as SessionExpiredError,
    );
    expect(error).toBeInstanceOf(SessionExpiredError);
    expect(error.blocked).toMatchObject({ label: "Decision", method: "POST", body: { n: 1 } });
    expect(calls).toHaveLength(1); // zero automatic retries
    const queue = useBlockedQueue.getState();
    expect(queue.phase).toBe("expired");
    expect(queue.mutations).toHaveLength(1);
  });

  it("holds a read for one retry after re-authentication", async () => {
    const { calls } = stubFetch({
      "GET /reviews/x": [problem(401, "session_expired"), json({ id: "x" })],
    });
    const pending = apiRequest("/reviews/x");
    await Promise.resolve();
    await new Promise((r) => setTimeout(r));
    const queue = useBlockedQueue.getState();
    expect(queue.reads).toHaveLength(1);
    expect(calls).toHaveLength(1);
    const read = queue.reads[0];
    read.retry().then(read.resolve, read.reject);
    expect(await pending).toEqual({ id: "x" });
    expect(calls).toHaveLength(2);
  });

  it("treats an unauthenticated answer as signed out and a 403 csrf as a refused request", async () => {
    stubFetch({ "GET /a": problem(401, "unauthenticated"), "POST /b": problem(403, "csrf_rejected"), "GET /session": json(makeSession()) });
    await expect(apiRequest("/a")).rejects.toBeInstanceOf(UnauthenticatedError);
    expect(useSessionStore.getState().status).toBe("signed-out");
    useSessionStore.getState().setSession(makeSession());
    const refused = await apiRequest<never>("/b", { method: "POST", body: {} }).catch((e) => e as ApiError);
    expect(refused).toBeInstanceOf(ApiError);
    expect(refused.code).toBe("csrf_rejected");
  });

  it("registers every request with the hygiene registry so a reset can abort it", async () => {
    let aborted = false;
    stubFetch({
      "GET /slow": (call) => {
        void call;
        return new Promise<Response>(() => undefined);
      },
    });
    const { resetHygiene } = await import("../session/hygiene");
    const request = apiRequest("/slow").catch((e: Error) => {
      aborted = e.name === "AbortError";
    });
    await resetHygiene();
    await request;
    expect(aborted).toBe(true);
  });
});
