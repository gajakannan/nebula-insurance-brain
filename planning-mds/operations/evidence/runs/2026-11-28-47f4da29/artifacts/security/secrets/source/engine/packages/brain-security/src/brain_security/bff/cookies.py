"""Cookie names and attributes for the browser session (ADR-0082 D4, D7).

All three cookies use the `__Host-` prefix: `Secure`, `Path=/`, no `Domain`, so a sibling
subdomain cannot set or shadow them. `SameSite=Lax`, not `Strict`: the callback and the
end-session return are top-level navigations from the identity provider, and `Strict`
would drop the binding and logout cookies there. CSRF is enforced separately (D5).
"""

from __future__ import annotations

from dataclasses import dataclass

SESSION_COOKIE = "__Host-nebula_session"
LOGIN_COOKIE = "__Host-nebula_login"
LOGOUT_COOKIE = "__Host-nebula_logout"

LOGIN_MAX_AGE = 600
LOGOUT_MAX_AGE = 180


@dataclass(frozen=True, slots=True)
class CookieSpec:
    key: str
    max_age: int | None  # None = a session cookie; the server enforces lifetime

    def set_kwargs(self, value: str) -> dict[str, object]:
        return {
            "key": self.key,
            "value": value,
            "max_age": self.max_age,
            "path": "/",
            "secure": True,
            "httponly": True,
            "samesite": "lax",
        }

    def clear_kwargs(self) -> dict[str, object]:
        """Expiry with identical attributes, so the browser matches and removes the cookie."""
        return {
            "key": self.key,
            "path": "/",
            "secure": True,
            "httponly": True,
            "samesite": "lax",
        }


SESSION = CookieSpec(SESSION_COOKIE, None)
LOGIN = CookieSpec(LOGIN_COOKIE, LOGIN_MAX_AGE)
LOGOUT = CookieSpec(LOGOUT_COOKIE, LOGOUT_MAX_AGE)
