"""The verified identity of a worker process (F0018-S0009 AC4).

The principal comes from a token of the configured issuer, verified as the API does it.
`BRAIN_WORKER_PRINCIPAL_ID` only cross-checks the result; on its own it proves nothing.
"""

from __future__ import annotations

import os
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID

from brain_domain.principal import Principal, PrincipalKind, PrincipalStatus
from brain_persistence.identity import find_verified
from brain_persistence.runtime_scope import WorkerRuntime
from brain_security.bff.oidc_client import origin_swap
from brain_security.identity_profile import load_identity_profile
from brain_security.service_credentials import (
    ServiceCredentialError,
    ServiceTokenSource,
    load_service_credential,
)
from brain_security.verification import OidcJwksVerifier, VerifiedCredential
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session


class WorkerIdentityError(RuntimeError):
    """The process may not act. The message is a fixed code without any secret."""


def required(environment: Mapping[str, str], name: str) -> str:
    value = environment.get(name)
    if not value:
        raise WorkerIdentityError(f"{name} is required")
    return value


class WorkerIdentity:
    def __init__(self, tokens: ServiceTokenSource, expected: UUID) -> None:
        self._tokens = tokens
        self._expected = expected

    @classmethod
    def from_environment(cls, environment: Mapping[str, str] = os.environ) -> WorkerIdentity:
        profile = load_identity_profile(required(environment, "BRAIN_IDENTITY_PROFILE_PATH"))
        issuer = profile.for_issuer(required(environment, "BRAIN_OIDC_ISSUER"))
        if issuer is None:
            raise WorkerIdentityError("BRAIN_OIDC_ISSUER is not declared in the identity profile")
        backchannel = environment.get("BRAIN_OIDC_BACKCHANNEL_URL") or None
        verifier = OidcJwksVerifier(
            profile=issuer,
            jwks_url=origin_swap(
                issuer.jwks_url or f"{issuer.issuer.rstrip('/')}/jwks/", backchannel
            ),
        )
        try:
            credential = load_service_credential(
                Path(required(environment, "BRAIN_WORKER_CREDENTIAL_FILE"))
            )
            expected = UUID(required(environment, "BRAIN_WORKER_PRINCIPAL_ID"))
        except ServiceCredentialError as exc:
            raise WorkerIdentityError(exc.code) from None
        except ValueError:
            raise WorkerIdentityError("BRAIN_WORKER_PRINCIPAL_ID is not a UUID") from None
        return cls(ServiceTokenSource(credential, verifier, backchannel_url=backchannel), expected)

    def _credential(self) -> VerifiedCredential:
        try:
            return self._tokens.current()
        except ServiceCredentialError as exc:
            raise WorkerIdentityError(exc.code) from None

    def prove(self) -> None:
        """Raise unless the process holds a current token. It is renewed when needed."""
        self._credential()

    def resolve(self, issuer_session: Session) -> Principal:
        """The active service principal of a current token. Call it before each pass:
        without one the worker takes no new work."""
        credential = self._credential()
        principal = find_verified(issuer_session, credential.issuer, credential.subject)
        if (
            principal is None
            or principal.id != self._expected
            or principal.kind is not PrincipalKind.SERVICE
            or principal.status is not PrincipalStatus.ACTIVE
        ):
            raise WorkerIdentityError("worker principal is not the configured service")
        return principal


class WorkerSession:
    """The two worker logins together with the verified identity that uses them."""

    def __init__(self, runtime: WorkerRuntime, identity: WorkerIdentity) -> None:
        self.runtime = runtime
        self.identity = identity
        self.principal = self._resolve()

    @classmethod
    @contextmanager
    def open(cls, environment: Mapping[str, str] = os.environ) -> Iterator[WorkerSession]:
        runtime = WorkerRuntime(
            required(environment, "BRAIN_WORKER_DATABASE_URL"),
            required(environment, "BRAIN_WORKER_ISSUER_DATABASE_URL"),
        )
        try:
            runtime.verify()
            yield cls(runtime, WorkerIdentity.from_environment(environment))
        finally:
            runtime.dispose()

    def _resolve(self) -> Principal:
        with Session(self.runtime.issuer) as session, session.begin():
            return self.identity.resolve(session)

    def scoped(self, scope: tuple[UUID, UUID]) -> Engine:
        """The database of one knowledge base. It needs a current token for every
        transaction, so a job stops soon after the identity provider refuses the worker."""
        return self.runtime.scoped(self.principal.id, scope, self.identity.prove)

    def next(self, consumer: str) -> Engine | None:
        """The database of the next knowledge base with work for `consumer`, or None."""
        self.principal = self._resolve()
        scope = self.runtime.dispatch(self.principal.id, consumer)
        return self.scoped(scope) if scope is not None else None


__all__ = ["WorkerSession", "WorkerIdentity", "WorkerIdentityError", "required"]
