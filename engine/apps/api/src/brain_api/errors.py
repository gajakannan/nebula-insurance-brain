from __future__ import annotations

import logging
import uuid
from typing import Any

from brain_content.manifest import ArtifactVersionUnsupported
from brain_content.validation import ArtifactIntegrityError
from brain_contracts.schema_runtime import ContractError
from brain_security.execution import AuthorizationDenied, AuthorizationUnavailable
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from brain_api.security_headers import SECURITY_HEADERS

logger = logging.getLogger(__name__)


class ProblemDetails(BaseModel):
    """RFC 9457 problem details. `traceId` is the sole camelCase member,
    required verbatim by the framework's API contract validator."""

    type: str
    title: str
    status: int
    detail: str | None = None
    instance: str | None = None
    code: str
    traceId: str


class BrainError(Exception):
    """Base class for domain/application errors mapped to ProblemDetails."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    code: str = "internal_error"
    title: str = "Internal Server Error"
    headers: dict[str, str] | None = None
    extra: dict[str, Any] | None = None

    def __init__(self, detail: str | None = None) -> None:
        super().__init__(detail or self.title)
        self.detail = detail


class NotFoundError(BrainError):
    """Resource absent or access denied — indistinguishable to the caller (F0001-S0006
    logic flow step 5: denied reads are reported as 404, never 403)."""

    status_code = status.HTTP_404_NOT_FOUND
    code = "not_found"
    title = "Not Found"


class UnprocessableError(BrainError):
    """Event cannot be mapped to a review item or reviewer principal."""

    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    code = "unprocessable"
    title = "Unprocessable"


class AssertionIneligibleApiError(UnprocessableError):
    code = "ASSERTION_INELIGIBLE"
    title = "Assertion Ineligible"


class FactAnswerRejectedApiError(UnprocessableError):
    """F0007 (ADR-0077 D5): an identity-v1 slot refused the answer carrier. `code` is
    the lowercase reason; the response carries no detail text."""

    title = "Fact Answer Rejected"

    def __init__(self, code: str) -> None:
        super().__init__(None)
        self.code = code


class TemporalRejectedApiError(UnprocessableError):
    """F0008 (ADR-0078): a fact-temporal/v1 refusal. `code` is the lowercase
    reason; the response carries no detail text and nothing was written."""

    title = "Temporal Commit Rejected"

    def __init__(self, code: str) -> None:
        super().__init__(None)
        self.code = code


class TemporalBlockUnsupportedApiError(BrainError):
    """A fact-temporal/v1 block was sent to a legacy pilot slot, which keeps the
    pilot request shape (ADR-0078 D1)."""

    status_code = status.HTTP_400_BAD_REQUEST
    code = "invalid_request"
    title = "Invalid Request"


class InvalidRangeApiError(BrainError):
    """Empty or null `valid` range on a commit proposal (F0001-S0005)."""

    status_code = status.HTTP_400_BAD_REQUEST
    code = "invalid_range"
    title = "Invalid Range"


class StaleVersionApiError(BrainError):
    """`expected_current_version_id` no longer matches the slot's current
    version(s) — the optimistic-concurrency half of F0001-S0005."""

    status_code = status.HTTP_409_CONFLICT
    code = "stale_version"
    title = "Stale Version"


class ConcurrentCommitApiError(BrainError):
    """The database-level GiST exclusion constraint fired — a concurrent commit
    on the same slot won the race after the row lock was released."""

    status_code = status.HTTP_409_CONFLICT
    code = "concurrent_commit"
    title = "Concurrent Commit"


class TemporalConflictApiError(BrainError):
    """F0008 (ADR-0078 D6): the exclusion constraint (`23P01`) refused an
    overlapping version. Retryable; the unit of work wrote no row."""

    status_code = status.HTTP_409_CONFLICT
    code = "temporal_conflict"
    title = "Temporal Conflict"


class IdempotencyMismatchApiError(BrainError):
    """F0018: the key was already used for a different proposal; nothing was written."""

    status_code = status.HTTP_409_CONFLICT
    code = "idempotency_payload_mismatch"
    title = "Idempotency Key Reused"


class SourceBasisStaleApiError(BrainError):
    """F0018: a supplied basis value is not current. `current_basis` holds identifiers and
    versions only, and is returned only after every submit authorization check."""

    status_code = status.HTTP_409_CONFLICT
    code = "source_basis_stale"
    title = "Source Basis Stale"

    def __init__(self, current_basis: dict[str, Any]) -> None:
        super().__init__(None)
        self.extra = {"current_basis": current_basis}


class CommitRefusedApiError(BrainError):
    """F0018: any other classified refusal: its stable code and status, no detail."""

    title = "Commit Refused"

    def __init__(self, code: str, status_code: int) -> None:
        super().__init__(None)
        self.code = code
        self.status_code = status_code


class ServiceUnavailableError(BrainError):
    """Current authority, identity or durable audit storage is unavailable
    (F0002-S0006). Sanitized: no reason, tenant, KB or resource detail."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    code = "unavailable"
    title = "Service Unavailable"


