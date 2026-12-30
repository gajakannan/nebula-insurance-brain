"""Runtime composition of the operator CLI (F0018).

The token is verified and the principal resolved exactly as the API does it. Storage
failures become one stable code: a database message can quote the failing row.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path

from brain_commits.commands import OperatorCommandRunner
from brain_domain.commits import OperatorRefused
from brain_domain.principal import Principal, PrincipalKind
from brain_security.identity_profile import load_identity_profile
from brain_security.principals import PrincipalResolver
from brain_security.service_credentials import ServiceCredentialError, read_private_file
from brain_security.verification import CredentialError, OidcJwksVerifier
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from brain_persistence.identity import SqlAlchemyIdentityRepository
from brain_persistence.operator_commands import SqlAlchemyOperatorStore
from brain_persistence.runtime_scope import AsyncRuntime, RuntimeScopeError


def _required(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise OperatorRefused("configuration_missing")
    return value


def _runtime() -> AsyncRuntime:
    data, issuer = (
        _required("BRAIN_OPERATOR_DATABASE_URL"),
        _required("BRAIN_OPERATOR_ISSUER_DATABASE_URL"),
    )
    try:
        return AsyncRuntime("brain_operator", data, issuer)
    except RuntimeScopeError:
        raise OperatorRefused("configuration_invalid") from None


class _KnownIdentities(SqlAlchemyIdentityRepository):
    """Only the API may create an identity; an unknown operator is not authenticated."""

    async def resolve_or_create(self, issuer: str, subject: str, kind: PrincipalKind) -> Principal:
        raise CredentialError("unsupported_token_type", "client not provisioned")


@asynccontextmanager
async def compose(token_file: Path) -> AsyncIterator[tuple[OperatorCommandRunner, Principal]]:
    """No default DSN: both operator logins are always stated explicitly."""
    runtime = _runtime()
    try:
        profile = load_identity_profile(_required("BRAIN_IDENTITY_PROFILE_PATH"))
        issuer = profile.for_issuer(_required("BRAIN_OIDC_ISSUER"))
        if issuer is None:
            raise CredentialError("wrong_issuer")
        token = read_private_file(token_file).strip()
        credential = await OidcJwksVerifier(profile=issuer).verify(token)
        await runtime.verify()
        async with runtime.identities() as identities:
            principal = await PrincipalResolver(_KnownIdentities(identities), profile).resolve(
                credential
            )
        async with runtime.session() as session:
            yield (
                OperatorCommandRunner(SqlAlchemyOperatorStore(session), lambda: datetime.now(UTC)),
                principal,
            )
    except RuntimeScopeError:
        raise OperatorRefused("configuration_invalid") from None
    except (CredentialError, ServiceCredentialError):
        raise OperatorRefused("unauthenticated") from None
    except IntegrityError:
        raise OperatorRefused("conflict") from None
    except SQLAlchemyError:
        raise OperatorRefused("unavailable") from None
    finally:
        await runtime.dispose()
