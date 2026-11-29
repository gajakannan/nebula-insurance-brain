import { lazy, Suspense } from "react";
import { Outlet } from "react-router";
import { useTranslation } from "react-i18next";
import { useHygieneEpoch } from "../session/hygiene";
import { SessionController } from "../session/SessionController";
import { Header } from "./Header";
import { IdleWarning } from "./IdleWarning";
import { useBlockedQueue } from "../session/blockedQueue";

const SessionExpiredDialog = lazy(() => import("./SessionExpiredDialog"));

/** The signed-in frame: header on every shell route, route content below it. Content is keyed
 * by the hygiene epoch, so a cache reset remounts it with nothing from the previous state. */
export function Frame() {
  const { t } = useTranslation();
  const epoch = useHygieneEpoch((s) => s.epoch);
  const expiryOpen = useBlockedQueue((s) => s.phase !== "closed");
  return (
    <>
      <a href="#main" className="sr-only focus:not-sr-only">
        {t("app.skip")}
      </a>
      <SessionController />
      <Header />
      <main id="main" className="mx-auto max-w-5xl p-4" key={epoch}>
        <Outlet />
      </main>
      <IdleWarning />
      {expiryOpen && (
        <Suspense fallback={null}>
          <SessionExpiredDialog />
        </Suspense>
      )}
    </>
  );
}
