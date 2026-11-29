import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { RouterProvider } from "react-router";
import { Button } from "../ui/Button";
import { bindQueryClient } from "./session/hygiene";
import { loginUrl } from "./session/reauth";
import { loadSession } from "./session/sessionService";
import { useSessionStore } from "./session/sessionStore";
import { isStalePending, readSignedOutRecord } from "./session/signedOutRecord";
import { buildRouter, PUBLIC_PATHS } from "./router";
import { StatusPage } from "./pages/StatusPage";

/** Removes a `token` query parameter before anything else runs; its value is never read,
 * stored or sent (S0007: the old proof-scope entry point is gone). */
export function stripTokenParam(): void {
  const url = new URL(window.location.href);
  if (!url.searchParams.has("token")) return;
  url.searchParams.delete("token");
  window.history.replaceState(null, "", `${url.pathname}${url.search}${url.hash}`);
}

/** A `pending` sign-out record older than two minutes on any shell load means the browser never
 * came back from the identity provider: land on the signed-out page, which shows the warning. */
export function redirectStaleSignOut(): void {
  const record = readSignedOutRecord();
  if (record && isStalePending(record) && !PUBLIC_PATHS.has(window.location.pathname)) {
    window.history.replaceState(null, "", "/signed-out");
  }
}

export function App() {
  const { t } = useTranslation();
  const queryClient = useMemo(() => {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    bindQueryClient(client);
    return client;
  }, []);
  const router = useMemo(() => {
    redirectStaleSignOut(); // before the router reads the location
    return buildRouter();
  }, []);
  const status = useSessionStore((s) => s.status);
  const [attempt, setAttempt] = useState(0);
  const isPublic = PUBLIC_PATHS.has(window.location.pathname);

  useEffect(() => {
    if (isPublic) return;
    void loadSession().then((outcome) => {
      if (outcome === "unauthenticated") {
        window.location.assign(loginUrl({ return_to: window.location.pathname }));
      }
    });
  }, [attempt, isPublic]);

  if (!isPublic && status === "loading") {
    return <p role="status" className="p-6">{t("app.loading")}</p>;
  }
  if (!isPublic && status === "error") {
    return (
      <StatusPage title={t("session.loadFailedTitle")} message={t("session.loadFailed")} homeLink={false}>
        <Button className="mt-4" onClick={() => setAttempt((n) => n + 1)}>
          {t("session.retry")}
        </Button>
      </StatusPage>
    );
  }
  return (
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  );
}
