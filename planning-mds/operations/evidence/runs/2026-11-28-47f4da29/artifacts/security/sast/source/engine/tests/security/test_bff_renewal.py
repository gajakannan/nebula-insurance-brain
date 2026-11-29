"""F0021-S0003: coalesced renewal and server-enforced session bounds (ADR-0082 D6).

Real HTTP layer and PostgreSQL; the identity provider's token endpoint is scripted."""

from __future__ import annotations

import asyncio
import json

import httpx2 as httpx
import pytest
from brain_persistence import browser_sessions
from brain_persistence.session import session_scope
from engine.tests.security.conftest import make_token
from engine.tests.security.test_bff_cookie_path import (  # noqa: F401  (fixtures)
    Stack,
    _age,
    stack,
)
from sqlalchemy import text

URL = "/reviews/00000000-0000-0000-0000-000000000001"


@pytest.fixture(autouse=True)
def fast_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("brain_api.renewal.RETRY_DELAY_SECONDS", 0.01)


def _grant(stack: Stack, *, refresh: str = "RT2", sub: str = "alice") -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "access_token": make_token(stack.rsa_key, sub),
            "refresh_token": refresh,
            "expires_in": 300,
        },
    )


async def _near_expiry(stack: Stack, session_id: object) -> None:
    async with session_scope(stack.factory) as session:
        await session.execute(
            text(
                "UPDATE browser_session SET access_expires_at = now() + interval '30 seconds' "
                "WHERE id = :i"
            ),
            {"i": session_id},
        )


async def _row(stack: Stack, session_id: object) -> dict:
    rows = await stack.rows(
        "SELECT renewal_count, end_reason, absolute_expires_at FROM browser_session WHERE id = :i",
        i=session_id,
    )
    return dict(zip(("renewals", "end_reason", "absolute"), rows[0], strict=True))


async def test_a_session_with_a_fresh_token_makes_no_idp_call(stack: Stack) -> None:
    _, created = await stack.make_session()
    assert (await stack.get(URL, created)).status_code in {200, 404}
    assert stack.idp.token_calls == []  # type: ignore[attr-defined]


async def test_renewal_replaces_the_tokens_and_keeps_csrf_and_the_absolute_deadline(
    stack: Stack,
) -> None:
    _, created = await stack.make_session()
    before = await _row(stack, created.session_id)
    await _near_expiry(stack, created.session_id)
    stack.idp.script = [_grant(stack)]  # type: ignore[attr-defined]
    response = await stack.get(URL, created)
    assert response.status_code != 401
    calls = stack.idp.token_calls  # type: ignore[attr-defined]
    assert len(calls) == 1 and calls[0]["grant_type"] == ["refresh_token"]
    assert calls[0]["refresh_token"] == ["RT"]
    after = await _row(stack, created.session_id)
    assert after["renewals"] == 1 and after["absolute"] == before["absolute"]
    record = await stack.store.get(created.session_id)
    bundle = json.loads(
        stack.store._cipher.decrypt(  # noqa: SLF001
            record.token_ciphertext, row_id=record.id, key_id=record.key_id, purpose="tokens"
        )
    )
    assert bundle["refresh_token"] == "RT2"  # the rotated token replaced the old one
    assert stack.store.csrf_token(record) == created.csrf_token  # the page's token still works
    assert (await stack.rows("SELECT count(*) FROM session_event WHERE event_type='renewed'")) == [
        (1,)
    ]


async def test_a_burst_of_requests_makes_one_upstream_grant(stack: Stack) -> None:
    _, created = await stack.make_session()
    await _near_expiry(stack, created.session_id)
    stack.idp.script = [_grant(stack)]  # type: ignore[attr-defined]
    responses = await asyncio.gather(*[stack.get(URL, created) for _ in range(12)])
    assert all(r.status_code != 401 for r in responses)
    assert len(stack.idp.token_calls) == 1  # type: ignore[attr-defined]
    assert (await _row(stack, created.session_id))["renewals"] == 1


