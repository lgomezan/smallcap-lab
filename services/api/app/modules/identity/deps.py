import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from app.core.config import Settings, get_settings
from app.core.errors import ApiError
from app.db.session import Db
from app.modules.identity import service
from app.modules.identity.models import Role, User, UserSession

logger = logging.getLogger("scl.audit")

AppSettings = Annotated[Settings, Depends(get_settings)]


@dataclass(frozen=True)
class Identity:
    user: User
    session: UserSession


def current_identity(request: Request, db: Db, settings: AppSettings) -> Identity:
    token = request.cookies.get(settings.session_cookie_name)
    resolved = service.resolve_session(db, settings, token) if token else None
    if resolved is None:
        raise ApiError(401, "UNAUTHENTICATED", "Inicia sesión para continuar.")
    return Identity(*resolved)


CurrentIdentity = Annotated[Identity, Depends(current_identity)]


def require_role(*roles: Role) -> Callable[[Request, Identity], Identity]:
    """Changes made through a restricted route are logged with who asked for them."""

    def dependency(request: Request, identity: CurrentIdentity) -> Identity:
        if identity.user.role not in roles:
            raise ApiError(403, "FORBIDDEN", "No tienes permiso para acceder a este recurso.")
        if request.method != "GET":
            logger.info(
                "restricted_change",
                extra={
                    "request_id": request.state.request_id,
                    "user_id": identity.user.id,
                    "method": request.method,
                    "path": request.url.path,
                },
            )
        return identity

    return dependency
