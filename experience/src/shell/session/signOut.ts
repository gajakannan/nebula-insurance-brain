import { ApiError, apiRequest } from "../api/apiClient";
import { postMessageToTabs } from "./channel";
import { parseLogoutResult } from "./contracts";
import { discardQueue } from "./blockedQueue";
import { resetHygiene } from "./hygiene";
import { useSessionStore } from "./sessionStore";
import { writeSignedOutRecord } from "./signedOutRecord";

/** Sign-out (S0005): the server revokes upstream, ends the session and clears the cookie; the
 * shell empties everything it holds, remembers only the outcome, then follows the identity
 * provider's end-session URL (`pending`) or lands on the signed-out page. */
export async function signOut(navigate: (path: string) => void, assign = window.location.assign.bind(window.location)): Promise<void> {
  let revocation: "succeeded" | "failed" | "not_attempted" = "not_attempted";
  let endSession: { status: "pending" | "failed"; url?: string } = { status: "failed" };
  try {
    const body = await apiRequest<unknown>("/auth/logout", { method: "POST", label: "Sign out" });
    const result = parseLogoutResult(body);
    if (result) {
      revocation = result.revocation.status;
      endSession = result.end_session;
    }
  } catch (error) {
    // The session is already gone (expired, or ended in another tab): the cookie is useless
    // either way, so finish locally. Any other failure is surfaced to the caller.
    if (!(error instanceof ApiError) || error.status >= 500) throw error;
  }
  discardQueue(new ApiError(401, "signed_out", "signed out"));
  await resetHygiene();
  useSessionStore.getState().clear("signed-out");
  postMessageToTabs({ type: "signed-out" });
  writeSignedOutRecord({
    revocation,
    end_session: endSession.status === "pending" ? "pending" : "failed",
    started_at: Date.now(),
  });
  if (endSession.status === "pending" && endSession.url) assign(endSession.url);
  else navigate("/signed-out");
}
