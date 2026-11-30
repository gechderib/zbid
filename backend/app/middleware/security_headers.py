"""Standard security response headers — docs/security.md §2."""

from __future__ import annotations

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import get_settings

_FRAME_EXEMPT_PREFIXES = ("/telegram-app",)
_DEFAULT_CSP = b"default-src 'self'; frame-ancestors 'self' https://web.telegram.org"
# Swagger UI (/docs) and ReDoc (/redoc) load their JS/CSS from jsdelivr's CDN and render via
# inline styles/scripts — the default CSP above blocks all of that, leaving a blank page. Only
# relax it for those two paths, and only when docs are actually served at all (never in
# production — see `docs_url=None` in main.py).
_DOCS_PATHS = ("/docs", "/redoc")
_DOCS_CSP = (
    b"default-src 'self'; "
    b"script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    b"style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    b"img-src 'self' data: https://fastapi.tiangolo.com; "
    b"font-src 'self' data:; "
    b"connect-src 'self'"
)


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = message.setdefault("headers", [])
                path = scope.get("path", "")
                frame_option = (
                    b"ALLOWALL" if path.startswith(_FRAME_EXEMPT_PREFIXES) else b"DENY"
                )
                settings = get_settings()
                is_docs_path = not settings.is_production and path in _DOCS_PATHS
                csp = _DOCS_CSP if is_docs_path else _DEFAULT_CSP
                headers.extend(
                    [
                        (b"x-content-type-options", b"nosniff"),
                        (b"x-frame-options", frame_option),
                        (b"referrer-policy", b"strict-origin-when-cross-origin"),
                        (
                            b"strict-transport-security",
                            b"max-age=63072000; includeSubDomains",
                        ),
                        (b"content-security-policy", csp),
                    ]
                )
            await send(message)

        await self.app(scope, receive, send_wrapper)