@pytest.mark.parametrize(
    "step",
    [
        httpx.Response(400, json={"error": "invalid_grant"}),
        httpx.Response(401, json={"error": "invalid_client"}),
        httpx.Response(200, json={"access_token": "not-a-jwt", "expires_in": 300}),
    ],
)
async def test_a_failed_renewal_ends_the_session_without_retry(
    stack: Stack, step: httpx.Response
) -> None:
    _, created = await stack.make_session()
    await _near_expiry(stack, created.session_id)
    stack.idp.script = [step]  # type: ignore[attr-defined]
    response = await stack.get(URL, created)
    assert response.status_code == 401 and response.json()["code"] == "session_expired"
    assert len(stack.idp.token_calls) == 1  # type: ignore[attr-defined]
    assert (await _row(stack, created.session_id))["end_reason"] == "renewal_failed"
    events = await stack.events()
    assert [e["reason_code"] for e in events] == ["renewal_failed"]
    assert events[0]["session_id"] == str(created.session_id)
    again = await stack.get(URL, created)  # another tab: the same recoverable outcome
    assert again.status_code == 401 and again.json()["code"] == "session_expired"
    assert len(stack.idp.token_calls) == 1  # type: ignore[attr-defined]


async def test_one_retry_for_a_server_error_then_success(stack: Stack) -> None:
    _, created = await stack.make_session()
    await _near_expiry(stack, created.session_id)
    stack.idp.script = [httpx.Response(503), _grant(stack)]  # type: ignore[attr-defined]
    assert (await stack.get(URL, created)).status_code != 401
    assert len(stack.idp.token_calls) == 2  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    "steps",
    [
        [httpx.Response(503), httpx.Response(502)],
        [httpx.ConnectError("down"), httpx.ConnectError("down")],
    ],
)
async def test_an_exhausted_retry_ends_the_session(stack: Stack, steps: list) -> None:
    _, created = await stack.make_session()
    await _near_expiry(stack, created.session_id)
    stack.idp.script = list(steps)  # type: ignore[attr-defined]
    response = await stack.get(URL, created)
    assert response.status_code == 401 and response.json()["code"] == "session_expired"
    assert len(stack.idp.token_calls) == 2  # type: ignore[attr-defined]  # one retry
    assert (await _row(stack, created.session_id))["end_reason"] == "renewal_failed"


async def test_a_waiter_that_finds_the_session_ended_gets_session_expired(stack: Stack) -> None:
    _, created = await stack.make_session()
    await _near_expiry(stack, created.session_id)
    async with stack.store.renewal_lock(created.session_id) as locked:
        task = asyncio.create_task(stack.get(URL, created))
        await asyncio.sleep(0.3)  # the request is now waiting on the row lock
        await locked.end("renewal_failed", trace_id="t")
    response = await task
    assert response.status_code == 401 and response.json()["code"] == "session_expired"
    assert stack.idp.token_calls == []  # type: ignore[attr-defined]


async def test_a_lock_timeout_is_a_503_and_never_unauthenticated(
    stack: Stack, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(browser_sessions, "RENEWAL_LOCK_TIMEOUT_MS", 200)
    _, created = await stack.make_session()
    await _near_expiry(stack, created.session_id)
    async with stack.store.renewal_lock(created.session_id):
        response = await stack.get(URL, created)
    assert response.status_code == 503 and response.json()["code"] == "unavailable"
    record = await stack.store.get(created.session_id)
    assert record is not None and record.is_live
    assert "unauthenticated" not in response.text and await stack.reasons() == []


async def test_no_renewal_is_attempted_after_the_absolute_deadline(stack: Stack) -> None:
    _, created = await stack.make_session()
    await _near_expiry(stack, created.session_id)
    await _age(stack, created.session_id, "481 minutes")
    response = await stack.get(URL, created)
    assert response.status_code == 401 and response.json()["code"] == "session_expired"
    assert stack.idp.token_calls == []  # type: ignore[attr-defined]
    assert (await _row(stack, created.session_id))["end_reason"] == "absolute_timeout"
