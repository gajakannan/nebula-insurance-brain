import asyncio, json, os, sys
from urllib.parse import parse_qs, urlsplit
import httpx2 as httpx
from sqlalchemy import text
from brain_api.app import create_app
from brain_api.bff import Bff
from brain_api.config import Settings
from brain_api.deps import get_bff, get_credential_verifier, get_db_session, get_identity_profile, get_session_factory
from brain_persistence.browser_sessions import BrowserSessionStore
from brain_persistence.session import make_engine, make_session_factory, session_scope
from brain_security.bff.oidc_client import OidcClient
from brain_security.bff.return_routes import ReturnRouteAllowlist
from brain_security.bff.token_crypto import KeyRing, TokenCipher
from brain_security.identity_profile import load_identity_profile
from brain_security.verification import OidcJwksVerifier

ISSUER = "http://localhost:9010/application/o/brain/"; BACK = "http://host.docker.internal:9010"; ORIGIN = "http://localhost:5173"
PHASE = sys.argv[1]

async def main():
    engine = make_engine(os.environ["BRAIN_DATABASE_URL"]); factory = make_session_factory(engine)
    settings = Settings(database_url="x", oidc_issuer=ISSUER, oidc_audience="brain", casbin_model_path="x", casbin_policy_path="x",
        identity_profile_path="x", public_origin=ORIGIN, oidc_client_secret="brain-dev-client-secret", oidc_backchannel_url=BACK,
        session_keys=KeyRing.parse(os.environ["BRAIN_SESSION_KEYS"]))
    profile = load_identity_profile("config/authx-identity-profile.yaml")
    oidc = OidcClient(issuer=ISSUER, client_id="brain", client_secret="brain-dev-client-secret",
                      redirect_uri=f"{ORIGIN}/api/auth/callback", backchannel_url=BACK)
    bff = Bff(settings=settings, store=BrowserSessionStore(factory, TokenCipher(settings.session_keys)), oidc=oidc,
              return_routes=ReturnRouteAllowlist(["^/$"]))
    app = create_app(enable_bff=True)
    async def db():
        async with session_scope(factory) as s: yield s
    verifier = OidcJwksVerifier(profile=profile.for_issuer(ISSUER), jwks_url=BACK + "/application/o/brain/jwks/")
    app.dependency_overrides.update({get_bff: lambda: bff, get_db_session: db, get_session_factory: lambda: factory,
        get_credential_verifier: lambda: verifier, get_identity_profile: lambda: profile})
    c = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    if PHASE == "1":
        r = await c.get("/auth/login", params={"return_to": "/"})
        assert r.status_code == 302, r.text
        binding = next(x for x in r.headers.get_list("set-cookie") if x.startswith("__Host-nebula_login=")).split(";")[0].split("=", 1)[1]
        print(json.dumps({"authorize": r.headers["location"], "binding": binding}))
    else:
        cb = json.loads(sys.stdin.read())["callback"]; q = parse_qs(urlsplit(cb).query)
        resp = await c.get("/auth/callback", params={"code": q["code"][0], "state": q["state"][0]},
                           cookies={"__Host-nebula_login": json.loads(open("/tmp/p1.json").read())["binding"]})
        print("callback ->", resp.status_code, resp.headers.get("location"))
        print("session cookie set:", any(x.startswith("__Host-nebula_session=") for x in resp.headers.get_list("set-cookie")))
        async with session_scope(factory) as s:
            rows = (await s.execute(text("select p.subject, bs.display_name, bs.renewal_count, bs.token_ciphertext is not null, bs.access_expires_at is not null from browser_session bs join principal p on p.id=bs.principal_id"))).all()
            ev = (await s.execute(text("select reason_code from authentication_event"))).all()
        print("sessions:", [tuple(r) for r in rows], "| auth events:", [r[0] for r in ev])
        ok = resp.status_code == 302 and resp.headers["location"] == f"{ORIGIN}/" and len(rows) == 1 and not ev
        print("REAL AUTHENTIK SMOKE:", "PASS" if ok else "FAIL")
    await engine.dispose()
asyncio.run(main())
