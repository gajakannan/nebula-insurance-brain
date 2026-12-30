-- F0018 guard functions (database-boundaries.md, "Function contracts").
-- Statements are separated by "--;;" lines. Owners, grants and policies are set by
-- 0022_f0018_runtime_isolation.py. Every function is SECURITY DEFINER with a fixed path,
-- qualifies every relation and contains no dynamic SQL.
CREATE SCHEMA brain_guard
--;;
CREATE UNLOGGED TABLE brain_guard.scope_ticket (
    token_sha256 bytea PRIMARY KEY CHECK (length(token_sha256) = 32),
    data_role name NOT NULL,
    backend_pid integer NOT NULL,
    xid xid8 NOT NULL,
    started_at timestamptz NOT NULL,
    principal_id uuid NOT NULL,
    acting_principal_id uuid NOT NULL,
    delegation_id uuid,
    tenant_id uuid,
    knowledge_base_id uuid,
    authority_revision integer NOT NULL,
    denial_cause text CHECK (denial_cause IN ('resource_unknown', 'not_a_member',
        'membership_expired', 'delegation_inactive', 'no_capability')),
    bind_deadline timestamptz NOT NULL,
    consumed_at timestamptz,
    CHECK ((tenant_id IS NULL) = (knowledge_base_id IS NULL)),
    -- The data role is part of the key, so an issuer can only collide with itself.
    UNIQUE (data_role, backend_pid, xid)
)
--;;
CREATE UNLOGGED TABLE brain_guard.runtime_transaction_context (
    backend_pid integer PRIMARY KEY,
    xid xid8 NOT NULL,
    started_at timestamptz NOT NULL,
    data_role name NOT NULL,
    principal_id uuid NOT NULL,
    acting_principal_id uuid NOT NULL,
    delegation_id uuid,
    tenant_id uuid,
    knowledge_base_id uuid,
    denial_cause text,
    capability_action text,
    capability_target uuid,
    CHECK ((tenant_id IS NULL) = (knowledge_base_id IS NULL))
)
--;;
CREATE TABLE brain_guard.dispatch_cursor (
    principal_id uuid NOT NULL,
    consumer text NOT NULL,
    tenant_id uuid NOT NULL,
    knowledge_base_id uuid NOT NULL,
    last_dispatched_at timestamptz,
    PRIMARY KEY (principal_id, consumer, knowledge_base_id)
)
--;;
CREATE TABLE brain_guard.issuer_principal (
    id uuid PRIMARY KEY,
    issuer_login text NOT NULL
        CHECK (issuer_login IN ('brain_worker_issuer', 'brain_ontology_issuer')),
    principal_id uuid NOT NULL REFERENCES public.principal(id),
    asserted_operator text NOT NULL CHECK (length(asserted_operator) BETWEEN 1 AND 256),
    approval_ref text NOT NULL CHECK (length(approval_ref) BETWEEN 1 AND 256),
    bound_at timestamptz NOT NULL,
    unbound_at timestamptz
)
--;;
CREATE UNIQUE INDEX uq_issuer_principal_active ON brain_guard.issuer_principal
    (issuer_login, principal_id) WHERE unbound_at IS NULL
--;;
CREATE TABLE brain_guard.audit_event_kind (
    data_role name NOT NULL,
    event_type text NOT NULL,
    PRIMARY KEY (data_role, event_type)
)
--;;
-- Context readers. A row counts only for this backend, transaction, start and login.
CREATE FUNCTION brain_guard.bound_context()
RETURNS brain_guard.runtime_transaction_context
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_row brain_guard.runtime_transaction_context%ROWTYPE;
BEGIN
    SELECT * INTO v_row FROM brain_guard.runtime_transaction_context c
     WHERE c.backend_pid = pg_backend_pid() AND c.xid = pg_current_xact_id_if_assigned()
       AND c.started_at = transaction_timestamp() AND c.data_role = session_user;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'brain_scope_missing' USING ERRCODE = 'BR001';
    END IF;
    RETURN v_row;
END
$$
--;;
CREATE FUNCTION brain_guard.scoped_context()
RETURNS brain_guard.runtime_transaction_context
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_row brain_guard.runtime_transaction_context%ROWTYPE;
BEGIN
    v_row := brain_guard.bound_context();
    IF v_row.tenant_id IS NULL THEN
        RAISE EXCEPTION 'brain_scope_missing' USING ERRCODE = 'BR001';
    END IF;
    RETURN v_row;
END
$$
--;;
CREATE FUNCTION brain_guard.current_tenant() RETURNS uuid
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN (brain_guard.scoped_context()).tenant_id;
END
$$
--;;
CREATE FUNCTION brain_guard.current_knowledge_base() RETURNS uuid
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN (brain_guard.scoped_context()).knowledge_base_id;
END
$$
--;;
CREATE FUNCTION brain_guard.current_actor() RETURNS uuid
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN (brain_guard.bound_context()).acting_principal_id;
END
$$
--;;
CREATE FUNCTION brain_guard.current_executor() RETURNS uuid
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN (brain_guard.bound_context()).principal_id;
END
$$
--;;
CREATE FUNCTION brain_guard.current_action() RETURNS text
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN (brain_guard.bound_context()).capability_action;
END
$$
--;;
-- Whether the capability locked in this transaction covers one target.
CREATE FUNCTION brain_guard.target_allows(p_target uuid) RETURNS boolean
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_context brain_guard.runtime_transaction_context%ROWTYPE;
BEGIN
    v_context := brain_guard.bound_context();
    RETURN v_context.capability_action IS NOT NULL
       AND (v_context.capability_target IS NULL
            OR v_context.capability_target IS NOT DISTINCT FROM p_target);
