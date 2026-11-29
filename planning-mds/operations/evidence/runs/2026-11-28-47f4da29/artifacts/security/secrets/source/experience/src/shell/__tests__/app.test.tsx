import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { readFileSync } from "node:fs";
import path from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { App, stripTokenParam } from "../App";
import { ROUTES } from "../routes/registry";
import { startReauth } from "../session/reauth";
import { POLL_INTERVAL_MS } from "../session/SessionController";
import { useSessionStore } from "../session/sessionStore";
import { json, makeSession, problem, renderShell, resetShell, stubFetch } from "./support";

beforeEach(resetShell);
afterEach(async () => {
  vi.useRealTimers();
  window.history.replaceState(null, "", "/");
  sessionStorage.clear();
  await resetShell();
});

describe("bootstrap", () => {
  it("removes a `token` query parameter first and never reads or sends it", async () => {
    const { calls } = stubFetch({ "GET /session": json(makeSession()) });
    window.history.replaceState(null, "", "/?token=SECRET&keep=1");
    stripTokenParam();
    expect(window.location.search).toBe("?keep=1");
    render(<App />);
    await screen.findByTestId("home-name");
    expect(JSON.stringify(calls)).not.toContain("SECRET");
  });

  it("signed in: loads the session once and shows Home", async () => {
    const { calls } = stubFetch({ "GET /session": json(makeSession()) });
    render(<App />);
    expect(await screen.findByTestId("home-name")).toHaveTextContent("Alice A");
    expect(calls.map((c) => c.url)).toEqual(["/api/session"]);
  });

  it("no session: redirects to sign-in with the current route", async () => {
    stubFetch({ "GET /session": problem(401, "unauthenticated") });
    const assign = vi.fn();
    vi.stubGlobal("location", { ...window.location, assign, pathname: "/", search: "" });
    render(<App />);
    await waitFor(() => expect(assign).toHaveBeenCalledWith("/api/auth/login?return_to=%2F"));
  });

  it("an invalid session body is a retryable error, never 'signed out'", async () => {
    const { calls } = stubFetch({
      "GET /session": [json({ contract: "browser-session/v1", extra: true }), json(makeSession())],
    });
    render(<App />);
    expect(await screen.findByText("We could not load your session")).toBeInTheDocument();
    expect(useSessionStore.getState().status).toBe("error");
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByTestId("home-name")).toBeInTheDocument();
    expect(calls).toHaveLength(2);
  });

  it("a pending sign-out record older than two minutes lands on the signed-out page with the warning", () => {
    const { calls } = stubFetch({});
    sessionStorage.setItem(
      "nebula.signout",
      JSON.stringify({ revocation: "succeeded", end_session: "pending", started_at: Date.now() - 180_000 }),
    );
    window.history.replaceState(null, "", "/");
    render(<App />);
    expect(screen.getByText("You have signed out")).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent("could not confirm");
    expect(calls).toHaveLength(0);
  });

  it("public pages render without calling the session endpoint", () => {
    const { calls } = stubFetch({});
    window.history.replaceState(null, "", "/sign-in-failed");
    render(<App />);
    expect(screen.getByText("Sign-in did not complete")).toBeInTheDocument();
    expect(calls).toHaveLength(0);
  });
});

describe("signed-out page (S0005 AC3, AC7)", () => {
  function open(query: string, record?: object) {
    window.history.replaceState(null, "", `/signed-out${query}`);
    if (record) sessionStorage.setItem("nebula.signout", JSON.stringify(record));
    stubFetch({});
    render(<App />);
  }

  it("confirms the identity-provider sign-out only when the return was observed", () => {
    open("?end_session=completed", { revocation: "succeeded", end_session: "pending", started_at: Date.now() });
    expect(screen.getByText("You were also signed out at the identity provider.")).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(sessionStorage.getItem("nebula.signout")).toBeNull(); // the record is deleted
  });

  it.each(["failed", "unconfirmed"])("shows the warning for %s", (outcome) => {
    open(`?end_session=${outcome}`);
    expect(screen.getByRole("alert")).toHaveTextContent("could not confirm");
    expect(screen.queryByText(/also signed out at the identity provider/)).not.toBeInTheDocument();
  });

  it("shows the warning for a pending record older than two minutes", () => {
    open("", { revocation: "succeeded", end_session: "pending", started_at: Date.now() - 3 * 60_000 });
    expect(screen.getByRole("alert")).toHaveTextContent("could not confirm");
  });

  it("shows the revocation warning and asks for credentials on the next sign-in", () => {
    open("?end_session=completed", { revocation: "failed", end_session: "pending", started_at: Date.now() });
    expect(screen.getByText(/could not revoke your sign-in/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Sign in" })).toHaveAttribute("href", "/api/auth/login?prompt=login");
  });
});

describe("cross-tab and polling (S0005 AC6)", () => {
  it("polls every 30 s with the background header, and on focus", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const { calls } = stubFetch({ "GET /session": json(makeSession()) });
    renderShell("/");
    await act(async () => void (await vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS + 100)));
    expect(calls).toHaveLength(1);
    expect(calls[0].headers["X-Nebula-Activity"]).toBe("background");
    await act(async () => void window.dispatchEvent(new Event("focus")));
    await waitFor(() => expect(calls).toHaveLength(2));
  });

  it("the poll stands aside while a re-authentication popup is pending", async () => {
    const { calls } = stubFetch({ "GET /session": json(makeSession()) });
    renderShell("/");
    startReauth((() => ({ closed: false, close: vi.fn() })) as unknown as typeof window.open);
    await act(async () => void window.dispatchEvent(new Event("focus")));
    expect(calls).toHaveLength(0);
  });

  it("a poll that finds the session ended shows the signed-out page without the old data", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    stubFetch({ "GET /session": problem(401, "unauthenticated") });
    const { router } = renderShell("/");
    await act(async () => void (await vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS + 100)));
    await waitFor(() => expect(router.state.location.pathname).toBe("/signed-out"));
    expect(screen.queryByText("Acme", { exact: false })).not.toBeInTheDocument();
  });

  it("a session expired answer opens the dialog from the background poll too", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    stubFetch({ "GET /session": problem(401, "session_expired") });
    renderShell("/");
    await act(async () => void (await vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS + 100)));
    expect(await screen.findByText("Your session has ended")).toBeInTheDocument();
  });
});

describe("route registry", () => {
  it("keeps config/experience-routes.yaml in step with the client routes", () => {
    const file = readFileSync(path.resolve(__dirname, "../../../../config/experience-routes.yaml"), "utf8");
    const patterns = [...file.matchAll(/^\s*-\s*'(.+)'\s*$/gm)].map((m) => new RegExp(m[1]));
    const sample = (route: string) => route.replace(/:[A-Za-z]+/g, "0b6f2a54-31ad-4f0c-9d0e-5c3a2f1b7e11");
    expect(patterns.some((p) => p.test("/"))).toBe(true); // Home
    for (const entry of ROUTES.filter((r) => !r.navLabelKey)) {
      expect(patterns.some((p) => p.test(`/${sample(entry.path)}`))).toBe(true);
    }
    // and every allowed pattern is a registered route
    for (const pattern of patterns) {
      const matches = pattern.test("/") || ROUTES.some((entry) => pattern.test(`/${sample(entry.path)}`));
      expect(matches).toBe(true);
    }
  });
});
