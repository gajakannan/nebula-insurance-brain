from __future__ import annotations

from contextlib import AbstractAsyncContextManager

from fastapi import FastAPI

from brain_api.contract_openapi import install_contract_openapi
from brain_api.errors import install_problem_details_handlers
from brain_api.health import router as health_router
from brain_api.routes.content import router as content_router
from brain_api.routes.facts import router as facts_router
from brain_api.routes.packages import router as packages_router
from brain_api.routes.reviews import router as reviews_router
from brain_api.security_headers import CookieResponseMiddleware, SecurityHeadersMiddleware


def _lifespan(app: FastAPI) -> AbstractAsyncContextManager[None]:
    from brain_api.deps import verify_startup

    return verify_startup(app)


def create_app(*, enable_bff: bool | None = None) -> FastAPI:
    app = FastAPI(
        title="Nebula Insurance Brain API",
        version="0.1.0",
        openapi_url="/openapi.json",
        lifespan=_lifespan,
    )
    install_problem_details_handlers(app)
    app.add_middleware(CookieResponseMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.include_router(health_router)
    app.include_router(reviews_router)
    app.include_router(content_router)
    app.include_router(facts_router)
    app.include_router(packages_router)
    if enable_bff is None:
        from brain_api.deps import settings

        enable_bff = settings.bff_enabled
    if enable_bff:
        from brain_api.routes.auth import router as auth_router
        from brain_api.routes.session import router as session_router

        app.include_router(auth_router)
        app.include_router(session_router)
    install_contract_openapi(app)
    return app


app = create_app()
