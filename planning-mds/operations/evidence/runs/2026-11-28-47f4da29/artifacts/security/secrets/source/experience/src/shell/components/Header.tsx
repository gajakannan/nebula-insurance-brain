import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router";
import { Button } from "../../ui/Button";
import { signOut } from "../session/signOut";
import { useSessionStore } from "../session/sessionStore";
import { KnowledgeBaseSelector } from "./KnowledgeBaseSelector";
import { navigationEntries } from "../routes/registry";

export function Header() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const session = useSessionStore((s) => s.session);
  const [busy, setBusy] = useState(false);
  if (!session) return null;
  const name = session.principal.display_name ?? t("header.anonymous");
  const links = navigationEntries(session.flags);

  return (
    <header className="flex flex-wrap items-end gap-4 border-b border-border bg-surface-muted p-4">
      <Link to="/" className="text-xl font-bold">
        {t("app.name")}
      </Link>
      <nav aria-label={t("header.navigation")} className="flex gap-3">
        {links.map((entry) => (
          <Link key={entry.path} to={entry.path} className="underline">
            {t(entry.navLabelKey!)}
          </Link>
        ))}
      </nav>
      <div className="ml-auto flex flex-wrap items-end gap-4">
        <span data-testid="display-name">{t("header.signedInAs", { name })}</span>
        <KnowledgeBaseSelector />
        <Button
          variant="secondary"
          disabled={busy}
          onClick={() => {
            setBusy(true);
            signOut((path) => void navigate(path)).finally(() => setBusy(false));
          }}
        >
          {busy ? t("header.signingOut") : t("header.signOut")}
        </Button>
      </div>
    </header>
  );
}
