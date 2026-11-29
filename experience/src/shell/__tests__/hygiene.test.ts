import { QueryClient } from "@tanstack/react-query";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiRequest } from "../api/apiClient";
import { bindQueryClient, registerResettable, useHygieneEpoch } from "../session/hygiene";
import { applySession, classifyChange, chooseKnowledgeBase } from "../session/sessionService";
import { useSessionStore } from "../session/sessionStore";
import { signOut } from "../session/signOut";
import { IDS, json, makeSession, resetShell, stubFetch } from "./support";

let client: QueryClient;
beforeEach(async () => {
  await resetShell();
  client = new QueryClient();
  bindQueryClient(client);
  useSessionStore.getState().setSession(makeSession());
  client.setQueryData(["secret"], "from the previous state");
});
afterEach(resetShell);

describe("classifyChange", () => {
  it("separates the four hygiene triggers from a no-op", () => {
    const base = makeSession();
    expect(classifyChange(null, base)).toBe("none");
    expect(classifyChange(base, makeSession())).toBe("none");
    expect(classifyChange(base, makeSession({ principal: { ...base.principal, id: "other" } }))).toBe("principal");
    expect(
      classifyChange(base, makeSession({ active_knowledge_base: { tenant_id: IDS.TENANT, knowledge_base_id: IDS.KB } })),
    ).toBe("knowledge-base");
    expect(classifyChange(base, makeSession({ grant_revision: "b".repeat(64) }))).toBe("grants");
  });
});

describe("cache hygiene runs before the new state renders (S0005 AC5)", () => {
  async function expectClean(trigger: () => Promise<void>, routes: Parameters<typeof stubFetch>[0] = {}) {
    let aborted = false;
    stubFetch({ ...routes, "GET /slow": () => new Promise(() => undefined) });
    const slow = apiRequest("/slow").catch((e: Error) => {
      aborted = e.name === "AbortError";
    });
    const reset = vi.fn();
    registerResettable(reset);
    const epoch = useHygieneEpoch.getState().epoch;
    await trigger();
    await slow;
    expect(aborted).toBe(true); // in-flight request aborted
    expect(client.getQueryData(["secret"])).toBeUndefined(); // cache empty
    expect(reset).toHaveBeenCalled(); // resource stores reset
    expect(useHygieneEpoch.getState().epoch).toBe(epoch + 1); // route content remounted
  }

  it("on a principal change", async () => {
    await expectClean(async () => {
      const next = makeSession();
      next.principal = { ...next.principal, id: "99999999-9999-4999-8999-999999999999" };
      await applySession(next);
      expect(useSessionStore.getState().session?.principal.id).toBe(next.principal.id);
    });
  });

  it("on a grant-revision change", async () => {
    await expectClean(async () => void (await applySession(makeSession({ grant_revision: "c".repeat(64) }))));
  });

  it("on an active knowledge-base change", async () => {
    const chosen = makeSession({ active_knowledge_base: { tenant_id: IDS.TENANT, knowledge_base_id: IDS.KB } });
    await expectClean(
      async () => {
        await chooseKnowledgeBase({ tenant_id: IDS.TENANT, knowledge_base_id: IDS.KB });
      },
      { "PUT /session/active-knowledge-base": json(chosen) },
    );
  });

  it("on sign-out", async () => {
    await expectClean(
      async () => {
        const assign = vi.fn();
        await signOut(vi.fn(), assign);
        expect(assign).toHaveBeenCalledWith("https://idp.test/end?client_id=brain");
        expect(useSessionStore.getState().session).toBeNull();
      },
      {
        "POST /auth/logout": json({
          contract: "logout-result/v1",
          signed_out: true,
          revocation: { status: "succeeded" },
          end_session: { status: "pending", url: "https://idp.test/end?client_id=brain" },
        }),
      },
    );
  });
});

describe("sign-out", () => {
  it("remembers only the outcome and never a token or identifier", async () => {
    stubFetch({
      "POST /auth/logout": json({
        contract: "logout-result/v1",
        signed_out: true,
        revocation: { status: "failed", reason: "idp_unreachable" },
        end_session: { status: "pending", url: "https://idp.test/end?client_id=brain" },
      }),
    });
    await signOut(vi.fn(), vi.fn());
    const stored = JSON.parse(sessionStorage.getItem("nebula.signout")!);
    expect(Object.keys(stored).sort()).toEqual(["end_session", "revocation", "started_at"]);
    expect(stored).toMatchObject({ revocation: "failed", end_session: "pending" });
    expect(sessionStorage.length).toBe(1);
    expect(localStorage.length).toBe(0);
    sessionStorage.clear();
  });

  it("goes to the signed-out page when the identity provider has no end-session endpoint", async () => {
    stubFetch({
      "POST /auth/logout": json({
        contract: "logout-result/v1",
        signed_out: true,
        revocation: { status: "not_attempted", reason: "no_live_tokens" },
        end_session: { status: "failed", reason: "no_endpoint" },
      }),
    });
    const navigate = vi.fn();
    await signOut(navigate, vi.fn());
    expect(navigate).toHaveBeenCalledWith("/signed-out");
    sessionStorage.clear();
  });
});
