import { useTranslation } from "react-i18next";
import { useSessionStore } from "../session/sessionStore";
import { displayName } from "../format";

/** Home: who is signed in, the session state, and the knowledge bases the person belongs to. A
 * person with none sees "no access yet" and the shell calls no engine data route. */
export function Home() {
  const { t } = useTranslation();
  const session = useSessionStore((s) => s.session);
  if (!session) return null;
  const name = session.principal.display_name ?? t("header.anonymous");
  const active = session.active_knowledge_base;
  const absolute = new Date(session.session.absolute_expires_at).toLocaleTimeString();

  return (
    <section>
      <h1 className="text-2xl font-bold">{t("home.title")}</h1>
      <p className="mt-2" data-testid="home-name">{name}</p>
      <h2 className="mt-6 text-lg font-semibold">{t("home.sessionState")}</h2>
      <p className="text-text-muted">{t("home.sessionActive", { absolute })}</p>
      {session.memberships.length === 0 ? (
        <div className="mt-6 rounded border border-border p-4" role="status">
          <h2 className="text-lg font-semibold">{t("home.noAccessTitle")}</h2>
          <p className="mt-1 text-text-muted">{t("home.noAccess")}</p>
        </div>
      ) : (
        <>
          <h2 className="mt-6 text-lg font-semibold">{t("home.memberships")}</h2>
          <ul className="mt-2 space-y-2">
            {session.memberships.map((m) => {
              const isActive =
                active?.tenant_id === m.tenant_id && active.knowledge_base_id === m.knowledge_base_id;
              return (
                <li
                  key={`${m.tenant_id}|${m.knowledge_base_id}`}
                  className="rounded border border-border p-3"
                  aria-current={isActive ? "true" : undefined}
                >
                  {t("home.membershipRow", {
                    tenant: displayName(m.tenant_name, "tenant", m.tenant_id, t),
                    knowledgeBase: displayName(m.knowledge_base_name, "knowledgeBase", m.knowledge_base_id, t),
                    role: m.role,
                  })}
                  {isActive && (
                    <span className="ml-2 rounded bg-accent px-2 py-0.5 text-sm text-accent-text">
                      {t("home.active")}
                    </span>
                  )}
                </li>
              );
            })}
          </ul>
        </>
      )}
    </section>
  );
}
