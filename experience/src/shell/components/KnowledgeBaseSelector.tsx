import { useState } from "react";
import { useTranslation } from "react-i18next";
import { chooseKnowledgeBase } from "../session/sessionService";
import { useSessionStore } from "../session/sessionStore";
import { displayName } from "../format";

const NONE = "";

/** The active knowledge base narrows what the shell asks for; it never grants access. */
export function KnowledgeBaseSelector() {
  const { t } = useTranslation();
  const session = useSessionStore((s) => s.session);
  const [failed, setFailed] = useState(false);
  if (!session) return null;
  const active = session.active_knowledge_base;
  const value = active ? `${active.tenant_id}|${active.knowledge_base_id}` : NONE;

  return (
    <label className="flex flex-col text-sm">
      <span className="font-semibold">{t("header.knowledgeBase")}</span>
      <select
        className="min-h-11 rounded border border-border bg-surface px-2"
        value={value}
        disabled={session.memberships.length === 0}
        onChange={(event) => {
          const [tenant_id, knowledge_base_id] = event.target.value.split("|");
          setFailed(false);
          chooseKnowledgeBase(
            event.target.value === NONE ? null : { tenant_id, knowledge_base_id },
          ).catch(() => setFailed(true));
        }}
      >
        <option value={NONE}>{t("header.noKnowledgeBase")}</option>
        {session.memberships.map((m) => (
          <option
            key={`${m.tenant_id}|${m.knowledge_base_id}`}
            value={`${m.tenant_id}|${m.knowledge_base_id}`}
          >
            {displayName(m.tenant_name, "tenant", m.tenant_id, t)} —{" "}
            {displayName(m.knowledge_base_name, "knowledgeBase", m.knowledge_base_id, t)}
          </option>
        ))}
      </select>
      {failed && (
        <span role="alert" className="text-danger">
          {t("session.csrfRefused")}
        </span>
      )}
    </label>
  );
}
