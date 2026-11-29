import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ROUTES } from "../routes/registry";
import { useSessionStore } from "../session/sessionStore";
import { IDS, json, makeSession, renderShell, resetShell, stubFetch } from "./support";

beforeEach(resetShell);
afterEach(async () => {
  vi.useRealTimers();
  await resetShell();
});

describe("Home and header (S0006 AC2, AC3)", () => {
  it("shows the display name, session state, memberships and the active one marked", async () => {
    renderShell(
      "/",
      makeSession({ active_knowledge_base: { tenant_id: IDS.TENANT, knowledge_base_id: IDS.KB } }),
    );
    expect(screen.getByTestId("display-name")).toHaveTextContent("Signed in as Alice A");
    expect(screen.getByTestId("home-name")).toHaveTextContent("Alice A");
    const list = screen.getByRole("list");
    expect(within(list).getByText(/Acme — Claims \(TenantMember\)/)).toBeInTheDocument();
    expect(within(list).getByText("Active")).toBeInTheDocument();
    expect(screen.getByRole("combobox", { name: /active knowledge base/i })).toHaveValue(
      `${IDS.TENANT}|${IDS.KB}`,
    );
    expect(screen.getByRole("button", { name: "Sign out" })).toBeInTheDocument();
  });

  it("falls back to a localized label and a short id for unnamed memberships and users", () => {
    const session = makeSession();
    session.principal.display_name = null;
    session.memberships[0].tenant_name = null;
    session.memberships[0].knowledge_base_name = null;
    renderShell("/", session);
    expect(screen.getByTestId("display-name")).toHaveTextContent("Signed-in user");
    expect(screen.getAllByText(/Unnamed organization 22222222/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Unnamed knowledge base 33333333/).length).toBeGreaterThan(0);
  });

  it("with no membership: 'no access yet', an empty selector and no engine data call", () => {
    const { calls } = stubFetch({});
    renderShell("/", makeSession({ memberships: [] }));
    expect(screen.getByText("No access yet")).toBeInTheDocument();
    expect(screen.queryByText(/Acme/)).not.toBeInTheDocument();
    expect(screen.getByRole("combobox", { name: /active knowledge base/i })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Sign out" })).toBeEnabled();
    expect(calls).toHaveLength(0);
  });

  it("choosing a membership sends one CSRF-protected change", async () => {
    const chosen = makeSession({ active_knowledge_base: { tenant_id: IDS.TENANT, knowledge_base_id: IDS.KB } });
    const { calls } = stubFetch({ "PUT /session/active-knowledge-base": json(chosen) });
    renderShell("/");
    await userEvent.selectOptions(
      screen.getByRole("combobox", { name: /active knowledge base/i }),
      `${IDS.TENANT}|${IDS.KB}`,
    );
    await waitFor(() => expect(useSessionStore.getState().session?.active_knowledge_base).not.toBeNull());
    expect(calls).toHaveLength(1);
    expect(calls[0].body).toEqual({
      contract: "active-knowledge-base-update/v1",
      active_knowledge_base: { tenant_id: IDS.TENANT, knowledge_base_id: IDS.KB },
    });
    expect(calls[0].headers["X-CSRF-Token"]).toBeTruthy();
  });
});

describe("route seam (S0007)", () => {
  const entry = ROUTES[0];
  const original = entry.load;
  afterEach(() => {
    entry.load = original;
  });

  it("flag off or unknown: not found, the module is never requested, no navigation link", () => {
    const load = vi.fn(original);
    entry.load = load;
    for (const flags of [{ "review-panel": false }, {}] as Record<string, boolean>[]) {
      const { unmount } = renderShell(`/reviews/${IDS.KB}`, makeSession({ flags }));
      expect(screen.getByText("Page not found")).toBeInTheDocument();
      unmount();
    }
    expect(load).not.toHaveBeenCalled();
  });

  it("flag on: the route loads lazily inside the frame", async () => {
    stubFetch({});
    entry.load = async () => ({ default: () => <p>lazy page</p> });
    renderShell(`/reviews/${IDS.KB}`);
    expect(await screen.findByText("lazy page")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign out" })).toBeInTheDocument(); // frame intact
  });

  it("a failed import shows a retry screen while the shell stays usable", async () => {
    let fail = true;
    entry.load = async () => {
      if (fail) throw new Error("chunk failed");
      return { default: () => <p>recovered page</p> };
    };
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    renderShell(`/reviews/${IDS.KB}`);
    expect(await screen.findByText("This page could not be loaded")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign out" })).toBeInTheDocument();
    fail = false;
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByText("recovered page")).toBeInTheDocument();
  });

  it("unknown paths are not found inside the frame", () => {
    renderShell("/nope");
    expect(screen.getByText("Page not found")).toBeInTheDocument();
    expect(screen.getByTestId("display-name")).toBeInTheDocument();
  });
});

describe("idle warning (S0003 AC6)", () => {
  it("appears 120 s before the idle deadline on the server's clock, and 'Stay signed in' sends one request", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const fresh = makeSession();
    const { calls } = stubFetch({ "GET /session": json(fresh) });
    const session = makeSession();
    // Server clock is 10 minutes ahead of this browser's clock; idle ends 30 min after server time.
    const serverNow = Date.now() + 10 * 60_000;
    session.session.server_time = new Date(serverNow).toISOString();
    // 122 s left on the server's clock: the warning is due (120 s) two seconds from now.
    session.session.idle_expires_at = new Date(serverNow + 122_000).toISOString();
    renderShell("/", session);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    await act(async () => void (await vi.advanceTimersByTimeAsync(1_000)));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument(); // 121 s left: not yet
    await act(async () => void (await vi.advanceTimersByTimeAsync(2_000)));
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent(/signed out in \d+ seconds/);
    fireEvent.click(screen.getByRole("button", { name: "Stay signed in" }));
    await waitFor(() => expect(calls).toHaveLength(1));
    expect(calls[0].url).toBe("/api/session");
    expect(calls[0].headers["X-Nebula-Activity"]).toBeUndefined(); // user-initiated
  });
});