END
$$
--;;
-- NULL when the acting principal may be scoped to the KB now; otherwise a cause code,
-- or 'inactive' when a principal is not active (its own decision reason records that).
CREATE FUNCTION brain_guard.scope_refusal(p_role name, p_principal uuid, p_acting uuid,
    p_delegation uuid, p_tenant uuid, p_kb uuid) RETURNS text
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_now timestamptz := clock_timestamp();
BEGIN
    IF (SELECT count(*) FROM public.principal p
         WHERE p.id IN (p_principal, p_acting) AND p.status = 'active')
       <> (CASE WHEN p_principal = p_acting THEN 1 ELSE 2 END) THEN
        RETURN 'inactive';
    END IF;
    IF p_role = 'brain_operator' THEN
        IF EXISTS (SELECT 1 FROM public.operator_capability c
                    WHERE c.principal_id = p_principal AND c.tenant_id = p_tenant
                      AND c.knowledge_base_id = p_kb AND c.action <> 'execute_canonical_commit'
                      AND c.revoked_at IS NULL AND c.expires_at > v_now) THEN
            RETURN NULL;
        END IF;
        RETURN 'no_capability';
    END IF;
    IF p_delegation IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM public.delegation d
         WHERE d.id = p_delegation AND d.executor_principal_id = p_principal
           AND d.acting_principal_id = p_acting AND d.revoked_at IS NULL
           AND d.not_before <= v_now AND d.expires_at > v_now
           AND EXISTS (SELECT 1 FROM jsonb_array_elements(d.ceilings) c
                        WHERE c#>>'{scope,knowledge_base_id}' = p_kb::text
                          AND c#>>'{scope,tenant_id}' = p_tenant::text)) THEN
        RETURN 'delegation_inactive';
    END IF;
    IF EXISTS (SELECT 1 FROM public.membership m
                WHERE m.principal_id = p_acting AND m.tenant_id = p_tenant
                  AND m.knowledge_base_id = p_kb AND m.revoked_at IS NULL
                  AND m.valid_from <= v_now
                  AND (m.expires_at IS NULL OR m.expires_at > v_now)) THEN
        RETURN NULL;
    END IF;
    IF EXISTS (SELECT 1 FROM public.membership m
                WHERE m.principal_id = p_acting AND m.tenant_id = p_tenant
                  AND m.knowledge_base_id = p_kb) THEN
        RETURN 'membership_expired';
    END IF;
    RETURN 'not_a_member';
END
$$
--;;
-- The data role follows from the issuer login. Raises for any other login.
CREATE FUNCTION brain_guard.issuer_data_role(p_principal uuid) RETURNS name
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_role name := CASE session_user
        WHEN 'brain_app_issuer' THEN 'brain_app' WHEN 'brain_worker_issuer' THEN 'brain_worker'
        WHEN 'brain_operator_issuer' THEN 'brain_operator'
        WHEN 'brain_ontology_issuer' THEN 'brain_ontology' END;
BEGIN
    IF v_role IS NULL THEN
        RAISE EXCEPTION 'brain_issuer_unknown' USING ERRCODE = 'BR002';
    END IF;
    IF v_role IN ('brain_worker', 'brain_ontology') AND NOT EXISTS (
        SELECT 1 FROM brain_guard.issuer_principal b
         WHERE b.issuer_login = session_user AND b.principal_id = p_principal
           AND b.unbound_at IS NULL) THEN
        RAISE EXCEPTION 'brain_principal_not_bound' USING ERRCODE = 'BR002';
    END IF;
    RETURN v_role;
END
$$
--;;
CREATE FUNCTION brain_guard.issue_scope(p_principal uuid, p_delegation uuid, p_type text,
    p_resource uuid, p_tenant uuid, p_kb uuid, p_pid integer, p_xid xid8, p_started timestamptz)
RETURNS bytea
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_role name := brain_guard.issuer_data_role(p_principal);
    v_token bytea := sha256(uuid_send(gen_random_uuid()) || uuid_send(gen_random_uuid())
                            || uuid_send(gen_random_uuid()));
    v_acting uuid := p_principal;
    v_delegation uuid;
    v_tenant uuid;
    v_kb uuid;
    v_revision integer;
    v_cause text;
BEGIN
    IF p_delegation IS NOT NULL THEN
        SELECT d.acting_principal_id, d.id INTO v_acting, v_delegation
          FROM public.delegation d
         WHERE d.id = p_delegation AND d.executor_principal_id = p_principal;
        v_acting := coalesce(v_acting, p_principal);
    END IF;
    SELECT a.revision INTO v_revision FROM public.principal_authority a
     WHERE a.principal_id = v_acting;
    IF v_revision IS NULL THEN
        RAISE EXCEPTION 'brain_principal_unknown' USING ERRCODE = 'BR002';
    END IF;
    IF p_type = 'document_package' THEN
        -- A package has no access record of its own; its members decide (ADR-0085 D6).
        SELECT d.tenant_id, d.knowledge_base_id INTO v_tenant, v_kb
          FROM public.document_package d WHERE d.id = p_resource;
    ELSIF p_resource IS NOT NULL THEN
        SELECT r.tenant_id, r.knowledge_base_id INTO v_tenant, v_kb
          FROM public.resource_access r
         WHERE r.resource_type = p_type AND r.resource_id = p_resource;
    ELSE
        SELECT k.tenant_id, k.id INTO v_tenant, v_kb FROM public.knowledge_base k
         WHERE k.id = p_kb AND k.tenant_id = p_tenant;
    END IF;
    IF v_kb IS NULL THEN
        v_cause := 'resource_unknown';
    ELSE
        v_cause := brain_guard.scope_refusal(v_role, p_principal, v_acting, v_delegation,
                                             v_tenant, v_kb);
        IF v_cause IS NOT NULL THEN
            v_tenant := NULL;
            v_kb := NULL;
        END IF;
    END IF;
    DELETE FROM brain_guard.scope_ticket t WHERE t.token_sha256 IN (
        SELECT o.token_sha256 FROM brain_guard.scope_ticket o
         WHERE o.xid < pg_snapshot_xmin(pg_current_snapshot())
           AND o.bind_deadline < clock_timestamp()
         LIMIT 100 FOR UPDATE SKIP LOCKED);
    INSERT INTO brain_guard.scope_ticket (token_sha256, data_role, backend_pid, xid, started_at,
        principal_id, acting_principal_id, delegation_id, tenant_id, knowledge_base_id,
        authority_revision, denial_cause, bind_deadline)
    VALUES (sha256(v_token), v_role, p_pid, p_xid, p_started, p_principal, v_acting, v_delegation,
        v_tenant, v_kb, v_revision, nullif(v_cause, 'inactive'),
        clock_timestamp() + interval '30 seconds');
    RETURN v_token;
END
$$
--;;
CREATE FUNCTION brain_guard.bind_scope(p_token bytea) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_ticket brain_guard.scope_ticket%ROWTYPE;
    v_cause text;
BEGIN
    UPDATE brain_guard.scope_ticket t SET consumed_at = clock_timestamp()
     WHERE t.token_sha256 = sha256(p_token) AND t.data_role = session_user
       AND t.backend_pid = pg_backend_pid() AND t.xid = pg_current_xact_id()
       AND t.started_at = transaction_timestamp() AND t.consumed_at IS NULL
       AND t.bind_deadline > clock_timestamp()
    RETURNING * INTO v_ticket;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'brain_ticket_invalid' USING ERRCODE = 'BR002';
    END IF;
    IF EXISTS (SELECT 1 FROM brain_guard.runtime_transaction_context c
                WHERE c.backend_pid = pg_backend_pid() AND c.xid = pg_current_xact_id()
                  AND c.started_at = transaction_timestamp()) THEN
        RAISE EXCEPTION 'brain_scope_bound' USING ERRCODE = 'BR002';
    END IF;
    -- Held until the transaction ends: a grant change waits for this work, and work that
    -- starts after a grant change sees it.
    PERFORM 1 FROM public.principal_authority a
      WHERE a.principal_id IN (v_ticket.principal_id, v_ticket.acting_principal_id)
      ORDER BY a.principal_id FOR SHARE;
    v_cause := v_ticket.denial_cause;
    IF v_ticket.knowledge_base_id IS NOT NULL THEN
        v_cause := brain_guard.scope_refusal(session_user, v_ticket.principal_id,
            v_ticket.acting_principal_id, v_ticket.delegation_id, v_ticket.tenant_id,
            v_ticket.knowledge_base_id);
        IF v_cause IS NOT NULL THEN
            v_ticket.tenant_id := NULL;
            v_ticket.knowledge_base_id := NULL;
        END IF;
    END IF;
    INSERT INTO brain_guard.runtime_transaction_context AS c (backend_pid, xid, started_at,
        data_role, principal_id, acting_principal_id, delegation_id, tenant_id,
        knowledge_base_id, denial_cause, capability_action, capability_target)
    VALUES (pg_backend_pid(), pg_current_xact_id(), transaction_timestamp(), session_user,
        v_ticket.principal_id, v_ticket.acting_principal_id, v_ticket.delegation_id,
        v_ticket.tenant_id, v_ticket.knowledge_base_id, nullif(v_cause, 'inactive'), NULL, NULL)
    ON CONFLICT (backend_pid) DO UPDATE SET xid = excluded.xid, started_at = excluded.started_at,
        data_role = excluded.data_role, principal_id = excluded.principal_id,
        acting_principal_id = excluded.acting_principal_id,
        delegation_id = excluded.delegation_id, tenant_id = excluded.tenant_id,
        knowledge_base_id = excluded.knowledge_base_id, denial_cause = excluded.denial_cause,
        capability_action = NULL, capability_target = NULL;
END
$$
--;;
-- Identity.
CREATE FUNCTION brain_guard.find_identity(p_issuer text, p_subject text)
RETURNS TABLE (id uuid, kind text, issuer text, subject text, status text)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN QUERY SELECT p.id, p.kind::text, p.issuer::text, p.subject::text, p.status::text
      FROM public.external_identity e JOIN public.principal p ON p.id = e.principal_id
     WHERE e.issuer = p_issuer AND e.subject = p_subject
       AND (session_user NOT IN ('brain_worker_issuer', 'brain_ontology_issuer')
            OR EXISTS (SELECT 1 FROM brain_guard.issuer_principal b
                        WHERE b.issuer_login = session_user AND b.principal_id = p.id
                          AND b.unbound_at IS NULL));
END
$$
--;;
-- One operational audit row, in the shape of tenancy.record_operational_event.
CREATE FUNCTION brain_guard.write_operational_event(p_type text, p_actor uuid,
    p_resource_type text, p_resource uuid, p_at timestamptz, p_before integer, p_after integer,
    p_approval text, p_digest text, p_affected uuid[]) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_id uuid := gen_random_uuid();
BEGIN
    INSERT INTO public.audit_event (id, occurred_at, actor_principal_id, delegate_principal_id,
        resource_type, resource_id, action, decision, reason_code, policy_hash, grant_revision,
        trace_id, event_type, operation_outcome, payload)
    VALUES (v_id, p_at AT TIME ZONE 'UTC', p_actor, NULL, p_resource_type, p_resource, p_type,
        true, 'applied', 'n/a', greatest(p_after, 1), v_id::text, p_type, 'succeeded',
        jsonb_build_object('event_id', v_id, 'event_type', p_type, 'occurred_at', p_at,
            'operational_actor', p_actor, 'before_revision', p_before,
            'after_revision', p_after, 'approval_ref', p_approval, 'input_digest', p_digest,
            'affected_ids', (SELECT jsonb_agg(DISTINCT x::text ORDER BY x::text)
                               FROM unnest(p_affected || p_resource) x),
            'description', format('%s for %s/%s by %s', p_type, p_resource_type, p_resource,
                                  p_actor))
        || CASE WHEN abs(extract(epoch FROM clock_timestamp() - p_at)) > 300
                THEN jsonb_build_object('database_time', clock_timestamp()) ELSE '{}' END);
END
$$
--;;
CREATE FUNCTION brain_guard.resolve_identity(p_issuer text, p_subject text, p_kind text,
    p_at timestamptz)
RETURNS TABLE (id uuid, kind text, issuer text, subject text, status text)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_id uuid := gen_random_uuid();
BEGIN
    IF NOT EXISTS (SELECT 1 FROM public.external_identity e
                    WHERE e.issuer = p_issuer AND e.subject = p_subject) THEN
        BEGIN
            INSERT INTO public.principal (id, kind, issuer, subject, status)
            VALUES (v_id, p_kind, p_issuer, p_subject, 'active');
            INSERT INTO public.external_identity (issuer, subject, principal_id, linked_at)
            VALUES (p_issuer, p_subject, v_id, p_at);
            INSERT INTO public.principal_authority (principal_id, revision) VALUES (v_id, 1);
            PERFORM brain_guard.write_operational_event('principal_resolved', v_id, 'principal',
                v_id, p_at, NULL, 1, NULL, NULL, '{}');
        EXCEPTION WHEN unique_violation THEN
            NULL;  -- a concurrent first sight won; its row is returned below
        END;
    END IF;
    RETURN QUERY SELECT * FROM brain_guard.find_identity(p_issuer, p_subject);
END
$$
--;;
CREATE FUNCTION brain_guard.append_authentication_event(p_id uuid, p_at timestamptz,
    p_reason text, p_route text, p_trace text, p_payload jsonb) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    INSERT INTO public.authentication_event (event_id, occurred_at, reason_code, route_template,
        trace_id, payload)
    VALUES (p_id, p_at, p_reason, p_route, p_trace, (p_payload - 'database_time')
        || CASE WHEN abs(extract(epoch FROM clock_timestamp() - p_at)) > 300
                THEN jsonb_build_object('database_time', clock_timestamp()) ELSE '{}' END);
END
$$
--;;
-- Worker dispatch.
CREATE FUNCTION brain_guard.has_eligible_work(p_consumer text, p_version text,
    p_generation integer, p_tenant uuid, p_kb uuid) RETURNS boolean
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_at timestamptz := clock_timestamp();
    v_epoch double precision := extract(epoch FROM v_at);
BEGIN
    IF p_consumer = 'document_job' THEN
        RETURN EXISTS (
            SELECT 1 FROM public.document_job j
              LEFT JOIN public.document_artifact_lease l ON l.artifact_id = j.artifact_id
             WHERE j.tenant_id = p_tenant AND j.knowledge_base_id = p_kb
               AND ((j.state IN ('queued', 'retry') AND j.available_at <= v_epoch)
                    OR (j.state = 'running' AND j.leased_until <= v_epoch))
               AND (j.attempt >= j.max_attempts OR l.leased_until <= v_epoch));
    ELSIF p_consumer = 'document_import' THEN
        RETURN EXISTS (SELECT 1 FROM public.document_job_outbox o
                        WHERE o.tenant_id = p_tenant AND o.knowledge_base_id = p_kb
                          AND o.delivered_at IS NULL);
    END IF;
    RETURN EXISTS (
        SELECT 1 FROM public.canonical_commit c JOIN public.outbox_event e ON e.commit_id = c.id
          LEFT JOIN public.outbox_delivery d ON d.event_id = e.id AND d.consumer_id = p_consumer
               AND d.consumer_version = p_version AND d.generation = p_generation
         WHERE c.tenant_id = p_tenant AND c.knowledge_base_id = p_kb
           AND (d.id IS NULL
                OR (d.delivered_at IS NULL AND d.next_attempt_at <= v_at
                    AND (d.lease_expires_at IS NULL OR d.lease_expires_at <= v_at))));
END
$$
--;;
CREATE FUNCTION brain_guard.next_dispatch_scope(p_principal uuid, p_consumer text,
    p_version text, p_generation integer)
RETURNS TABLE (tenant_id uuid, knowledge_base_id uuid)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_role name := brain_guard.issuer_data_role(p_principal);
    v_consumer text := concat_ws('/', p_consumer, p_version, p_generation::text);
    v_row record;
BEGIN
    IF v_role <> 'brain_worker' THEN
        RAISE EXCEPTION 'brain_issuer_unknown' USING ERRCODE = 'BR002';
    END IF;
    FOR v_row IN
        SELECT s.tenant_id, s.knowledge_base_id
          FROM (SELECT DISTINCT m.tenant_id, m.knowledge_base_id FROM public.membership m
                 WHERE m.principal_id = p_principal AND m.revoked_at IS NULL) s
          LEFT JOIN brain_guard.dispatch_cursor d ON d.principal_id = p_principal
               AND d.consumer = v_consumer AND d.knowledge_base_id = s.knowledge_base_id
         WHERE brain_guard.scope_refusal('brain_worker', p_principal, p_principal, NULL,
                                         s.tenant_id, s.knowledge_base_id) IS NULL
           AND brain_guard.has_eligible_work(p_consumer, p_version, p_generation,
                                             s.tenant_id, s.knowledge_base_id)
         ORDER BY d.last_dispatched_at NULLS FIRST, s.knowledge_base_id
    LOOP
        INSERT INTO brain_guard.dispatch_cursor AS d
            (principal_id, consumer, tenant_id, knowledge_base_id)
        VALUES (p_principal, v_consumer, v_row.tenant_id, v_row.knowledge_base_id)
        ON CONFLICT DO NOTHING;
        PERFORM 1 FROM brain_guard.dispatch_cursor d
          WHERE d.principal_id = p_principal AND d.consumer = v_consumer
            AND d.knowledge_base_id = v_row.knowledge_base_id FOR UPDATE SKIP LOCKED;
        IF FOUND THEN
            UPDATE brain_guard.dispatch_cursor d SET last_dispatched_at = clock_timestamp()
             WHERE d.principal_id = p_principal AND d.consumer = v_consumer
               AND d.knowledge_base_id = v_row.knowledge_base_id;
            RETURN QUERY SELECT v_row.tenant_id, v_row.knowledge_base_id;
            RETURN;
        END IF;
    END LOOP;
END
$$
--;;
-- Current authority, for the bound principals only.
CREATE FUNCTION brain_guard.current_policy_release() RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_release text;
BEGIN
    SELECT p.release_id INTO v_release FROM public.policy_release_pointer p
     WHERE p.id = 1 FOR SHARE;
    RETURN v_release;
END
$$
--;;
CREATE FUNCTION brain_guard.lock_authority()
RETURNS TABLE (id uuid, kind text, issuer text, subject text, status text, revision integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_context brain_guard.runtime_transaction_context := brain_guard.bound_context();
BEGIN
    PERFORM 1 FROM public.principal_authority a
      WHERE a.principal_id IN (v_context.principal_id, v_context.acting_principal_id)
      ORDER BY a.principal_id FOR SHARE;
    RETURN QUERY SELECT p.id, p.kind::text, p.issuer::text, p.subject::text, p.status::text,
           a.revision
      FROM public.principal p JOIN public.principal_authority a ON a.principal_id = p.id
     WHERE p.id IN (v_context.principal_id, v_context.acting_principal_id);
END
$$
--;;
CREATE FUNCTION brain_guard.bound_delegation(p_delegation uuid, p_lock boolean)
RETURNS SETOF public.delegation
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_executor uuid := brain_guard.current_executor();
BEGIN
    IF p_lock THEN
        RETURN QUERY SELECT * FROM public.delegation d
          WHERE d.id = p_delegation AND d.executor_principal_id = v_executor FOR SHARE;
    ELSE
        RETURN QUERY SELECT * FROM public.delegation d
          WHERE d.id = p_delegation AND d.executor_principal_id = v_executor;
    END IF;
END
$$
--;;
CREATE FUNCTION brain_guard.scope_slices()
RETURNS TABLE (id uuid, tenant_id uuid, workspace_id uuid, knowledge_base_id uuid, role text,
    grant_revision integer, valid_from timestamptz, expires_at timestamptz, selectors jsonb,
    classifications jsonb, source_acl_ids jsonb)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_context brain_guard.runtime_transaction_context := brain_guard.bound_context();
BEGIN
    RETURN QUERY SELECT m.id, m.tenant_id, k.workspace_id, m.knowledge_base_id, m.role::text,
           m.grant_revision, m.valid_from, m.expires_at, m.selectors, m.classifications,
           m.source_acl_ids
      FROM public.membership m JOIN public.knowledge_base k
        ON k.id = m.knowledge_base_id AND k.tenant_id = m.tenant_id
     WHERE m.principal_id = v_context.acting_principal_id AND m.revoked_at IS NULL
       AND m.tenant_id = v_context.tenant_id AND m.knowledge_base_id = v_context.knowledge_base_id
     ORDER BY m.id;
END
$$
--;;
CREATE FUNCTION brain_guard.lock_resource_access(p_type text, p_id uuid, p_update boolean)
RETURNS SETOF public.resource_access
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_context brain_guard.runtime_transaction_context := brain_guard.bound_context();
BEGIN
    -- Under an identity context the comparison is with NULL, so nothing is found.
    IF p_update THEN
        RETURN QUERY SELECT * FROM public.resource_access r
          WHERE r.resource_type = p_type AND r.resource_id = p_id
            AND r.tenant_id = v_context.tenant_id
            AND r.knowledge_base_id = v_context.knowledge_base_id FOR UPDATE;
    ELSE
        RETURN QUERY SELECT * FROM public.resource_access r
          WHERE r.resource_type = p_type AND r.resource_id = p_id
            AND r.tenant_id = v_context.tenant_id
            AND r.knowledge_base_id = v_context.knowledge_base_id FOR SHARE;
    END IF;
END
$$
--;;
CREATE FUNCTION brain_guard.register_resource_access(p_type text, p_id uuid, p_parents jsonb,
    p_classifications text[], p_acls text[], p_dependencies jsonb, p_at timestamptz)
RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_context brain_guard.runtime_transaction_context := brain_guard.scoped_context();
    v_owned boolean;
BEGIN
    IF coalesce(cardinality(p_classifications), 0) = 0 THEN
        RAISE EXCEPTION 'brain_resource_unclassified' USING ERRCODE = 'BR003';
    END IF;
    IF p_type = 'content_artifact' THEN
        -- A trusted submitter registers an artifact before its first import.
        SELECT (a.tenant_id, a.knowledge_base_id)
               = (v_context.tenant_id, v_context.knowledge_base_id)
          INTO v_owned FROM public.content_artifact a WHERE a.id = p_id;
        v_owned := coalesce(v_owned, true);
    ELSIF p_type = 'review_task' THEN
        SELECT true INTO v_owned FROM public.review_item i
         WHERE i.id = p_id AND i.tenant_id = v_context.tenant_id
           AND i.knowledge_base_id = v_context.knowledge_base_id;
    END IF;
    IF v_owned IS NOT TRUE THEN
        RAISE EXCEPTION 'brain_resource_not_owned' USING ERRCODE = 'BR003';
    END IF;
    IF EXISTS (
        SELECT 1 FROM jsonb_array_elements(p_dependencies) d
          LEFT JOIN public.resource_access r ON r.resource_type = d->>'type'
               AND r.resource_id = (d->>'id')::uuid AND r.tenant_id = v_context.tenant_id
               AND r.knowledge_base_id = v_context.knowledge_base_id
         WHERE r.resource_id IS NULL OR NOT to_jsonb(p_classifications) @> r.classifications
            OR NOT to_jsonb(p_acls) @> r.source_acl_ids) THEN
        RAISE EXCEPTION 'brain_resource_less_restricted' USING ERRCODE = 'BR003';
    END IF;
    INSERT INTO public.resource_access (resource_type, resource_id, tenant_id, knowledge_base_id,
        parent_chain, classifications, source_acl_ids, dependency_keys, revision, created_at,
        created_by)
    VALUES (p_type, p_id, v_context.tenant_id, v_context.knowledge_base_id, p_parents,
        to_jsonb(p_classifications), to_jsonb(p_acls), p_dependencies, 1, p_at,
        v_context.acting_principal_id);
    PERFORM brain_guard.write_operational_event('resource_access_provisioned',
        v_context.acting_principal_id, p_type, p_id, p_at, NULL, 1, NULL,
        encode(sha256(convert_to(jsonb_build_array(p_parents, to_jsonb(p_classifications),
            to_jsonb(p_acls), p_dependencies)::text, 'UTF8')), 'hex'), '{}');
END
$$
--;;
CREATE FUNCTION brain_guard.tighten_slot(p_slot uuid, p_artifacts uuid[], p_inputs uuid[])
RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_context brain_guard.runtime_transaction_context := brain_guard.scoped_context();
BEGIN
    IF v_context.capability_action IS DISTINCT FROM 'execute_canonical_commit'
       OR NOT brain_guard.target_allows(p_slot) THEN
        RAISE EXCEPTION 'brain_capability_required' USING ERRCODE = 'BR003';
    END IF;
    RETURN public.brain_tighten_slot(p_slot, v_context.tenant_id, v_context.knowledge_base_id,
                                     p_artifacts, p_inputs);
END
$$
--;;
CREATE FUNCTION brain_guard.is_tombstoned(p_type text, p_id uuid) RETURNS boolean
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_context brain_guard.runtime_transaction_context := brain_guard.scoped_context();
BEGIN
    -- Only a resource of the bound KB is answered; anything else says nothing.
    IF NOT EXISTS (SELECT 1 FROM public.resource_access r
                    WHERE r.resource_type = p_type AND r.resource_id = p_id
                      AND r.tenant_id = v_context.tenant_id
                      AND r.knowledge_base_id = v_context.knowledge_base_id) THEN
        RAISE EXCEPTION 'brain_resource_not_owned' USING ERRCODE = 'BR003';
    END IF;
    RETURN public.brain_tombstoned(p_type, p_id);
END
$$
--;;
CREATE FUNCTION brain_guard.lock_capability(p_action text, p_target uuid, p_at timestamptz)
RETURNS TABLE (capability_id uuid, revision integer, expires_at timestamptz)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_context brain_guard.runtime_transaction_context := brain_guard.bound_context();
    v_row record;
    v_target uuid;
BEGIN
    IF v_context.tenant_id IS NULL
       OR (p_action = 'execute_canonical_commit') <> (session_user = 'brain_app') THEN
        RETURN;
    END IF;
    IF v_context.capability_action IS NOT NULL AND v_context.capability_action <> p_action THEN
        RAISE EXCEPTION 'brain_capability_bound' USING ERRCODE = 'BR003';
    END IF;
    SELECT * INTO v_row FROM public.brain_capability_lock(v_context.acting_principal_id,
        v_context.tenant_id, v_context.knowledge_base_id, p_action, p_target, p_at);
    IF NOT FOUND THEN
        RETURN;
    END IF;
    SELECT c.target_id INTO v_target FROM public.operator_capability c
     WHERE c.id = v_row.capability_id;
    -- The first lock decides; a second one can neither replace nor widen it.
    IF v_context.capability_action IS NOT NULL THEN
        IF v_context.capability_target IS DISTINCT FROM v_target THEN
            RAISE EXCEPTION 'brain_capability_bound' USING ERRCODE = 'BR003';
        END IF;
    ELSE
        UPDATE brain_guard.runtime_transaction_context c
           SET capability_action = p_action, capability_target = v_target
         WHERE c.backend_pid = pg_backend_pid();
    END IF;
    RETURN QUERY SELECT v_row.capability_id, v_row.revision, v_row.expires_at;
END
$$
--;;
-- Audit. Actor and delegate come from the context; the caller supplies neither.
CREATE FUNCTION brain_guard.write_audit(p_id uuid, p_at timestamptz, p_event_type text,
    p_resource_type text, p_resource uuid, p_action text, p_decision boolean, p_reason text,
    p_policy text, p_revision integer, p_trace text, p_decision_id uuid, p_outcome text,
    p_payload jsonb) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_context brain_guard.runtime_transaction_context := brain_guard.bound_context();
    v_scope jsonb := '{}';
    v_now timestamptz := clock_timestamp();
BEGIN
    IF jsonb_typeof(p_payload) <> 'object' THEN
        RAISE EXCEPTION 'brain_audit_payload' USING ERRCODE = 'BR003';
    END IF;
    IF v_context.tenant_id IS NULL THEN
        IF coalesce(p_outcome, '') NOT IN ('denied', 'failed') THEN
            RAISE EXCEPTION 'brain_scope_missing' USING ERRCODE = 'BR001';
        END IF;
    ELSIF p_payload#>>'{scope,tenant_id}' <> v_context.tenant_id::text
       OR p_payload#>>'{scope,knowledge_base_id}' <> v_context.knowledge_base_id::text THEN
        RAISE EXCEPTION 'brain_audit_scope' USING ERRCODE = 'BR003';
    ELSE
        -- An event that names no scope gets the bound one, never none.
        v_scope := jsonb_build_object('scope', CASE jsonb_typeof(p_payload->'scope')
            WHEN 'object' THEN p_payload->'scope' ELSE '{}' END || jsonb_build_object(
            'tenant_id', v_context.tenant_id, 'knowledge_base_id', v_context.knowledge_base_id));
    END IF;
    IF p_at IS NULL THEN
        RAISE EXCEPTION 'brain_audit_time' USING ERRCODE = 'BR003';
    END IF;
    -- The caller's clock orders events. One that is far off is kept, because a slow
    -- operation must not lose its record, and shows the database's own time as well.
    IF abs(extract(epoch FROM v_now - p_at)) > 300 THEN
        v_scope := v_scope || jsonb_build_object('database_time', v_now);
    END IF;
    INSERT INTO public.audit_event (id, occurred_at, actor_principal_id, delegate_principal_id,
        resource_type, resource_id, action, decision, reason_code, policy_hash, grant_revision,
        trace_id, decision_id, event_type, operation_outcome, payload)
    VALUES (p_id, p_at AT TIME ZONE 'UTC', v_context.acting_principal_id,
        nullif(v_context.principal_id, v_context.acting_principal_id), p_resource_type,
        p_resource, p_action, p_decision, p_reason, p_policy, p_revision, p_trace,
        p_decision_id, p_event_type, p_outcome,
        (coalesce(p_payload, '{}') - 'denial_cause' - 'database_time') || v_scope || CASE WHEN v_context.denial_cause IS NULL
            THEN '{}' ELSE jsonb_build_object('denial_cause', v_context.denial_cause) END);
END
$$
--;;
CREATE FUNCTION brain_guard.append_decision(p_id uuid, p_at timestamptz, p_resource_type text,
    p_resource uuid, p_action text, p_decision boolean, p_reason text, p_policy text,
    p_revision integer, p_trace text, p_decision_id uuid, p_outcome text, p_payload jsonb)
RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    PERFORM brain_guard.write_audit(p_id, p_at, 'authorization_decision', p_resource_type,
        p_resource, p_action, p_decision, p_reason, p_policy, p_revision, p_trace, p_decision_id,
        p_outcome, p_payload);
END
$$
--;;
CREATE FUNCTION brain_guard.append_event(p_id uuid, p_at timestamptz, p_event_type text,
    p_resource_type text, p_resource uuid, p_action text, p_decision boolean, p_reason text,
    p_policy text, p_revision integer, p_trace text, p_decision_id uuid, p_outcome text,
    p_payload jsonb) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM brain_guard.audit_event_kind k
                    WHERE k.data_role = session_user AND k.event_type = p_event_type) THEN
        RAISE EXCEPTION 'brain_audit_event_unknown' USING ERRCODE = 'BR003';
    END IF;
    PERFORM brain_guard.write_audit(p_id, p_at, p_event_type, p_resource_type, p_resource,
        p_action, p_decision, p_reason, p_policy, p_revision, p_trace, p_decision_id, p_outcome,
        p_payload);
END
$$
--;;
-- Whether a visible row was written by this transaction, including its savepoints: its
-- writer is not older than this transaction and has not committed yet.
CREATE FUNCTION brain_guard.written_here(p_xmin xid) RETURNS boolean
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_current numeric := pg_current_xact_id_if_assigned()::text::numeric;
    v_offset numeric;
BEGIN
    IF v_current IS NULL THEN
        RETURN false;
    END IF;
    v_offset := mod(p_xmin::text::numeric - mod(v_current, 4294967296) + 4294967296, 4294967296);
    RETURN v_offset < 2147483648
       AND pg_xact_status((v_current + v_offset)::text::xid8) = 'in progress';
END
$$
--;;
CREATE FUNCTION brain_guard.transaction_decisions() RETURNS SETOF public.audit_event
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_context brain_guard.runtime_transaction_context := brain_guard.scoped_context();
    v_row public.audit_event%ROWTYPE;
BEGIN
    FOR v_row IN SELECT * FROM public.audit_event e
          WHERE e.event_type = 'authorization_decision'
            AND e.actor_principal_id = v_context.acting_principal_id
            AND brain_guard.written_here(e.xmin)
    LOOP
        v_row.payload := v_row.payload - 'denial_cause';
        RETURN NEXT v_row;
    END LOOP;
END
$$
--;;
-- Whether this transaction wrote an audit row: the only audit a new row may reference.
CREATE FUNCTION brain_guard.wrote_audit(p_id uuid) RETURNS boolean
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN EXISTS (SELECT 1 FROM public.audit_event e
                    WHERE e.id = p_id AND e.actor_principal_id = brain_guard.current_actor()
                      AND brain_guard.written_here(e.xmin));
END
$$
--;;
CREATE FUNCTION brain_guard.scoped_decision(p_decision uuid)
RETURNS TABLE (actor_principal_id uuid, actor_kind text, action text, resource_type text,
    resource_id uuid, decision boolean, operation_outcome text)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_context brain_guard.runtime_transaction_context := brain_guard.scoped_context();
BEGIN
    -- `audit_event` has no tenant column: the protected record's owner proves the KB.
    RETURN QUERY SELECT e.actor_principal_id, e.payload->>'actor_kind', e.action::text,
           e.resource_type::text, e.resource_id, e.decision, e.operation_outcome::text
      FROM public.audit_event e JOIN public.resource_access r
        ON r.resource_type = e.resource_type AND r.resource_id = e.resource_id
     WHERE e.decision_id = p_decision AND e.event_type = 'authorization_decision'
       AND r.tenant_id = v_context.tenant_id
       AND r.knowledge_base_id = v_context.knowledge_base_id;
END
$$
--;;
CREATE FUNCTION brain_guard.review_decision_recorded(p_review_decision uuid) RETURNS boolean
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_context brain_guard.runtime_transaction_context := brain_guard.scoped_context();
BEGIN
    RETURN (SELECT count(*) = 1 FROM public.review_decision d JOIN public.audit_event e
              ON e.resource_id = d.review_item_id
             AND e.actor_principal_id = d.reviewer_principal_id
             AND e.event_type = 'review_decision_recorded' AND e.decision
             AND e.payload->>'review_decision_id' = d.id::text
             WHERE d.id = p_review_decision AND d.tenant_id = v_context.tenant_id
               AND d.knowledge_base_id = v_context.knowledge_base_id);
END
$$
--;;
CREATE FUNCTION brain_guard.active_job_count() RETURNS bigint
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN (SELECT count(*) FROM public.document_job j
             WHERE j.state IN ('queued', 'retry', 'running'));
END
$$
--;;
-- Ends a running job whose principal lost access. No scope can be issued for it any more.
CREATE FUNCTION brain_guard.close_inaccessible_job(p_job uuid, p_artifact uuid,
    p_generation integer, p_reason text) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_executor uuid := brain_guard.current_executor();
BEGIN
    IF p_reason IS DISTINCT FROM 'authorization_denied' THEN
        RAISE EXCEPTION 'brain_job_reason' USING ERRCODE = 'BR003';
    END IF;
    PERFORM 1 FROM public.document_job j WHERE j.id = p_job AND j.state = 'running'
        AND j.generation = p_generation AND j.payload->>'actor_id' = v_executor::text FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'brain_lease_lost' USING ERRCODE = 'BR003';
    END IF;
    UPDATE public.document_artifact_lease l SET leased_until = 0
     WHERE l.artifact_id = p_artifact AND l.job_id = p_job AND l.generation = p_generation
       AND l.leased_until > extract(epoch FROM clock_timestamp());
    IF NOT FOUND THEN
        RAISE EXCEPTION 'brain_lease_lost' USING ERRCODE = 'BR003';
    END IF;
    UPDATE public.document_job j SET state = 'failed' WHERE j.id = p_job;
    INSERT INTO public.document_job_event (id, job_id, generation, event, occurred_at, reason)
    VALUES (gen_random_uuid(), p_job, p_generation, 'failed',
            extract(epoch FROM clock_timestamp()), p_reason);
END
$$
--;;
CREATE FUNCTION brain_guard.revoke_membership(p_membership uuid, p_principal uuid,
    p_approval text, p_at timestamptz) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_context brain_guard.runtime_transaction_context := brain_guard.scoped_context();
    v_before integer;
BEGIN
    IF v_context.capability_action IS DISTINCT FROM 'revoke_access'
       OR NOT brain_guard.target_allows(p_membership) THEN
        RAISE EXCEPTION 'brain_capability_required' USING ERRCODE = 'BR003';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM public.membership m
                    WHERE m.id = p_membership AND m.principal_id = p_principal
                      AND m.tenant_id = v_context.tenant_id
                      AND m.knowledge_base_id = v_context.knowledge_base_id) THEN
        RETURN NULL;
    END IF;
    SELECT a.revision INTO v_before FROM public.principal_authority a
     WHERE a.principal_id = p_principal FOR UPDATE;
    UPDATE public.membership m SET revoked_at = p_at, grant_revision = v_before + 1
     WHERE m.id = p_membership AND m.revoked_at IS NULL;
    IF NOT FOUND THEN
        RETURN NULL;
    END IF;
    UPDATE public.principal_authority a SET revision = v_before + 1
     WHERE a.principal_id = p_principal;
    PERFORM brain_guard.write_operational_event('membership_revoked',
        v_context.acting_principal_id, 'membership', p_membership, p_at, v_before, v_before + 1,
        p_approval, NULL, ARRAY[p_principal, v_context.knowledge_base_id]);
    RETURN v_before + 1;
