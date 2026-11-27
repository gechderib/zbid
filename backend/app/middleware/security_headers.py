"""Standard security response headers — docs/security.md §2."""

from __future__ import annotations

from starlette.types import ASGIApp, Message, Receive, Scope, Send

_FRAME_EXEMPT_PREFIXES = ("/telegram-app",)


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
                headers.extend(
                    [
                        (b"x-content-type-options", b"nosniff"),
                        (b"x-frame-options", frame_option),
                        (b"referrer-policy", b"strict-origin-when-cross-origin"),
                        (
                            b"strict-transport-security",
                            b"max-age=63072000; includeSubDomains",
                        ),
                        (
                            b"content-security-policy",
                            b"default-src 'self'; frame-ancestors 'self' https://web.telegram.org",
                        ),
                    ]
                )
            await send(message)

        await self.app(scope, receive, send_wrapper)
