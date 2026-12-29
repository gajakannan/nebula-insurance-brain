"""HTTP-layer proof for F0001-S0005's `/facts` routes. `canonical_fact_version`
only exists against real Postgres (`tstzrange` + gist exclusion constraint), so
unlike `test_reviews.py`/`test_content.py`'s sqlite fixture, this runs against
the live compose Postgres — skipped, not failed, when it isn't reachable.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import httpx2 as httpx
import jwt
import pytest
import pytest_asyncio
from brain_domain.authx import PilotRole
from brain_domain.principal import PrincipalKind
from brain_persistence.session import make_engine, make_session_factory, session_scope
from brain_security.identity_profile import IdentityProfile, IssuerProfile
from brain_security.verification import VerifiedCredential, decode_verified
from brain_testing import fixtures, runtime_roles
from brain_testing.commits import CommitGovernance
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt import PyJWK
from sqlalchemy import text

from brain_api.app import create_app
from brain_api.deps import (
    get_credential_verifier,
    get_db_session,
    get_identity_profile,
    get_session_factory,
)

ISSUER = "https://authentik.local/application/o/brain/"
AUDIENCE = "brain"
ISSUER_PROFILE = IssuerProfile(
    issuer=ISSUER, audiences=frozenset({AUDIENCE}), human_clients=frozenset({"brain"})
)
IDENTITY_PROFILE = IdentityProfile((ISSUER_PROFILE,))
POLICIES = Path(__file__).resolve().parents[4] / "planning-mds" / "security" / "policies"


def _database_url() -> str:
    """The administrator of the disposable test database; the app has its own logins."""
    url = os.environ.get("BRAIN_TEST_POSTGRES_URL", "postgresql://brain:brain@localhost:5432/brain")
    return "postgresql+asyncpg://" + url.split("://", 1)[1]


@pytest.fixture(scope="module")
def rsa_key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _make_token(rsa_key: rsa.RSAPrivateKey, subject: str) -> str:
    now = datetime.now(UTC)
    claims = {
        "iss": ISSUER,
        "sub": subject,
        "aud": AUDIENCE,
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "azp": "brain",
    }
    return jwt.encode(claims, rsa_key, algorithm="RS256", headers={"kid": "test-key-1"})


class _FakeVerifier:
    def __init__(self, rsa_key: rsa.RSAPrivateKey) -> None:
        self._rsa_key = rsa_key

    async def verify(self, bearer_token: str) -> VerifiedCredential:
        import json

        signing_key = PyJWK.from_json(
            json.dumps(
                {
                    "kty": "RSA",
                    "kid": "test-key-1",
                    "n": jwt.utils.to_base64url_uint(
                        self._rsa_key.public_key().public_numbers().n
                    ).decode(),
                    "e": jwt.utils.to_base64url_uint(
                        self._rsa_key.public_key().public_numbers().e
                    ).decode(),
                }
            ),
            algorithm="RS256",
        )
        return decode_verified(bearer_token, signing_key.key, ISSUER_PROFILE, key_id="test-key-1")


@pytest_asyncio.fixture
async def client(rsa_key: rsa.RSAPrivateKey):
    engine = make_engine(_database_url())
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001 - any connection failure means "skip"
        await engine.dispose()
        pytest.skip(f"Postgres not reachable at {_database_url()}: {exc}")
    session_factory = make_session_factory(engine)
    async with session_scope(session_factory) as session:
        await session.run_sync(
            fixtures.activate_policy, POLICIES / "model.conf", POLICIES / "policy.csv"
        )

    app = create_app()

    # The routes run as production does: `brain_app` for protected data, its issuer for
    # identity. The administrator above only seeds and inspects.
    pools = runtime_roles.runtime(_database_url(), "brain_app")
    await pools.verify()

    async def override_get_db_session():
        async with pools.session() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_get_db_session
    app.dependency_overrides[get_credential_verifier] = lambda: _FakeVerifier(rsa_key)
    app.dependency_overrides[get_identity_profile] = lambda: IDENTITY_PROFILE
    app.dependency_overrides[get_session_factory] = lambda: pools.identities

    # A synchronous `TestClient` runs the ASGI app on a separate thread's event
    # loop (via an anyio portal); asyncpg's connections are bound tightly to the
    # loop that created them and break across that thread boundary. An async
    # httpx client run on this same test's event loop avoids that entirely.
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as test_client:
        test_client.session_factory = session_factory  # type: ignore[attr-defined]
        yield test_client
    await pools.dispose()

    async with session_factory() as session:
        # F0008 (ADR-0078 D5): the version and change tables refuse TRUNCATE.
        # Test cleanup alone bypasses that as a superuser; app roles cannot.
        await session.execute(text("SET LOCAL session_replication_role = replica"))
        await session.execute(
            text(
                "TRUNCATE TABLE outbox_event, canonical_fact_change, canonical_fact_version, "
                "canonical_commit, resource_access, fact_slot, membership, external_identity, "
                "principal_authority, principal, entity_identity, knowledge_base, workspace, "
                "tenant, policy_release_pointer, policy_release CASCADE"
            )
        )
        await session.commit()
    await engine.dispose()


async def _seed_user(session_factory, *, subject, tenant_id, kb_id, role, kind=PrincipalKind.USER):
    async with session_scope(session_factory) as session:

        def seed(s):
            principal = fixtures.seed_principal(s, issuer=ISSUER, subject=subject, kind=kind)
            fixtures.seed_grant(s, principal.id, tenant_id, kb_id, PilotRole(role))
            return principal.id

        return await session.run_sync(seed)


async def _seed_fact_slot(session_factory, *, tenant_id, kb_id) -> object:
    async with session_scope(session_factory) as session:
        return await session.run_sync(lambda s: fixtures.seed_fact_slot(s, tenant_id, kb_id))


async def _governed(client, slot_id, principal_id, body) -> dict:
    """F0018: an attested source, an active policy and the commit ceiling."""
    governance = CommitGovernance(client.session_factory.kw["bind"])
    principal = SimpleNamespace(id=principal_id)
    return await governance.govern(principal, slot_id, {**body, "evidence_refs": []})


async def _seed_service_principal(session_factory, *, tenant_id, kb_id, subject: str) -> object:
    return await _seed_user(
        session_factory,
        subject=subject,
        tenant_id=tenant_id,
        kb_id=kb_id,
        role="ServicePrincipal",
        kind=PrincipalKind.SERVICE,
    )


async def test_commit_then_get_round_trips_through_http(client, rsa_key: rsa.RSAPrivateKey) -> None:
    tenant_id, kb_id = uuid4(), uuid4()
    slot_id = await _seed_fact_slot(client.session_factory, tenant_id=tenant_id, kb_id=kb_id)
    principal_id = await _seed_service_principal(
        client.session_factory, tenant_id=tenant_id, kb_id=kb_id, subject="svc-http"
    )
    token = _make_token(rsa_key, subject="svc-http")
    headers = {"Authorization": f"Bearer {token}"}

    commit_response = await client.post(
        f"/facts/{slot_id}/commits",
        headers=headers,
        json=await _governed(
            client,
            slot_id,
            principal_id,
            {
                "value": {"amount": "2000000.00"},
                "valid_from": "2026-01-01T00:00:00Z",
                "evidence_refs": [str(uuid4())],
                "source_received_at": "2026-01-10T00:00:00Z",
                "artifact_created_at": "2026-01-10T00:00:00Z",
                "assertion_created_at": "2026-01-10T00:00:00Z",
                "idempotency_key": "commit-http-0001",
            },
        ),
    )
    assert commit_response.status_code == 201
    body = commit_response.json()
    assert len(body["fact_version_ids"]) == 1

    get_response = await client.get(
        f"/facts/{slot_id}", headers=headers, params={"validAsOf": "2026-06-01T00:00:00Z"}
    )
    assert get_response.status_code == 200
    assert get_response.json()["value"] == {"amount": "2000000.00"}


async def test_commit_with_empty_range_returns_400(client, rsa_key: rsa.RSAPrivateKey) -> None:
    tenant_id, kb_id = uuid4(), uuid4()
    slot_id = await _seed_fact_slot(client.session_factory, tenant_id=tenant_id, kb_id=kb_id)
    principal_id = await _seed_service_principal(
        client.session_factory, tenant_id=tenant_id, kb_id=kb_id, subject="svc-invalid-range"
    )
    token = _make_token(rsa_key, subject="svc-invalid-range")
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.post(
        f"/facts/{slot_id}/commits",
        headers=headers,
        json=await _governed(
            client,
            slot_id,
            principal_id,
            {
                "value": {"amount": "1"},
                "valid_from": "2026-06-01T00:00:00Z",
                "valid_to": "2026-06-01T00:00:00Z",
                "evidence_refs": [str(uuid4())],
                "source_received_at": "2026-01-10T00:00:00Z",
                "artifact_created_at": "2026-01-10T00:00:00Z",
                "assertion_created_at": "2026-01-10T00:00:00Z",
                "idempotency_key": "commit-http-0002",
            },
        ),
    )

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_range"


async def test_commit_with_stale_expected_version_returns_409(
    client, rsa_key: rsa.RSAPrivateKey
) -> None:
    tenant_id, kb_id = uuid4(), uuid4()
    slot_id = await _seed_fact_slot(client.session_factory, tenant_id=tenant_id, kb_id=kb_id)
    principal_id = await _seed_service_principal(
        client.session_factory, tenant_id=tenant_id, kb_id=kb_id, subject="svc-stale"
    )
    token = _make_token(rsa_key, subject="svc-stale")
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.post(
        f"/facts/{slot_id}/commits",
        headers=headers,
        json=await _governed(
            client,
            slot_id,
            principal_id,
            {
                "value": {"amount": "1"},
                "valid_from": "2026-01-01T00:00:00Z",
                "evidence_refs": [str(uuid4())],
                "source_received_at": "2026-01-10T00:00:00Z",
                "artifact_created_at": "2026-01-10T00:00:00Z",
                "assertion_created_at": "2026-01-10T00:00:00Z",
                "expected_current_version_id": str(uuid4()),
                "idempotency_key": "commit-http-0003",
            },
        ),
    )

    assert response.status_code == 409
    assert response.json()["code"] == "stale_version"


async def test_get_fact_for_slot_without_membership_is_404(
    client, rsa_key: rsa.RSAPrivateKey
) -> None:
    tenant_id, kb_id = uuid4(), uuid4()
    slot_id = await _seed_fact_slot(client.session_factory, tenant_id=tenant_id, kb_id=kb_id)
    token = _make_token(rsa_key, subject="stranger")

    response = await client.get(f"/facts/{slot_id}", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 404
