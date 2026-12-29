"""F0018 G3: dynamic probes of the running API with its real database logins (DAST class).

Starts uvicorn with `brain_app` and `brain_app_issuer`, and a throwaway local token issuer.
Every operation of the served OpenAPI is called without a token, with forged tokens and with
a valid token of a person who holds no grant. Then hostile inputs go to the commit route.
Run it in the engine image; BRAIN_DATABASE_URL and BRAIN_ISSUER_DATABASE_URL are required.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from uuid import uuid4

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

API, IDP = "http://127.0.0.1:18100", "http://127.0.0.1:18200"
key, other = (rsa.generate_private_key(65537, 2048) for _ in range(2))
jwk = {**json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())), "kid": "k1", "alg": "RS256", "use": "sig"}
LEAKS = re.compile(r"Traceback|sqlalchemy|asyncpg|psycopg|brain_guard|SELECT |INSERT |/app/|/opt/", re.I)
failures, seen, LAST = [], Counter(), [""]


class Issuer(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"keys": [jwk]}).encode())

    def log_message(self, *_):
        pass


def token(signer=key, algorithm="RS256", **changes):
    now = int(time.time())
    claims = {"iss": IDP + "/", "sub": "probe-person", "aud": "brain", "azp": "brain", "iat": now, "exp": now + 600, **changes}
    return jwt.encode(claims, signer, algorithm=algorithm, headers={"kid": "k1", "typ": "JWT"})


def call(method, path, bearer=None, body=None, headers=None):
    LAST[0] = f"{method} {path}"
    data = body if isinstance(body, bytes) or body is None else json.dumps(body).encode()
    request = urllib.request.Request(API + path, data=data, method=method, headers=dict(headers or {}))
    if data is not None:
        request.add_header("Content-Type", "application/json")
    if bearer is not None:
        request.add_header("Authorization", f"Bearer {bearer}")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, response.read().decode(errors="replace")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode(errors="replace")


def expect(name, result, allowed):
    status, text = result
    seen[f"{name}: {status}"] += 1
    health = LAST[0] == "GET /health"  # it names library versions by design
    unmounted = text == '{"detail":"Not Found"}'  # cookie routes need a configured BFF
    if (status not in allowed and not unmounted) or (LEAKS.search(text) and not health):
        failures.append(f"{name}: {status} {LAST[0]} {text[:200]}")


def main():
    threading.Thread(target=HTTPServer(("127.0.0.1", 18200), Issuer).serve_forever, daemon=True).start()
    profile = Path(tempfile.mkdtemp()) / "profile.yaml"
    profile.write_text(
        f"version: 1\nissuers:\n  - issuer: {IDP}/\n    audiences: [brain]\n    algorithms: [RS256]\n"
        "    accepted_token_types: [JWT]\n    required_claims: [iss, sub, aud, exp, iat]\n    human_clients: [brain]\n"
    )
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "brain_api.app:app", "--port", "18100", "--log-level", "warning"],
        env={**os.environ, "BRAIN_OIDC_ISSUER": IDP + "/", "BRAIN_IDENTITY_PROFILE_PATH": str(profile), "BRAIN_THROTTLE_LIMIT": "100000"},
    )
    try:
        for _ in range(60):
            try:
                spec = json.loads(call("GET", "/openapi.json")[1])
                break
            except (urllib.error.URLError, ConnectionError):
                time.sleep(0.5)
        forged = {
            "no token": None,
            "garbage": "garbage",
            "foreign key": token(other),
            "expired": token(exp=int(time.time()) - 3600),
            "other audience": token(aud="elsewhere"),
            "other issuer": token(iss="http://127.0.0.1:9/"),
            "alg none": jwt.encode({"iss": IDP + "/", "sub": "x", "aud": "brain"}, None, algorithm="none"),
            "hmac with a public value": token(b"k1" * 32, "HS256"),
        }
        person = token()
        operations = [(m.upper(), p) for p, item in spec["paths"].items() for m in item if m in {"get", "post", "put", "patch", "delete"}]
        for method, template in operations:
            path = re.sub(r"\{[^}]+\}", lambda _: str(uuid4()), template)
            body = {} if method != "GET" else None
            open_route = template.startswith("/auth") or "health" in template
            for name, bearer in forged.items():
                expect(name, call(method, path, bearer, body), {401, 403, 404, 405, 200, 204, 302, 303, 307, 400, 422} if open_route else {401})
            expect("valid token, no grant", call(method, path, person, body), {200, 204, 302, 303, 307, 400, 401, 403, 404, 422})
        now = "2026-06-01T00:00:00Z"
        commit = {
            "value": {"amount": "1", "currency": "USD"}, "evidence_refs": [str(uuid4())], "idempotency_key": "probe",
            "valid_from": now, "source_received_at": now, "artifact_created_at": now, "assertion_created_at": now,
        }
        slot = f"/facts/{uuid4()}/commits"
        spoof = {"X-Tenant-Id": str(uuid4()), "X-Knowledge-Base-Id": str(uuid4()), "X-Principal-Id": str(uuid4())}
        expect("commit without a grant", call("POST", slot, person, commit), {404, 422})
        expect("commit with spoofed scope headers", call("POST", slot, person, commit, spoof), {404, 422})
        expect("sql in the path", call("POST", "/facts/1'%20OR%20'1'='1/commits", person, commit), {404, 422})
        expect("sql in the key", call("POST", slot, person, {**commit, "idempotency_key": "'; DROP TABLE fact_slot; --"}), {404, 422})
        expect("caller-supplied scope", call("POST", slot, person, {**commit, "tenant_id": str(uuid4())}), {422})
        expect("caller-supplied approval", call("POST", slot, person, {**commit, "approved": True}), {422})
        expect("duplicate json key", call("POST", slot, person, b'{"value":1,"value":2}'), {400, 422})
        expect("nan", call("POST", slot, person, b'{"value": NaN}'), {400, 422})
        expect("null byte", call("POST", slot, person, {**commit, "idempotency_key": "a\u0000b"}), {404, 422})
        expect("deep nesting", call("POST", slot, person, b"[" * 50000 + b"]" * 50000), {400, 413, 422})
        expect("not json", call("POST", slot, person, b"\xff\xfe"), {400, 422})
        expect("still serving", call("GET", "/openapi.json"), {200})
    finally:
        server.terminate()
        server.wait()
    for line, count in sorted(seen.items()):
        print(f"{count:4} {line}")
    print(json.dumps({"operations": len(operations), "requests": sum(seen.values()), "failures": failures}, indent=1))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