class BadRequestError(BrainError):
    """A malformed request parameter (F0021 BFF routes). Sanitized: no echo of the value."""

    status_code = status.HTTP_400_BAD_REQUEST
    code = "invalid_request"
    title = "Invalid Request"


class SessionExpiredError(BrainError):
    """The browser session ended by timeout or failed renewal; recoverable by signing in again
    without losing work (ADR-0082 D5 step 3). The internal reason is never disclosed."""

    status_code = status.HTTP_401_UNAUTHORIZED
    code = "session_expired"
    title = "Session Expired"


class CsrfRejectedError(BrainError):
    """A cookie-authenticated state change that did not prove it came from the Nebula page.
    The cause is recorded in the authentication event only."""

    status_code = status.HTTP_403_FORBIDDEN
    code = "csrf_rejected"
    title = "Request Refused"


class AmbiguousCredentialsError(BadRequestError):
    """A session cookie together with an `Authorization` header (ADR-0082 D5 step 1)."""

    code = "ambiguous_credentials"
    title = "Ambiguous Credentials"


class RateLimitedError(BrainError):
    """Too many rejected credentials from one client in the window (ADR-0082 D9)."""

    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    code = "rate_limited"
    title = "Too Many Requests"

    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(None)
        self.retry_after_seconds = retry_after_seconds
        self.headers = {"Retry-After": str(retry_after_seconds)}


class KnowledgeBaseNotAvailableError(BrainError):
    """The requested active knowledge base is not a current membership; the stored value is
    unchanged (F0021-S0006 AC4). It never says which part of the pair was wrong."""

    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    code = "knowledge_base_not_available"
    title = "Knowledge Base Not Available"


class IdpUnavailableError(ServiceUnavailableError):
    """The identity provider cannot be reached for sign-in (ADR-0082 D5); the shell shows
    "sign-in unavailable". No upstream detail is returned."""

    code = "idp_unavailable"
    title = "Sign-in Unavailable"


class ContentUnavailableError(ServiceUnavailableError):
    code = "CONTENT_UNAVAILABLE"


def _problem_response(
    *,
    status_code: int,
    title: str,
    code: str,
    detail: str | None,
    instance: str | None,
    trace_id: str | None = None,
    headers: dict[str, str] | None = None,
    extra: dict[str, Any] | None = None,
) -> JSONResponse:
    problem = ProblemDetails(
        type="about:blank",
        title=title,
        status=status_code,
        detail=detail,
        instance=instance,
        code=code,
        traceId=trace_id or str(uuid.uuid4()),
    )
    return JSONResponse(
        status_code=status_code,
        # An extended problem follows its own contract, which has no null members.
        content={**problem.model_dump(mode="json", exclude_none=True), **extra}
        if extra
        else problem.model_dump(mode="json"),
        media_type="application/problem+json",
        headers=headers,
    )


