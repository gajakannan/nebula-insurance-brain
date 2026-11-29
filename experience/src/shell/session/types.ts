export interface KnowledgeBaseRef {
  tenant_id: string;
  knowledge_base_id: string;
}

export interface Membership extends KnowledgeBaseRef {
  tenant_name: string | null;
  knowledge_base_name: string | null;
  role: string;
}

/** `browser-session/v1` (generated contract). It never carries an OIDC token. */
export interface BrowserSession {
  contract: "browser-session/v1";
  principal: { id: string; display_name: string | null; kind: "USER"; issuer: string };
  session: {
    idle_expires_at: string;
    absolute_expires_at: string;
    idle_warning_seconds: number;
    server_time: string;
  };
  csrf_token: string;
  memberships: Membership[];
  grant_revision: string;
  active_knowledge_base: KnowledgeBaseRef | null;
  flags: Record<string, boolean>;
}

export interface LogoutResult {
  contract: "logout-result/v1";
  signed_out: true;
  revocation: { status: "succeeded" | "failed" | "not_attempted"; reason?: string };
  end_session: { status: "pending" | "failed"; url?: string; reason?: string };
}
