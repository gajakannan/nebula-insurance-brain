import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "../../ui/Button";
import { loginUrl } from "../session/reauth";
import {
  clearSignedOutRecord,
  isStalePending,
  readSignedOutRecord,
  type SignedOutRecord,
} from "../session/signedOutRecord";
import { StatusPage } from "./StatusPage";

export function SignInFailed() {
  const { t } = useTranslation();
  return (
    <StatusPage title={t("pages.signInFailedTitle")} message={t("pages.signInFailed")} homeLink={false}>
      <SignInLink />
    </StatusPage>
  );
}

export function SignInUnavailable() {
  const { t } = useTranslation();
  return (
    <StatusPage
      title={t("pages.signInUnavailableTitle")}
      message={t("pages.signInUnavailable")}
      homeLink={false}
    >
      <SignInLink />
    </StatusPage>
  );
}

export function TooManyAttempts() {
  const { t } = useTranslation();
  return <StatusPage title={t("pages.tooManyTitle")} message={t("pages.tooMany")} homeLink={false} />;
}

export function NotFound() {
  const { t } = useTranslation();
  return <StatusPage title={t("pages.notFoundTitle")} message={t("pages.notFound")} />;
}

export function SignInLink({ prompt = false }: { prompt?: boolean }) {
  const { t } = useTranslation();
  const href = prompt ? loginUrl({ prompt: "login" }) : loginUrl({});
  return (
    <p className="mt-6">
      <a href={href} className="inline-flex min-h-11 items-center rounded bg-accent px-4 text-accent-text">
        {t("pages.signIn")}
      </a>
    </p>
  );
}

/** What the person is told after signing out (S0005 AC3, AC7): the confirmation line appears
 * only when the identity provider's return was observed (`?end_session=completed`). */
export function SignedOut() {
  const { t } = useTranslation();
  const [record] = useState<SignedOutRecord | null>(() => readSignedOutRecord());
  const outcome = new URLSearchParams(window.location.search).get("end_session");

  useEffect(() => {
    clearSignedOutRecord();
  }, []);

  const confirmed = outcome === "completed";
  const unconfirmed =
    !confirmed &&
    (outcome === "failed" ||
      outcome === "unconfirmed" ||
      (record !== null && (record.end_session === "failed" || isStalePending(record))));
  return (
    <StatusPage title={t("pages.signedOutTitle")} homeLink={false}>
      {confirmed && <p className="mt-3">{t("pages.signedOutIdp")}</p>}
      {unconfirmed && (
        <p role="alert" className="mt-3 rounded bg-warning-surface p-3 text-warning-text">
          {t("pages.signedOutIdpWarning")}
        </p>
      )}
      {record?.revocation === "failed" && (
        <p role="alert" className="mt-3 rounded bg-warning-surface p-3 text-warning-text">
          {t("pages.revocationWarning")}
        </p>
      )}
      <SignInLink prompt />
    </StatusPage>
  );
}

export function RouteLoadError({ onRetry }: { onRetry: () => void }) {
  const { t } = useTranslation();
  return (
    <div role="alert">
      <h1 className="text-2xl font-bold">{t("pages.routeLoadErrorTitle")}</h1>
      <p className="mt-3 text-text-muted">{t("pages.routeLoadError")}</p>
      <Button className="mt-4" onClick={onRetry}>
        {t("session.retry")}
      </Button>
    </div>
  );
}
