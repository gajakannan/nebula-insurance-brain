import { useEffect } from "react";
import { useNavigate } from "react-router";
import { UnauthenticatedError } from "../api/apiClient";
import { listen } from "./channel";
import { refreshSession } from "./sessionService";
import { reauthPending, setHomeNavigator } from "./reauth";
import { useSessionStore } from "./sessionStore";

/** Keeps every open tab honest (S0005 AC6, PM assumption A8): a background session read every
 * 30 seconds while the page is visible and on focus, plus same-origin tab messages. The poll
 * carries `X-Nebula-Activity: background`, so it never keeps an idle session alive. */
export const POLL_INTERVAL_MS = 30_000;

export function SessionController() {
  const navigate = useNavigate();

  useEffect(() => {
    setHomeNavigator(() => void navigate("/"));
    const poll = () => {
      if (document.visibilityState !== "visible") return;
      if (useSessionStore.getState().status !== "ready" || reauthPending()) return;
      refreshSession({ background: true }).catch((error: unknown) => {
        if (error instanceof UnauthenticatedError) void navigate("/signed-out");
      });
    };
    const timer = setInterval(poll, POLL_INTERVAL_MS);
    window.addEventListener("focus", poll);
    document.addEventListener("visibilitychange", poll);
    const stop = listen((message) => {
      if (message.type === "signed-out") {
        useSessionStore.getState().clear("signed-out");
        void navigate("/signed-out");
      } else if (message.type === "principal-changed") {
        void refreshSession({ background: true }).catch(() => undefined);
      }
    });
    return () => {
      clearInterval(timer);
      window.removeEventListener("focus", poll);
      document.removeEventListener("visibilitychange", poll);
      stop();
    };
  }, [navigate]);

  return null;
}
