import logging
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy import ColumnElement, and_, delete, func, not_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.security import (
    hash_password,
    needs_rehash,
    new_session_token,
    sha256_hex,
    verify_password,
)
from app.modules.identity.models import AuthAttempt, Role, User, UserSession, UserStatus
from app.modules.identity.schemas import SessionOut

logger = logging.getLogger("scl.identity")

LAST_SEEN_RESOLUTION = timedelta(minutes=5)


def utcnow() -> datetime:
    return datetime.now(UTC)


# --- Rate limiting -----------------------------------------------------------------------


def register_attempt(db: Session, settings: Settings, *, action: str, ip: str, email: str) -> None:
    """Record the attempt first and count afterwards, so parallel requests cannot all slip
    under the limit. A blocked attempt is not kept, so it does not prolong the block."""
    now = utcnow()
    window = timedelta(minutes=settings.auth_window_minutes)
    limits = {
        sha256_hex(f"{action}:ip:{ip}"): settings.auth_max_attempts_per_ip,
        sha256_hex(f"{action}:email:{email}"): settings.auth_max_attempts_per_email,
    }
    attempts = [AuthAttempt(key_hash=key, created_at=now) for key in limits]
    db.execute(delete(AuthAttempt).where(AuthAttempt.created_at <= now - window))
    db.add_all(attempts)
    db.commit()

    for key, limit in limits.items():
        count, oldest = db.execute(
            select(func.count(), func.min(AuthAttempt.created_at)).where(
                AuthAttempt.key_hash == key, AuthAttempt.created_at > now - window
            )
        ).one()
        if count > limit:
            for attempt in attempts:
                db.delete(attempt)
            db.commit()
            retry_after = max(1, int((oldest + window - now).total_seconds()))
            logger.warning("rate_limited", extra={"reason": action})
            raise ApiError(
                429,
                "RATE_LIMITED",
                "Demasiados intentos. Espera unos minutos antes de volver a probar.",
                headers={"Retry-After": str(retry_after)},
            )


def _clear_email_attempts(db: Session, email: str) -> None:
    db.execute(
        delete(AuthAttempt).where(AuthAttempt.key_hash == sha256_hex(f"login:email:{email}"))
    )


# --- Users -------------------------------------------------------------------------------


def _check_strength(email: str, password: str) -> None:
    if password.strip().lower() == email or len(set(password)) < 4:
        raise ApiError(422, "WEAK_PASSWORD", "Elige una contraseña menos previsible.")


def create_user(db: Session, *, email: str, password: str, role: Role = Role.LEARNER) -> User:
    _check_strength(email, password)
    user = User(email=email, password_hash=hash_password(password), role=role.value)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ApiError(
            409, "EMAIL_ALREADY_REGISTERED", "Ya existe una cuenta con este correo."
        ) from None
    logger.info("user_created", extra={"target_user_id": user.id, "role": role.value})
    return user


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def authenticate(db: Session, *, email: str, password: str) -> User:
    user = get_user_by_email(db, email)
    valid = verify_password(user.password_hash if user else None, password)
    if user is None or not valid or user.status != UserStatus.ACTIVE:
        logger.warning("login_failed", extra={"target_user_id": user.id if user else None})
        # Same answer for unknown email, wrong password and disabled account.
        raise ApiError(401, "INVALID_CREDENTIALS", "Correo o contraseña incorrectos.")
    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
    _clear_email_attempts(db, email)
    db.commit()
    return user


def list_users(db: Session, *, limit: int, offset: int) -> tuple[Sequence[User], int]:
    total = db.scalar(select(func.count()).select_from(User)) or 0
    users = db.scalars(
        select(User).order_by(User.created_at, User.id).limit(limit).offset(offset)
    ).all()
    return users, total


def reset_password(db: Session, user: User, password: str) -> None:
    """Changes the password and closes every open session."""
    _check_strength(user.email, password)
    user.password_hash = hash_password(password)
    db.execute(delete(UserSession).where(UserSession.user_id == user.id))
    _clear_email_attempts(db, user.email)
    db.commit()
    logger.info("password_reset", extra={"target_user_id": user.id})


