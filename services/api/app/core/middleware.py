"""Request id, access log, no-store caching, CSRF defence, size limit and the key of the web server,
as one pure ASGI middleware."""

import hmac
import logging
import time
import uuid

from fastapi import HTTPException
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import error_response

logger = logging.getLogger("scl.access")

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
CSRF_HEADER = "x-scl-request"
PROXY_HEADER = "x-scl-proxy"
CLIENT_HEADER = "x-scl-client-ip"
OPEN_PATHS = frozenset({"/health"})  # the hosting service asks here whether it is alive
MAX_BODY_BYTES = 1_000_000  # several times the longest lesson


class RequestContextMiddleware:
    def __init__(
        self, app: ASGIApp, allowed_origins: frozenset[str], proxy_secret: str = ""
    ) -> None:
        self.app = app
        self.proxy_secret = proxy_secret.encode()
        self.allowed_origins = allowed_origins

    def _from_our_web(self, scope: Scope, headers: Headers) -> bool:
        """Only the web server knows the key. Only then is the address it reports believed."""
        if not self.proxy_secret or scope["path"] in OPEN_PATHS:
            return True
        if not hmac.compare_digest(headers.get(PROXY_HEADER, "").encode(), self.proxy_secret):
            return False
        if address := headers.get(CLIENT_HEADER):
            scope["client"] = (address[:45], 0)
        return True

    def _csrf_ok(self, method: str, headers: Headers) -> bool:
        """Mutations need a custom header (which forces a CORS preflight that we never grant)
        and, when the browser sends Origin, it must be one of ours."""
        if method in SAFE_METHODS:
            return True
        if headers.get(CSRF_HEADER) != "1":
            return False
        origin = headers.get("origin")
        return origin is None or origin in self.allowed_origins

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = uuid.uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        started = time.perf_counter()
        status = 0
        received = 0

        async def receive_limited() -> Message:
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > MAX_BODY_BYTES:
                raise HTTPException(413)
            return message

        async def send_wrapped(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = request_id
                headers["Cache-Control"] = "no-store"
                headers["X-Content-Type-Options"] = "nosniff"
            await send(message)

        try:
            headers = Headers(scope=scope)
            if not self._from_our_web(scope, headers):
                response = error_response(
                    request_id, 403, "PROXY_REQUIRED", "Esta dirección solo atiende a la web."
                )
                await response(scope, receive, send_wrapped)
            elif self._csrf_ok(scope["method"], headers):
                await self.app(scope, receive_limited, send_wrapped)
            else:
                response = error_response(
                    request_id,
                    403,
                    "CSRF_REJECTED",
                    "Solicitud rechazada por seguridad. Recarga la página e inténtalo de nuevo.",
                )
                await response(scope, receive, send_wrapped)
        except Exception:
            logger.exception("unhandled_error", extra={"request_id": request_id})
            if status:
                raise
            response = error_response(
                request_id, 500, "INTERNAL_ERROR", "Se ha producido un error inesperado."
            )
            await response(scope, receive, send_wrapped)
        finally:
            logger.info(
                "request",
                extra={
                    "request_id": request_id,
                    "method": scope["method"],
                    "path": scope["path"],
                    "status": status,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                },
            )
