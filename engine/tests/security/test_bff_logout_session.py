"""F0021-S0005 (logout, revocation, end-session) and S0006 (session endpoint, active
knowledge base). Real HTTP layer and PostgreSQL; the identity provider is scripted."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

import httpx2 as httpx
import jsonschema
import pytest
from brain_persistence.session import session_scope
from engine.tests.security.conftest import make_token, seed_grant
from engine.tests.security.test_bff_cookie_path import (  # noqa: F401  (fixtures)
    COOKIE,
    ORIGIN,
    Stack,
    _age,
    _cookie,
    _unsafe,
    stack,
)
from sqlalchemy import text

from brain_api.experience import FlagReader

SCHEMAS = Path(__file__).resolve().parents[3] / "planning-mds" / "schemas"
LOGOUT = "/auth/logout"


def _schema(name: str) -> jsonschema.Draft202012Validator:
    return jsonschema.Draft202012Validator(json.loads((SCHEMAS / name).read_text()))


def _set_cookies(response: httpx.Response) -> dict[str, str]:
    return {h.split("=", 1)[0]: h for h in response.headers.get_list("set-cookie")}


async def _logout(stack: Stack, created, **headers: str) -> httpx.Response:  # noqa: ANN001
    return await stack.http.post(
        LOGOUT, headers=_cookie(created) | _unsafe(created, **headers), json=None
    )


async def _session_events(stack: Stack, kind: str) -> list[dict]:
    return [
        r[0]
        for r in await stack.rows(
            "SELECT payload FROM session_event WHERE event_type = :k ORDER BY occurred_at", k=kind
        )
    ]


# ---- S0005 logout -----------------------------------------------------------------------------


async def test_logout_revokes_the_held_token_ends_the_session_and_clears_the_cookie(
    stack: Stack,
) -> None:
    _, created = await stack.make_session()
    response = await _logout(stack, created)
    assert response.status_code == 200
    body = response.json()
    assert _schema("logout-result-v1.schema.json").is_valid(body), body
    assert body["revocation"] == {"status": "succeeded"} and body["signed_out"] is True
    assert body["end_session"]["status"] == "pending"
    assert body["end_session"]["url"].endswith("?client_id=brain")  # client_id only
    assert stack.idp.revoke_calls == [  # type: ignore[attr-defined]
        {"token": ["RT"], "token_type_hint": ["refresh_token"]}
    ]
    cookies = _set_cookies(response)
    cleared = cookies[COOKIE]
    assert "Max-Age=0" in cleared and "Secure" in cleared and "HttpOnly" in cleared
    assert "Path=/" in cleared and "Domain" not in cleared
    logout_cookie = cookies["__Host-nebula_logout"]
    assert "Max-Age=180" in logout_cookie and "SameSite=lax" in logout_cookie.replace("Lax", "lax")
    record = await stack.store.get(created.session_id)
    assert record.end_reason == "logout" and record.token_ciphertext is None  # type: ignore[union-attr]
    event = (await _session_events(stack, "logout"))[0]
    assert event["revocation"] == {"status": "succeeded"} and event["end_session"] == {
        "status": "pending"
    }
    # AC4: the old identifier is rejected everywhere, including from another client
    for url in ("/session", "/reviews/00000000-0000-0000-0000-000000000001"):
        replay = await stack.http.get(url, headers=_cookie(created))
        assert replay.status_code == 401 and replay.json()["code"] == "unauthenticated"


async def test_the_token_revoked_is_the_one_held_after_rotation(stack: Stack) -> None:
    _, created = await stack.make_session()
    async with session_scope(stack.factory) as session:
        await session.execute(
            text(
                "UPDATE browser_session SET access_expires_at = now() + interval '30 seconds' "
                "WHERE id = :i"
            ),
            {"i": created.session_id},
        )
    stack.idp.script = [  # type: ignore[attr-defined]
        httpx.Response(
            200,
            json={
                "access_token": make_token(stack.rsa_key, "alice"),
                "refresh_token": "RT-ROTATED",
                "expires_in": 300,
            },
        )
    ]
    await stack.get("/reviews/00000000-0000-0000-0000-000000000001", created)
    await _logout(stack, created)
    assert stack.idp.revoke_calls[0]["token"] == ["RT-ROTATED"]  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("step", "reason"),
    [
        (httpx.Response(503), "idp_unreachable"),
        (httpx.ConnectError("down"), "idp_unreachable"),
        (httpx.ReadTimeout("slow"), "idp_timeout"),
        (httpx.Response(400, json={"error": "invalid_request"}), "idp_rejected"),
    ],
)
async def test_a_failed_revocation_still_ends_the_session_and_is_never_reported_as_success(
    stack: Stack, step: object, reason: str
) -> None:
    _, created = await stack.make_session()
    stack.idp.revoke_script = [step]  # type: ignore[attr-defined]
    response = await _logout(stack, created)
    assert response.status_code == 200
    body = response.json()
    assert _schema("logout-result-v1.schema.json").is_valid(body)
    assert body["revocation"] == {"status": "failed", "reason": reason}
    assert len(stack.idp.revoke_calls) == 1  # type: ignore[attr-defined]  # no retry
    record = await stack.store.get(created.session_id)
    assert record.end_reason == "logout" and record.token_ciphertext is None  # type: ignore[union-attr]
    event = (await _session_events(stack, "logout"))[0]
    assert event["revocation"] == {"status": "failed", "reason": reason}  # durable, with reason


async def test_logout_needs_the_csrf_token_and_a_same_origin_request_for_a_live_session(
    stack: Stack,
) -> None:
    _, created = await stack.make_session()
    for headers in ({"X-CSRF-Token": ""}, {"X-CSRF-Token": "wrong"}, {"Origin": "http://evil"}):
        refused = await _logout(stack, created, **headers)
        assert refused.status_code == 403 and refused.json()["code"] == "csrf_rejected"
    assert (await stack.store.get(created.session_id)).is_live  # type: ignore[union-attr]
    assert stack.idp.revoke_calls == []  # type: ignore[attr-defined]


async def test_logout_of_an_expired_session_needs_origin_checks_but_not_a_token(
    stack: Stack,
) -> None:
    _, created = await stack.make_session()
    await _age(stack, created.session_id, "31 minutes")
    foreign = await _logout(stack, created, Origin="http://evil")
    assert foreign.status_code == 403
    no_token = await stack.http.post(
        LOGOUT, headers=_cookie(created) | {"Origin": ORIGIN}, json=None
    )
    assert no_token.status_code == 200
    assert no_token.json()["revocation"] == {"status": "not_attempted", "reason": "no_live_tokens"}
    assert no_token.json()["end_session"]["status"] == "pending"  # the IdP session may live on
    assert "__Host-nebula_logout" in _set_cookies(no_token)
    wrong = await stack.http.post(
        LOGOUT, headers=_cookie(created) | {"Origin": ORIGIN, "X-CSRF-Token": "wrong"}, json=None
    )
    assert wrong.status_code == 403  # a present token is still checked


async def test_a_double_submit_revokes_once(stack: Stack) -> None:
    _, created = await stack.make_session()
    first = await _logout(stack, created)
    second = await stack.http.post(LOGOUT, headers=_cookie(created) | {"Origin": ORIGIN}, json=None)
    assert first.json()["revocation"]["status"] == "succeeded"
    assert second.status_code == 200
    assert second.json()["revocation"] == {
        "status": "not_attempted",
        "reason": "session_already_ended",
    }
    assert len(stack.idp.revoke_calls) == 1  # type: ignore[attr-defined]
    assert "__Host-nebula_logout" not in _set_cookies(second)  # one binding cookie only
    assert len(await _session_events(stack, "logout")) == 1


async def test_logout_without_a_session_still_clears_and_starts_end_session(stack: Stack) -> None:
    response = await stack.http.post(LOGOUT, headers={"Origin": ORIGIN}, json=None)
    assert response.status_code == 200
    assert response.json()["revocation"]["status"] == "not_attempted"
    assert "__Host-nebula_logout" not in _set_cookies(response)
    cross = await stack.http.post(LOGOUT, headers={"Origin": "http://evil"}, json=None)
    assert cross.status_code == 403


async def test_logout_with_cookie_and_bearer_is_ambiguous(stack: Stack) -> None:
    _, created = await stack.make_session()
    response = await stack.http.post(
        LOGOUT,
        headers=_cookie(created) | _unsafe(created) | {"Authorization": "Bearer x"},
        json=None,
    )
    assert response.status_code == 400 and response.json()["code"] == "ambiguous_credentials"
    assert (await stack.store.get(created.session_id)).is_live  # type: ignore[union-attr]


async def test_no_end_session_endpoint_is_reported_as_failed(stack: Stack) -> None:
    stack.idp.discovery.pop("end_session_endpoint")  # type: ignore[attr-defined]
    _, created = await stack.make_session()
    response = await _logout(stack, created)
    body = response.json()
    assert _schema("logout-result-v1.schema.json").is_valid(body)
    assert body["end_session"] == {"status": "failed", "reason": "no_endpoint"}
    assert "__Host-nebula_logout" not in _set_cookies(response)
    rows = await stack.rows(
        "SELECT end_session_outcome FROM browser_session WHERE id = :i", i=created.session_id
    )
    assert rows == [("failed",)]


# ---- S0005 AC7: the end-session return ----------------------------------------------------------


async def _return(stack: Stack, token: str | None) -> httpx.Response:
    headers = {"Cookie": f"__Host-nebula_logout={token}"} if token else {}
    return await stack.http.get("/auth/end-session/return", headers=headers)


def _logout_token(response: httpx.Response) -> str:
    return _set_cookies(response)["__Host-nebula_logout"].split(";")[0].split("=", 1)[1]


async def test_return_within_two_minutes_records_completed_once(stack: Stack) -> None:
    _, created = await stack.make_session()
    token = _logout_token(await _logout(stack, created))
    back = await _return(stack, token)
    assert back.status_code == 302
    assert back.headers["location"] == f"{ORIGIN}/signed-out?end_session=completed"
    assert "Max-Age=0" in _set_cookies(back)["__Host-nebula_logout"]
    assert len(await _session_events(stack, "end_session_completed")) == 1
    replay = await _return(stack, token)
    assert replay.headers["location"] == f"{ORIGIN}/signed-out"
    assert len(await _session_events(stack, "end_session_completed")) == 1


async def test_a_late_return_is_unconfirmed(stack: Stack) -> None:
    _, created = await stack.make_session()
    token = _logout_token(await _logout(stack, created))
    async with session_scope(stack.factory) as session:
        await session.execute(
            text(
                "UPDATE browser_session SET end_session_requested_at = now() - interval '3 minutes'"
                " WHERE id = :i"
            ),
            {"i": created.session_id},
        )
    back = await _return(stack, token)
    assert back.headers["location"] == f"{ORIGIN}/signed-out?end_session=unconfirmed"
    assert len(await _session_events(stack, "end_session_unconfirmed")) == 1


@pytest.mark.parametrize("token", [None, "forged-" + "x" * 40])
async def test_a_return_without_a_known_cookie_records_nothing(stack: Stack, token: str) -> None:
    back = await _return(stack, token)
    assert back.status_code == 302 and back.headers["location"] == f"{ORIGIN}/signed-out"
    assert await stack.rows("SELECT count(*) FROM session_event") == [(0,)]


async def test_a_browser_that_never_returns_is_swept_to_unconfirmed(stack: Stack) -> None:
    _, gone = await stack.make_session("alice")
    await _logout(stack, gone)
    async with session_scope(stack.factory) as session:
        await session.execute(
            text(
                "UPDATE browser_session SET end_session_requested_at = now() - interval '3 minutes'"
                " WHERE id = :i"
            ),
            {"i": gone.session_id},
        )
    _, other = await stack.make_session("bob")
    assert (await stack.get("/session", other)).status_code == 200  # any session read sweeps
    assert len(await _session_events(stack, "end_session_unconfirmed")) == 1


# ---- S0006 session endpoint ----------------------------------------------------------------------


async def _member(stack: Stack, principal, *, names: bool = True):  # noqa: ANN001, ANN202
    tenant, kb = uuid4(), uuid4()
    await seed_grant(stack.factory, principal, tenant_id=tenant, knowledge_base_id=kb)
    if names:
        async with session_scope(stack.factory) as session:
            await session.execute(
                text("UPDATE tenant SET display_name = 'Acme' WHERE id = :t"), {"t": tenant}
            )
            await session.execute(
                text("UPDATE knowledge_base SET display_name = 'Claims' WHERE id = :k"), {"k": kb}
            )
    return tenant, kb


async def test_the_session_endpoint_returns_the_schema_shape_and_no_token(stack: Stack) -> None:
    principal, created = await stack.make_session()
    tenant, kb = await _member(stack, principal)
    response = await stack.get("/session", created)
    assert response.status_code == 200
    body = response.json()
    errors = [e.message for e in _schema("browser-session-v1.schema.json").iter_errors(body)]
    assert errors == []
    assert body["csrf_token"] == created.csrf_token
    assert body["principal"]["id"] == str(principal) and body["principal"]["kind"] == "USER"
    assert body["memberships"] == [
        {
            "tenant_id": str(tenant),
            "tenant_name": "Acme",
            "knowledge_base_id": str(kb),
            "knowledge_base_name": "Claims",
            "role": "TenantMember",
        }
    ]
    assert body["active_knowledge_base"] is None and body["flags"] == {}
    blob = response.text
    assert make_token(stack.rsa_key, "alice")[:20] not in blob and "RT" not in body.values()
    assert response.headers["cache-control"] == "no-store"
    again = await stack.get("/session", created)  # a second read, a reload, another tab
    assert again.json()["csrf_token"] == body["csrf_token"]


async def test_unnamed_memberships_and_no_memberships(stack: Stack) -> None:
    principal, created = await stack.make_session()
    assert (await stack.get("/session", created)).json()["memberships"] == []
    await _member(stack, principal, names=False)
    member = (await stack.get("/session", created)).json()["memberships"][0]
    assert member["tenant_name"] is None and member["knowledge_base_name"] is None


async def test_session_endpoint_is_cookie_only(stack: Stack) -> None:
    anonymous = await stack.http.get("/session")
    bearer = await stack.http.get(
        "/session", headers={"Authorization": f"Bearer {make_token(stack.rsa_key, 'alice')}"}
    )
    for response in (anonymous, bearer):
        assert response.status_code == 401 and response.json()["code"] == "unauthenticated"
    _, created = await stack.make_session()
    await _age(stack, created.session_id, "31 minutes")
    expired = await stack.get("/session", created)
    assert expired.status_code == 401 and expired.json()["code"] == "session_expired"


async def test_choosing_a_knowledge_base_persists_and_is_checked_against_memberships(
    stack: Stack,
) -> None:
    principal, created = await stack.make_session()
    tenant, kb = await _member(stack, principal)
    headers = _cookie(created) | _unsafe(created)

    def update(value: object) -> dict:
        return {"contract": "active-knowledge-base-update/v1", "active_knowledge_base": value}

    chosen = await stack.http.put(
        "/session/active-knowledge-base",
        headers=headers,
        json=update({"tenant_id": str(tenant), "knowledge_base_id": str(kb)}),
    )
    assert chosen.status_code == 200
    assert chosen.json()["active_knowledge_base"] == {
        "tenant_id": str(tenant),
        "knowledge_base_id": str(kb),
    }
    assert (await stack.get("/session", created)).json()["active_knowledge_base"] is not None
    unchanged = await stack.http.put(  # the same value again records no second event
        "/session/active-knowledge-base",
        headers=headers,
        json=update({"tenant_id": str(tenant), "knowledge_base_id": str(kb)}),
    )
    assert unchanged.status_code == 200
    assert len(await _session_events(stack, "active_knowledge_base_changed")) == 1
    foreign = await stack.http.put(
        "/session/active-knowledge-base",
        headers=headers,
        json=update({"tenant_id": str(uuid4()), "knowledge_base_id": str(uuid4())}),
    )
    assert foreign.status_code == 422 and foreign.json()["code"] == "knowledge_base_not_available"
    assert (await stack.get("/session", created)).json()["active_knowledge_base"][
        "tenant_id"
    ] == str(tenant)
    cleared = await stack.http.put(
        "/session/active-knowledge-base", headers=headers, json=update(None)
    )
    assert cleared.json()["active_knowledge_base"] is None


async def test_changing_the_active_knowledge_base_needs_csrf(stack: Stack) -> None:
    principal, created = await stack.make_session()
    tenant, kb = await _member(stack, principal)
    refused = await stack.http.put(
        "/session/active-knowledge-base",
        headers=_cookie(created) | {"Origin": ORIGIN},
        json={
            "contract": "active-knowledge-base-update/v1",
            "active_knowledge_base": {"tenant_id": str(tenant), "knowledge_base_id": str(kb)},
        },
    )
    assert refused.status_code == 403 and refused.json()["code"] == "csrf_rejected"
    assert (await stack.get("/session", created)).json()["active_knowledge_base"] is None


async def test_a_revoked_membership_changes_the_revision_and_resets_the_active_choice(
    stack: Stack,
) -> None:
    principal, created = await stack.make_session()
    tenant, kb = await _member(stack, principal)
    await stack.http.put(
        "/session/active-knowledge-base",
        headers=_cookie(created) | _unsafe(created),
        json={
            "contract": "active-knowledge-base-update/v1",
            "active_knowledge_base": {"tenant_id": str(tenant), "knowledge_base_id": str(kb)},
        },
    )
    before = (await stack.get("/session", created)).json()
    async with session_scope(stack.factory) as session:
        await session.execute(
            text("UPDATE membership SET revoked_at = now() WHERE principal_id = :p"),
            {"p": principal},
        )
    after = (await stack.get("/session", created)).json()
    assert after["memberships"] == [] and after["active_knowledge_base"] is None
    assert after["grant_revision"] != before["grant_revision"]
    assert len(await _session_events(stack, "active_knowledge_base_changed")) == 2
    # the preference never authorizes: engine authorization is unchanged by it (S0006 AC5)


async def test_a_revision_bump_changes_the_grant_revision(stack: Stack) -> None:
    principal, created = await stack.make_session()
    await _member(stack, principal)
    before = (await stack.get("/session", created)).json()["grant_revision"]
    async with session_scope(stack.factory) as session:
        await session.execute(
            text(
                "UPDATE membership SET grant_revision = grant_revision + 1 WHERE principal_id = :p"
            ),
            {"p": principal},
        )
    assert (await stack.get("/session", created)).json()["grant_revision"] != before


def test_flags_are_re_read_when_the_file_changes(tmp_path: Path) -> None:
    path = tmp_path / "flags.yaml"
    path.write_text("version: 1\nflags:\n  review-panel: true\n")
    reader = FlagReader(path)
    assert reader.read() == {"review-panel": True}
    path.write_text("version: 1\nflags:\n  review-panel: false\n  Bad_Key: true\n  other: 3\n")
    import os

    os.utime(path, ns=(10**18, 10**18 + 1))
    assert reader.read() == {"review-panel": False}  # invalid keys and non-booleans are dropped
    path.write_text("not: [valid")
    os.utime(path, ns=(10**18, 10**18 + 2))
    assert reader.read() == {}
    assert FlagReader(None).read() == {} and FlagReader(tmp_path / "missing").read() == {}
