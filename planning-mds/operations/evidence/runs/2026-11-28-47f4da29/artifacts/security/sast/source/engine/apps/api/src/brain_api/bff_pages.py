"""Minimal HTML for the popup re-authentication flow (ADR-0082 D8).

Served under `Content-Security-Policy: default-src 'none'; script-src 'nonce-…'`. The success
page announces completion on `BroadcastChannel("nebula-session")` (same-origin only, survives
an IdP opener policy that severs `window.opener`) and to `window.opener` with the exact public
origin, then closes. The failure page sends no message and carries no reason.
"""

from __future__ import annotations

import json
import secrets

from fastapi.responses import HTMLResponse

_HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
}


def _json_for_script(value: object) -> str:
    return json.dumps(value).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def _csp(nonce: str | None) -> str:
    script = f"script-src 'nonce-{nonce}'" if nonce else "script-src 'none'"
    return f"default-src 'none'; {script}; base-uri 'none'; form-action 'none'"


def popup_success(ref: str, public_origin: str) -> HTMLResponse:
    nonce = secrets.token_urlsafe(16)
    message = _json_for_script({"type": "nebula.reauth", "ref": ref})
    origin = _json_for_script(public_origin)
    body = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        "<title>Signed in</title></head><body><p>Signed in. You can close this window.</p>"
        f'<script nonce="{nonce}">'
        f"const m={message};"
        'try{new BroadcastChannel("nebula-session").postMessage(m)}catch(e){}'
        f"try{{if(window.opener)window.opener.postMessage(m,{origin})}}catch(e){{}}"
        "window.close();</script></body></html>"
    )
    return HTMLResponse(body, headers={**_HEADERS, "Content-Security-Policy": _csp(nonce)})


def popup_failure() -> HTMLResponse:
    body = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        "<title>Sign-in failed</title></head><body>"
        "<p>Sign-in could not be completed. You can close this window and try again.</p>"
        "</body></html>"
    )
    return HTMLResponse(body, headers={**_HEADERS, "Content-Security-Policy": _csp(None)})