def confirm_password(
    db: Session, settings: Settings, user: User, *, ip: str, password: str
) -> None:
    """Asked again before a sensitive change: an unattended browser is not enough."""
    register_attempt(db, settings, action="confirm", ip=ip, email=user.email)
    if not verify_password(user.password_hash, password):
        logger.warning("confirmation_failed", extra={"user_id": user.id})
        raise ApiError(403, "WRONG_PASSWORD", "La contraseña actual no es correcta.")


def delete_account(db: Session, user: User) -> None:
    """Everything private goes with the row. Editorial content stays, without its author."""
    if user.role == Role.ADMIN:
        admins = db.scalars(
            select(User.id)
            .where(User.role == Role.ADMIN.value, User.status == UserStatus.ACTIVE.value)
            .order_by(User.id)
            .with_for_update()  # two admins leaving at once cannot both be "not the last one"
        ).all()
        if len(admins) == 1:
            db.rollback()
            raise ApiError(
                409,
                "LAST_ADMIN",
                "Eres la única cuenta de administración. Crea otra antes de borrar esta.",
            )
    user_id = user.id
    db.execute(delete(User).where(User.id == user_id))
    db.commit()
    logger.info("account_deleted", extra={"target_user_id": user_id})


# --- Sessions ----------------------------------------------------------------------------


def open_session(db: Session, settings: Settings, user: User, user_agent: str) -> str:
    now = utcnow()
    token = new_session_token()
    db.execute(
        delete(UserSession).where(UserSession.user_id == user.id, UserSession.expires_at <= now)
    )
    db.add(
        UserSession(
            user_id=user.id,
            token_hash=sha256_hex(token),
            user_agent=user_agent[:255],
            created_at=now,
            last_seen_at=now,
            expires_at=now + timedelta(days=settings.session_absolute_days),
        )
    )
    db.commit()
    logger.info("session_opened", extra={"user_id": user.id})
    return token


def _live(settings: Settings, now: datetime) -> tuple[ColumnElement[bool], ...]:
    return (
        UserSession.expires_at > now,
        UserSession.last_seen_at > now - timedelta(hours=settings.session_idle_hours),
    )


def resolve_session(db: Session, settings: Settings, token: str) -> tuple[User, UserSession] | None:
    now = utcnow()
    row = db.execute(
        select(User, UserSession)
        .join(UserSession, UserSession.user_id == User.id)
        .where(
            UserSession.token_hash == sha256_hex(token),
            User.status == UserStatus.ACTIVE.value,
            *_live(settings, now),
        )
    ).one_or_none()
    if row is None:
        return None
    user, session = row
    if now - session.last_seen_at > LAST_SEEN_RESOLUTION:
        session.last_seen_at = now
        db.commit()
    return user, session


def forget_expired(db: Session, settings: Settings) -> None:
    """What was kept only for a while goes on time, even if nobody signs in again."""
    now = utcnow()
    window = timedelta(minutes=settings.auth_window_minutes)
    db.execute(delete(AuthAttempt).where(AuthAttempt.created_at <= now - window))
    db.execute(delete(UserSession).where(not_(and_(*_live(settings, now)))))
    db.commit()


def close_session_by_token(db: Session, token: str) -> None:
    db.execute(delete(UserSession).where(UserSession.token_hash == sha256_hex(token)))
    db.commit()


def my_sessions(db: Session, settings: Settings, current: UserSession) -> list[SessionOut]:
    rows = db.scalars(
        select(UserSession)
        .where(UserSession.user_id == current.user_id, *_live(settings, utcnow()))
        .order_by(UserSession.last_seen_at.desc())
        .limit(100)
    )
    return [
        SessionOut(
            id=s.id,
            user_agent=s.user_agent,
            created_at=s.created_at,
            last_seen_at=s.last_seen_at,
            expires_at=s.expires_at,
            current=s.id == current.id,
        )
        for s in rows
    ]


def close_own_session(db: Session, *, user_id: uuid.UUID, session_id: uuid.UUID) -> None:
    """Filters by owner: someone else's id is indistinguishable from a missing one."""
    closed = db.scalar(
        delete(UserSession)
        .where(UserSession.id == session_id, UserSession.user_id == user_id)
        .returning(UserSession.id)
    )
    db.commit()
    if closed is None:
        raise ApiError(404, "NOT_FOUND", "No se ha encontrado el recurso solicitado.")
