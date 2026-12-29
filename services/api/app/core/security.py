import hashlib
import secrets
import threading
from collections.abc import Iterator
from contextlib import contextmanager

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.errors import ApiError

_hasher = PasswordHasher()  # Argon2id with the library's current recommended parameters
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(32))


# Each calculation takes 64 MB on purpose, to make guessing expensive. Many at once would take all
# the memory of a small server and stop it, so they wait for their turn, and not for long.
_turns = threading.BoundedSemaphore(2)
MAX_WAIT_SECONDS = 5.0


@contextmanager
def _turn() -> Iterator[None]:
    if not _turns.acquire(timeout=MAX_WAIT_SECONDS):
        raise ApiError(
            503,
            "BUSY",
            "Hay demasiadas entradas a la vez. Vuelve a probar en unos segundos.",
            headers={"Retry-After": "10"},
        )
    try:
        yield
    finally:
        _turns.release()


def hash_password(password: str) -> str:
    with _turn():
        return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    """Always spends one Argon2 verification, so unknown emails take as long as known ones."""
    try:
        with _turn():
            matches = _hasher.verify(password_hash or _DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        return False
    return matches and password_hash is not None


def needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()
