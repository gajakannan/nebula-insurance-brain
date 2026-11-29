import { act, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiRequest, SessionExpiredError } from "../api/apiClient";
import { useBlockedQueue } from "../session/blockedQueue";
import { completeReauth, newRef, startReauth } from "../session/reauth";
import { useSessionStore } from "../session/sessionStore";
import { json, makeSession, problem, renderShell, resetShell, stubFetch } from "./support";

const OTHER = "99999999-9999-4999-8999-999999999999";
const popupWindow = () => ({ closed: false, close: vi.fn() }) as unknown as Window;
const opener = (w: Window | null) => (() => w) as unknown as typeof window.open;

beforeEach(resetShell);
afterEach(async () => {
  vi.useRealTimers();
  await resetShell();
});

describe("popup and fallback", () => {
  it("opens a popup carrying a 128-bit ref", () => {
    const opened = vi.fn(() => popupWindow());
    renderShell("/");
    const ref = startReauth(opened as unknown as typeof window.open);
    const [url, name] = opened.mock.calls[0] as unknown as [string, string];
    const params = new URL(url, "http://localhost").searchParams;
    expect(url.startsWith("/api/auth/login?")).toBe(true);
    expect(params.get("mode")).toBe("popup");
    expect(params.get("reauth")).toBe(ref);
    expect(ref).toMatch(/^[A-Za-z0-9_-]{22}$/);
    expect(name).toBe("nebula-reauth");
    expect(newRef()).not.toBe(newRef());
  });

  it("ignores signals with a wrong ref, a foreign origin or an unexpected source (S0004 AC7)", async () => {
    const { calls } = stubFetch({ "GET /session": json(makeSession()) });
    renderShell("/");
    const popup = popupWindow();
    const ref = startReauth(opener(popup))!;
    await completeReauth("A".repeat(22)); // wrong ref
    const message = (init: MessageEventInit) =>
      window.dispatchEvent(new MessageEvent("message", { data: { type: "nebula.reauth", ref }, ...init }));
    message({ origin: "http://evil.example", source: popup as unknown as MessageEventSource });
    message({ origin: window.location.origin, source: window as unknown as MessageEventSource });
    await act(async () => undefined);
    expect(calls).toHaveLength(0);
    // a signal with no pending ref at all is ignored too
    useBlockedQueue.getState().clear();
  });

  it("a blocked popup offers 'Sign in on this page' with the lost-input warning (S0004 AC6)", async () => {
    renderShell("/");
    act(() => useBlockedQueue.getState().open());
    expect(await screen.findByRole("dialog")).toBeInTheDocument();
    act(() => void startReauth(opener(null)));
    expect(await screen.findByRole("button", { name: "Sign in on this page" })).toBeInTheDocument();
    expect(screen.getByText(/have not submitted will be lost/)).toBeInTheDocument();
    expect(sessionStorage.length).toBe(0); // no input was written anywhere
  });

  it("a popup closed without completing offers the same fallback", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const popup = popupWindow();
    renderShell("/");
    act(() => useBlockedQueue.getState().open());
    act(() => void startReauth(opener(popup)));
    (popup as unknown as { closed: boolean }).closed = true;
    await act(async () => void (await vi.advanceTimersByTimeAsync(600)));
    expect(useBlockedQueue.getState().popupFailed).toBe(false); // a late signal may still arrive
    await act(async () => void (await vi.advanceTimersByTimeAsync(2500)));
    expect(useBlockedQueue.getState()).toMatchObject({ phase: "popup", popupFailed: true });
  });

  it("a signal that arrives just after the popup closed still completes re-authentication", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const popup = popupWindow();
    stubFetch({ "GET /session": json(makeSession()) });
    renderShell("/");
    act(() => useBlockedQueue.getState().open());
    const ref = startReauth(opener(popup))!;
    (popup as unknown as { closed: boolean }).closed = true;
    await act(async () => void (await vi.advanceTimersByTimeAsync(700)));
    await act(async () => void (await completeReauth(ref)));
    await act(async () => void (await vi.advanceTimersByTimeAsync(3000)));
    expect(useBlockedQueue.getState().popupFailed).toBe(false);
    expect(useBlockedQueue.getState().phase).toBe("closed");
  });
});

