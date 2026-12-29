import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response

from app.core.config import Settings
from app.core.errors import ApiError, error_responses
from app.db.session import Db
from app.modules.identity import service
from app.modules.identity.deps import AppSettings, CurrentIdentity, require_role
from app.modules.identity.models import Role, User
from app.modules.identity.schemas import (
    AccountDeletion,
    AdminUserOut,
    AdminUserPage,
    LoginRequest,
    PasswordChange,
    RegisterRequest,
    SessionOut,
    UserOut,
)

router = APIRouter()


def _start_session(
    request: Request, response: Response, db: Db, settings: Settings, user: User
) -> UserOut:
    # Never reuse a pre-existing token: closes the previous session of this browser, if any.
    if previous := request.cookies.get(settings.session_cookie_name):
        service.close_session_by_token(db, previous)
    token = service.open_session(db, settings, user, request.headers.get("user-agent", ""))
    response.set_cookie(
        settings.session_cookie_name,
        token,
        max_age=settings.session_absolute_days * 86400,
        path="/",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )
    return UserOut.model_validate(user)


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post(
    "/auth/register",
    status_code=201,
    tags=["auth"],
    responses=error_responses(403, 409, 422, 429, 503),
)
def register(
    body: RegisterRequest, request: Request, response: Response, db: Db, settings: AppSettings
) -> UserOut:
    if not settings.registration_enabled:
        raise ApiError(403, "REGISTRATION_DISABLED", "El registro público está desactivado.")
    service.register_attempt(
        db, settings, action="register", ip=_client_ip(request), email=body.email
    )
    user = service.create_user(db, email=body.email, password=body.password.get_secret_value())
    return _start_session(request, response, db, settings, user)


@router.post("/auth/login", tags=["auth"], responses=error_responses(401, 403, 422, 429, 503))
def login(
    body: LoginRequest, request: Request, response: Response, db: Db, settings: AppSettings
) -> UserOut:
    service.register_attempt(db, settings, action="login", ip=_client_ip(request), email=body.email)
    user = service.authenticate(db, email=body.email, password=body.password.get_secret_value())
    return _start_session(request, response, db, settings, user)


@router.post("/auth/logout", status_code=204, tags=["auth"], responses=error_responses(403))
def logout(request: Request, response: Response, db: Db, settings: AppSettings) -> None:
    """Idempotent: an expired session can still be cleared from the browser."""
    if token := request.cookies.get(settings.session_cookie_name):
        service.close_session_by_token(db, token)
    _forget_cookie(response, settings)


def _forget_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        settings.session_cookie_name,
        path="/",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )


@router.get("/me", tags=["me"], responses=error_responses(401))
def me(identity: CurrentIdentity) -> UserOut:
    return UserOut.model_validate(identity.user)


@router.put("/me/password", tags=["me"], responses=error_responses(401, 403, 422, 429, 503))
def change_password(
    body: PasswordChange,
    identity: CurrentIdentity,
    request: Request,
    response: Response,
    db: Db,
    settings: AppSettings,
) -> UserOut:
    """Closes every session, on every device, and opens a new one here."""
    service.confirm_password(
        db,
        settings,
        identity.user,
        ip=_client_ip(request),
        password=body.current_password.get_secret_value(),
    )
    service.reset_password(db, identity.user, body.new_password.get_secret_value())
    return _start_session(request, response, db, settings, identity.user)


@router.post(
    "/me/deletion",
    status_code=204,
    tags=["me"],
    responses=error_responses(401, 403, 409, 422, 429, 503),
)
def delete_my_account(
    body: AccountDeletion,
    identity: CurrentIdentity,
    request: Request,
    response: Response,
    db: Db,
    settings: AppSettings,
) -> None:
    service.confirm_password(
        db,
        settings,
        identity.user,
        ip=_client_ip(request),
        password=body.password.get_secret_value(),
    )
    service.delete_account(db, identity.user)
    _forget_cookie(response, settings)


@router.get("/me/sessions", tags=["me"], responses=error_responses(401))
def my_sessions(identity: CurrentIdentity, db: Db, settings: AppSettings) -> list[SessionOut]:
    return service.my_sessions(db, settings, identity.session)


@router.delete(
    "/me/sessions/{session_id}",
    status_code=204,
    tags=["me"],
    responses=error_responses(401, 403, 404),
)
def close_my_session(session_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> None:
    service.close_own_session(db, user_id=identity.user.id, session_id=session_id)


@router.get(
    "/admin/users",
    tags=["admin"],
    dependencies=[Depends(require_role(Role.ADMIN))],
    responses=error_responses(401, 403),
)
def admin_list_users(
    db: Db,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> AdminUserPage:
    """Explicit admin exception: account metadata only, never private learning data."""
    users, total = service.list_users(db, limit=limit, offset=offset)
    return AdminUserPage(
        items=[AdminUserOut.model_validate(u) for u in users],
        total=total,
        limit=limit,
        offset=offset,
    )
