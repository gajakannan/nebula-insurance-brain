import type { ReactNode } from "react";
import { Link } from "react-router";
import { useTranslation } from "react-i18next";

/** The one status/error layout (desktop and narrow, PRD): a heading, one short message,
 * optional extra content and the way out. */
export function StatusPage({
  title,
  message,
  children,
  homeLink = true,
}: {
  title: string;
  message?: string;
  children?: ReactNode;
  homeLink?: boolean;
}) {
  const { t } = useTranslation();
  return (
    <main id="main" className="mx-auto max-w-xl p-6">
      <h1 className="text-2xl font-bold">{title}</h1>
      {message && <p className="mt-3 text-text-muted">{message}</p>}
      {children}
      {homeLink && (
        <p className="mt-6">
          <Link to="/" className="underline">
            {t("pages.home")}
          </Link>
        </p>
      )}
    </main>
  );
}