def install_problem_details_handlers(app: FastAPI) -> None:
    """Map BrainError subclasses and request-validation failures to ProblemDetails."""

    @app.exception_handler(ContractError)
    async def _handle_contract_invariant(request: Request, exc: ContractError) -> JSONResponse:
        # Normalized-carrier failures are internal build/invariant faults. The
        # response contains neither instance data nor diagnostic pointers; the
        # server log carries only fixed codes and trusted schema coordinates,
        # keyed by the same traceId the client receives.
        trace_id = str(uuid.uuid4())
        logger.error(
            "contract_invariant_failed",
            extra={
                "trace_id": trace_id,
                "contract_code": exc.issue.code,
                "contract_id": exc.issue.contract_id,
                "schema_pointer": exc.issue.schema_pointer,
                "method": request.method,
                "path": request.url.path,
            },
        )
        return _problem_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            title="Internal Server Error",
            code="contract_invariant_failed",
            detail=None,
            instance=None,
            trace_id=trace_id,
        )

    @app.exception_handler(ArtifactIntegrityError)
    @app.exception_handler(ArtifactVersionUnsupported)
    async def _handle_content_integrity(request: Request, exc: Exception) -> JSONResponse:
        return _problem_response(
            status_code=status.HTTP_409_CONFLICT,
            title="Content Integrity Conflict",
            code=(
                "ARTIFACT_VERSION_UNSUPPORTED"
                if isinstance(exc, ArtifactVersionUnsupported)
                else "ARTIFACT_INTEGRITY"
            ),
            detail=None,
            instance=None,
        )

    @app.exception_handler(BrainError)
    async def _handle_brain_error(request: Request, exc: BrainError) -> JSONResponse:
        return _problem_response(
            status_code=exc.status_code,
            title=exc.title,
            code=exc.code,
            detail=exc.detail,
            instance=str(request.url.path),
            headers=exc.headers,
            extra=exc.extra,
        )

    @app.exception_handler(AuthorizationDenied)
    async def _handle_denied(request: Request, exc: AuthorizationDenied) -> JSONResponse:
        # Denied and nonexistent resources are indistinguishable; the reason code
        # lives only in the durable decision audit (S0004 AC7).
        return _problem_response(
            status_code=NotFoundError.status_code,
            title=NotFoundError.title,
            code=NotFoundError.code,
            detail=None,
            instance=str(request.url.path),
        )

    @app.exception_handler(AuthorizationUnavailable)
    async def _handle_unavailable(request: Request, exc: AuthorizationUnavailable) -> JSONResponse:
        return _problem_response(
            status_code=ServiceUnavailableError.status_code,
            title=ServiceUnavailableError.title,
            code=ServiceUnavailableError.code,
            detail=None,
            instance=str(request.url.path),
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        # Starlette answers unhandled exceptions outside user middleware, so this
        # response carries the baseline security headers itself (SEC-03). No
        # exception text crosses to the client. The server log records only the
        # exception class, never its message: database errors can quote rows.
        trace_id = str(uuid.uuid4())
        logger.error(
            "internal_error",
            extra={
                "trace_id": trace_id,
                "error_type": type(exc).__name__,
                "method": request.method,
                "path": request.url.path,
            },
        )
        response = _problem_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            title="Internal Server Error",
            code="internal_error",
            detail=None,
            instance=None,
            trace_id=trace_id,
        )
        response.headers.update(SECURITY_HEADERS)
        return response

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # The content and F0014 package routes document a sanitized 400 for malformed
        # input (brain-api.yaml): no validation detail and no echoed path (ARC-F14-02).
        if request.url.path.startswith("/content/"):
            return _problem_response(
                status_code=status.HTTP_400_BAD_REQUEST,
                title="Invalid Content Request",
                code="invalid_request",
                detail=None,
                instance=None,
            )
        if request.url.path.startswith("/packages/"):
            return _problem_response(
                status_code=status.HTTP_400_BAD_REQUEST,
                title="Invalid Package Request",
                code="invalid_request",
                detail=None,
                instance=None,
            )
        return _problem_response(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            title="Request Validation Failed",
            code="validation_error",
            detail=str(exc.errors()),
            instance=str(request.url.path),
        )