END
$$
--;;
-- Offline provisioning.
CREATE FUNCTION brain_guard.grant_capability(p_principal uuid, p_tenant uuid, p_kb uuid,
    p_action text, p_target uuid, p_expires timestamptz, p_operator text, p_approval text)
RETURNS TABLE (capability_id uuid, revision integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN QUERY SELECT * FROM public.brain_capability_grant(p_principal, p_tenant, p_kb,
        p_action, p_target, p_expires, p_operator, p_approval);
END
$$
--;;
CREATE FUNCTION brain_guard.revoke_capability(p_capability uuid, p_operator text,
    p_approval text) RETURNS TABLE (capability_id uuid, revision integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN QUERY SELECT * FROM public.brain_capability_revoke(p_capability, p_operator,
                                                              p_approval);
END
$$
--;;
CREATE FUNCTION brain_guard.list_capabilities(p_tenant uuid, p_kb uuid)
RETURNS TABLE (capability_id uuid, principal_id uuid, action text, target_id uuid,
    revision integer, granted_at timestamptz, expires_at timestamptz, revoked_at timestamptz)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN QUERY SELECT * FROM public.brain_capability_list(p_tenant, p_kb);
END
$$
--;;
CREATE FUNCTION brain_guard.bind_issuer_principal(p_login text, p_principal uuid,
    p_operator text, p_approval text) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_id uuid := gen_random_uuid();
    v_now timestamptz := clock_timestamp();
BEGIN
    IF p_login IS NULL OR p_login NOT IN ('brain_worker_issuer', 'brain_ontology_issuer') THEN
        RAISE EXCEPTION 'issuer_login_invalid' USING ERRCODE = 'BR003';
    END IF;
    IF coalesce(p_operator, '') = '' OR coalesce(p_approval, '') = '' THEN
        RAISE EXCEPTION 'issuer_attribution_required' USING ERRCODE = 'BR003';
    END IF;
    -- The worker is a service. A person reviews and activates ontology releases.
    PERFORM 1 FROM public.principal p WHERE p.id = p_principal AND p.status = 'active'
        AND (p.kind = 'service' OR p_login = 'brain_ontology_issuer');
    IF NOT FOUND THEN
        RAISE EXCEPTION 'issuer_principal_invalid' USING ERRCODE = 'BR003';
    END IF;
    INSERT INTO brain_guard.issuer_principal (id, issuer_login, principal_id, asserted_operator,
        approval_ref, bound_at)
    VALUES (v_id, p_login, p_principal, p_operator, p_approval, v_now)
    ON CONFLICT DO NOTHING;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'issuer_already_bound' USING ERRCODE = 'BR003';
    END IF;
    PERFORM brain_guard.write_operational_event('issuer_principal_bound', p_principal,
        'issuer_principal', v_id, v_now, NULL, 1, p_approval, NULL, ARRAY[p_principal]);
END
$$
--;;
CREATE FUNCTION brain_guard.unbind_issuer_principal(p_login text, p_principal uuid,
    p_operator text, p_approval text) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_id uuid;
    v_now timestamptz := clock_timestamp();
BEGIN
    IF coalesce(p_operator, '') = '' OR coalesce(p_approval, '') = '' THEN
        RAISE EXCEPTION 'issuer_attribution_required' USING ERRCODE = 'BR003';
    END IF;
    UPDATE brain_guard.issuer_principal b SET unbound_at = v_now
     WHERE b.issuer_login = p_login AND b.principal_id = p_principal AND b.unbound_at IS NULL
    RETURNING b.id INTO v_id;
    IF v_id IS NULL THEN
        RAISE EXCEPTION 'issuer_not_bound' USING ERRCODE = 'BR003';
    END IF;
    PERFORM brain_guard.write_operational_event('issuer_principal_unbound', p_principal,
        'issuer_principal', v_id, v_now, 1, 2, p_approval, NULL, ARRAY[p_principal]);
END
$$
--;;
-- Browser sessions (F0021). The API issuer only; sessions are addressed by digest or ID.
CREATE FUNCTION brain_guard.start_login_attempt(p_id uuid, p_state bytea, p_binding bytea,
    p_nonce bytea, p_verifier bytea, p_key text, p_mode text, p_reauth text, p_return_to text,
    p_prompt boolean, p_created timestamptz, p_expires timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    INSERT INTO public.browser_login_attempt (id, state_digest, binding_digest, nonce_digest,
        code_verifier_ciphertext, key_id, mode, reauth_ref, return_to, prompt_login, created_at,
        expires_at)
    VALUES (p_id, p_state, p_binding, p_nonce, p_verifier, p_key, p_mode, p_reauth, p_return_to,
        p_prompt, p_created, p_expires);
    DELETE FROM public.browser_login_attempt a WHERE a.id IN (
        SELECT o.id FROM public.browser_login_attempt o
         WHERE o.expires_at < p_created - interval '1 hour' LIMIT 100);
END
$$
--;;
CREATE FUNCTION brain_guard.consume_login_attempt(p_state bytea, p_now timestamptz)
RETURNS SETOF public.browser_login_attempt
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN QUERY UPDATE public.browser_login_attempt a SET consumed_at = p_now
      WHERE a.state_digest = p_state AND a.consumed_at IS NULL AND a.expires_at > p_now
      RETURNING a.*;
END
$$
--;;
CREATE FUNCTION brain_guard.append_session_event(p_session uuid, p_type text, p_payload jsonb,
    p_trace text, p_at timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    INSERT INTO public.session_event (event_id, occurred_at, session_id, principal_id,
        event_type, trace_id, payload)
    SELECT gen_random_uuid(), p_at, s.id, s.principal_id, p_type, p_trace, p_payload
      FROM public.browser_session s WHERE s.id = p_session;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'brain_session_unknown' USING ERRCODE = 'BR003';
    END IF;
END
$$
--;;
CREATE FUNCTION brain_guard.end_session(p_session uuid, p_reason text, p_type text,
    p_payload jsonb, p_trace text, p_now timestamptz) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    UPDATE public.browser_session s SET ended_at = p_now, end_reason = p_reason,
           token_ciphertext = NULL, key_id = NULL, csrf_ciphertext = NULL,
           access_expires_at = NULL
     WHERE s.id = p_session AND s.ended_at IS NULL;
    IF NOT FOUND THEN
        RETURN false;
    END IF;
    PERFORM brain_guard.append_session_event(p_session, p_type, p_payload, p_trace, p_now);
    RETURN true;
END
$$
--;;
CREATE FUNCTION brain_guard.create_session(p_id uuid, p_cookie bytea, p_principal uuid,
    p_issuer text, p_subject text, p_display_name text, p_tokens bytea, p_key text,
    p_csrf_digest bytea, p_csrf bytea, p_created timestamptz, p_idle timestamptz,
    p_absolute timestamptz, p_access timestamptz, p_previous_cookie bytea, p_trace text)
RETURNS uuid
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_old record;
    v_same boolean;
BEGIN
    SELECT s.id, s.principal_id INTO v_old FROM public.browser_session s
     WHERE s.cookie_digest = p_previous_cookie AND s.ended_at IS NULL FOR UPDATE;
    IF FOUND THEN
        v_same := v_old.principal_id = p_principal;
        PERFORM brain_guard.end_session(v_old.id,
            CASE WHEN v_same THEN 'replaced' ELSE 'principal_changed' END,
            CASE WHEN v_same THEN 'session_replaced' ELSE 'ended_principal_changed' END,
            '{}', p_trace, p_created);
    END IF;
    INSERT INTO public.browser_session (id, cookie_digest, principal_id, issuer, subject,
        display_name, created_at, last_activity_at, idle_expires_at, absolute_expires_at,
        access_expires_at, token_ciphertext, key_id, renewal_count, csrf_digest, csrf_ciphertext)
    VALUES (p_id, p_cookie, p_principal, p_issuer, p_subject, p_display_name, p_created,
        p_created, p_idle, p_absolute, p_access, p_tokens, p_key, 0, p_csrf_digest, p_csrf);
    PERFORM brain_guard.append_session_event(p_id, 'session_created', '{}', p_trace, p_created);
    RETURN v_old.id;
END
$$
--;;
CREATE FUNCTION brain_guard.get_session(p_session uuid) RETURNS SETOF public.browser_session
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN QUERY SELECT * FROM public.browser_session s WHERE s.id = p_session;
END
$$
--;;
CREATE FUNCTION brain_guard.find_session(p_cookie bytea, p_now timestamptz, p_trace text)
RETURNS SETOF public.browser_session
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_row public.browser_session%ROWTYPE;
BEGIN
    SELECT * INTO v_row FROM public.browser_session s WHERE s.cookie_digest = p_cookie;
    IF NOT FOUND THEN
        RETURN;
    END IF;
    IF v_row.ended_at IS NULL AND p_now >= v_row.absolute_expires_at THEN
        PERFORM brain_guard.end_session(v_row.id, 'absolute_timeout', 'ended_absolute', '{}',
                                        p_trace, p_now);
    ELSIF v_row.ended_at IS NULL AND p_now >= v_row.idle_expires_at THEN
        PERFORM brain_guard.end_session(v_row.id, 'idle_timeout', 'ended_idle', '{}', p_trace,
                                        p_now);
    END IF;
    RETURN QUERY SELECT * FROM public.browser_session s WHERE s.id = v_row.id;
END
$$
--;;
CREATE FUNCTION brain_guard.lock_session(p_session uuid) RETURNS SETOF public.browser_session
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN QUERY SELECT * FROM public.browser_session s WHERE s.id = p_session FOR UPDATE;
END
$$
--;;
CREATE FUNCTION brain_guard.touch_session(p_session uuid, p_now timestamptz, p_interval interval,
    p_idle interval) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    UPDATE public.browser_session s SET last_activity_at = p_now,
           idle_expires_at = least(p_now + p_idle, s.absolute_expires_at)
     WHERE s.id = p_session AND s.ended_at IS NULL AND s.last_activity_at <= p_now - p_interval;
    RETURN FOUND;
END
$$
--;;
CREATE FUNCTION brain_guard.renew_session(p_session uuid, p_tokens bytea, p_key text,
    p_csrf bytea, p_access timestamptz, p_trace text, p_now timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    UPDATE public.browser_session s SET token_ciphertext = p_tokens, key_id = p_key,
           csrf_ciphertext = p_csrf, access_expires_at = p_access,
           renewal_count = s.renewal_count + 1
     WHERE s.id = p_session AND s.ended_at IS NULL;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'brain_session_ended' USING ERRCODE = 'BR003';
    END IF;
    PERFORM brain_guard.append_session_event(p_session, 'renewed', '{}', p_trace, p_now);
END
$$
--;;
CREATE FUNCTION brain_guard.principal_memberships(p_principal uuid, p_now timestamptz)
RETURNS TABLE (id uuid, tenant_id uuid, knowledge_base_id uuid, role text,
    grant_revision integer, tenant_name text, knowledge_base_name text)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN QUERY SELECT m.id, m.tenant_id, m.knowledge_base_id, m.role::text, m.grant_revision,
           t.display_name, k.display_name
      FROM public.membership m JOIN public.tenant t ON t.id = m.tenant_id
      JOIN public.knowledge_base k ON k.id = m.knowledge_base_id
     WHERE m.principal_id = p_principal AND m.revoked_at IS NULL AND m.valid_from <= p_now
       AND (m.expires_at IS NULL OR m.expires_at > p_now)
     ORDER BY m.tenant_id, m.knowledge_base_id, m.id;
END
$$
--;;
CREATE FUNCTION brain_guard.set_active_knowledge_base(p_session uuid, p_tenant uuid, p_kb uuid,
    p_trace text, p_now timestamptz) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    UPDATE public.browser_session s SET active_tenant_id = p_tenant,
           active_knowledge_base_id = p_kb
     WHERE s.id = p_session AND s.ended_at IS NULL;
    IF NOT FOUND THEN
        RETURN false;
    END IF;
    PERFORM brain_guard.append_session_event(p_session, 'active_knowledge_base_changed',
        jsonb_build_object('tenant_id', p_tenant, 'knowledge_base_id', p_kb), p_trace, p_now);
    RETURN true;
END
$$
--;;
CREATE FUNCTION brain_guard.begin_end_session(p_session uuid, p_state bytea, p_now timestamptz)
RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    UPDATE public.browser_session s SET end_session_state_digest = p_state,
           end_session_requested_at = p_now, end_session_outcome = 'pending'
     WHERE s.id = p_session AND s.ended_at IS NOT NULL AND s.end_session_outcome IS NULL;
    RETURN FOUND;
END
$$
--;;
CREATE FUNCTION brain_guard.fail_end_session(p_session uuid, p_now timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    UPDATE public.browser_session s SET end_session_requested_at = p_now,
           end_session_outcome = 'failed', end_session_outcome_at = p_now
     WHERE s.id = p_session AND s.ended_at IS NOT NULL AND s.end_session_outcome IS NULL;
END
$$
--;;
CREATE FUNCTION brain_guard.close_end_session(p_session uuid, p_outcome text, p_trace text,
    p_now timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_requested timestamptz;
BEGIN
    UPDATE public.browser_session s SET end_session_outcome = p_outcome,
           end_session_outcome_at = p_now
     WHERE s.id = p_session AND s.end_session_outcome = 'pending'
    RETURNING s.end_session_requested_at INTO v_requested;
    IF FOUND THEN
        PERFORM brain_guard.append_session_event(p_session, 'end_session_' || p_outcome,
            jsonb_build_object('requested_at', v_requested), p_trace, p_now);
    END IF;
END
$$
--;;
CREATE FUNCTION brain_guard.complete_end_session(p_state bytea, p_error boolean,
    p_now timestamptz, p_window interval, p_trace text) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_row record;
    v_outcome text;
BEGIN
    SELECT s.id, s.end_session_requested_at INTO v_row FROM public.browser_session s
     WHERE s.end_session_state_digest = p_state AND s.end_session_outcome = 'pending'
       FOR UPDATE;
    IF NOT FOUND THEN
        RETURN NULL;
    END IF;
    v_outcome := CASE WHEN p_error THEN 'failed'
        WHEN p_now <= v_row.end_session_requested_at + p_window THEN 'completed'
        ELSE 'unconfirmed' END;
    PERFORM brain_guard.close_end_session(v_row.id, v_outcome, p_trace, p_now);
    RETURN v_outcome;
END
$$
--;;
CREATE FUNCTION brain_guard.sweep_end_sessions(p_now timestamptz, p_window interval,
    p_limit integer, p_trace text) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_id uuid;
    v_count integer := 0;
BEGIN
    FOR v_id IN SELECT s.id FROM public.browser_session s
          WHERE s.end_session_outcome = 'pending'
            AND s.end_session_requested_at < p_now - p_window
          ORDER BY s.end_session_requested_at LIMIT least(p_limit, 1000) FOR UPDATE SKIP LOCKED
    LOOP
        PERFORM brain_guard.close_end_session(v_id, 'unconfirmed', p_trace, p_now);
        v_count := v_count + 1;
    END LOOP;
    RETURN v_count;
END
$$
--;;
CREATE FUNCTION brain_guard.rejection_count(p_client text, p_window timestamptz) RETURNS integer
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    RETURN (SELECT w.rejected_count FROM public.credential_rejection_window w
             WHERE w.client_key = p_client AND w.window_start = p_window);
END
$$
--;;
CREATE FUNCTION brain_guard.count_rejection(p_client text, p_window timestamptz,
    p_purge_before timestamptz) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    v_count integer;
BEGIN
    INSERT INTO public.credential_rejection_window AS w (client_key, window_start, rejected_count)
    VALUES (p_client, p_window, 1)
    ON CONFLICT (client_key, window_start) DO UPDATE SET rejected_count = w.rejected_count + 1
    RETURNING w.rejected_count INTO v_count;
    IF v_count = 1 THEN  -- once per new window per client
        DELETE FROM public.credential_rejection_window w WHERE w.window_start < p_purge_before;
    END IF;
    RETURN v_count;
END
$$