describe("continuity after re-authentication", () => {
  async function blockedScenario(next: ReturnType<typeof makeSession>) {
    const stub = stubFetch({
      "GET /reviews/r1": [problem(401, "session_expired"), json({ id: "r1" })],
      "POST /reviews/d": [problem(401, "session_expired"), json({ applied: 1 })],
      "GET /session": json(next),
    });
    renderShell("/");
    const read = apiRequest("/reviews/r1");
    const write = await apiRequest<never>("/reviews/d", { method: "POST", body: { x: 1 }, label: "Decision 1" }).catch((e) => e as SessionExpiredError,
    );
    expect(write).toBeInstanceOf(SessionExpiredError);
    expect(await screen.findByText("Your session has ended")).toBeInTheDocument();
    const ref = startReauth(opener(popupWindow()))!;
    return { ...stub, read, write, ref };
  }

  it("same principal: GETs retry once, mutations wait for 'Submit now' with the new CSRF token (AC3, AC4)", async () => {
    const { calls, read, write, ref } = await blockedScenario(makeSession({ csrf_token: "B".repeat(43) }));
    await completeReauth(ref);
    expect(await read).toEqual({ id: "r1" }); // the read was retried once
    expect(calls.filter((c) => c.method === "POST")).toHaveLength(1); // the write is NOT re-sent
    expect(await screen.findByText("Confirm before sending")).toBeInTheDocument();
    expect(screen.getByText("Decision 1")).toBeInTheDocument();
    expect(screen.getByText("Not submitted")).toBeInTheDocument();

    const settled = vi.fn();
    write.blocked!.onSettled.push(settled);
    await userEvent.click(screen.getByRole("button", { name: "Submit now" }));
    await waitFor(() => expect(settled).toHaveBeenCalledWith({ ok: true, value: { applied: 1 } }));
    const posts = calls.filter((c) => c.method === "POST");
    expect(posts).toHaveLength(2);
    expect(posts[1].headers["X-CSRF-Token"]).toBe("B".repeat(43)); // the new session's token
    await waitFor(() => expect(useBlockedQueue.getState().phase).toBe("closed"));
  });

  it("'Cancel' discards the mutation without sending it", async () => {
    const { calls, write, ref } = await blockedScenario(makeSession());
    await completeReauth(ref);
    const settled = vi.fn();
    write.blocked!.onSettled.push(settled);
    await userEvent.click(await screen.findByRole("button", { name: "Cancel" }));
    expect(settled).toHaveBeenCalledWith(expect.objectContaining({ ok: false }));
    expect(calls.filter((c) => c.method === "POST")).toHaveLength(1);
    expect(useBlockedQueue.getState().mutations).toHaveLength(0);
  });

  it("a stale or revoked item is refused in context and never retried", async () => {
    const stub = stubFetch({
      "POST /reviews/d": [problem(401, "session_expired"), problem(404, "not_found")],
      "GET /session": json(makeSession()),
    });
    renderShell("/");
    const write = await apiRequest<never>("/reviews/d", { method: "POST", body: {} }).catch((e) => e as SessionExpiredError);
    const settled = vi.fn();
    write.blocked!.onSettled.push(settled);
    const ref = startReauth(opener(popupWindow()))!;
    await completeReauth(ref);
    await userEvent.click(await screen.findByRole("button", { name: "Submit now" }));
    await waitFor(() => expect(settled).toHaveBeenCalled());
    expect(settled.mock.calls[0][0]).toMatchObject({ ok: false, error: { status: 404 } });
    expect(stub.calls.filter((c) => c.method === "POST")).toHaveLength(2); // one blocked, one confirmed
  });

  it("a different principal: work is discarded, hygiene runs and the shell goes Home (AC5)", async () => {
    const other = makeSession();
    other.principal = { ...other.principal, id: OTHER, display_name: "Bob B" };
    const { calls, read, write, ref } = await blockedScenario(other);
    await completeReauth(ref);
    await expect(read).rejects.toBeInstanceOf(SessionExpiredError);
    expect(calls.filter((c) => c.method === "POST")).toHaveLength(1); // nothing was re-sent
    expect(useBlockedQueue.getState().mutations).toHaveLength(0);
    expect(useBlockedQueue.getState().phase).toBe("closed");
    expect(useSessionStore.getState().session?.principal.id).toBe(OTHER);
    void write;
  });
});
