"""Downloads: one host, a limited rate, few retries, and every original answer kept.

An adapter only receives a `Fetch`. Whether it reads the network or the archive is decided
here, which is what makes it possible to resume an ingestion and to replay it offline.
"""

import hashlib
import os
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import httpx2 as httpx

MAX_BYTES = 200_000_000
MAX_WAIT_SECONDS = 60.0
ATTEMPTS = 4
_RETRY = {429, 500, 502, 503, 504}


@dataclass(frozen=True)
class Request:
    key: str  # what is asked for, unique in a run
    url: str  # never carries credentials: those travel in headers


Fetch = Callable[[Request], bytes]


class IngestionError(Exception):
    """`code` is stable; `resumable` says whether trying again can work with what we have."""

    def __init__(self, code: str, detail: str, *, resumable: bool = False) -> None:
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.resumable = code, detail, resumable


class InvalidAnswer(IngestionError):
    def __init__(self, detail: str) -> None:
        super().__init__("INVALID_ANSWER", detail)


class Transport(Protocol):
    def get(self, url: str) -> bytes: ...


class RateLimiter:
    """Leaves at least 1/per_second between requests, whichever thread asks."""

    def __init__(
        self,
        per_second: float,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._gap, self._clock, self._sleep = 1 / per_second, clock, sleep
        self._next = 0.0
        self._lock = threading.Lock()

    def wait(self) -> None:
        with self._lock:
            now = self._clock()
            if now < self._next:
                self._sleep(self._next - now)
            self._next = max(now, self._next) + self._gap


class HttpTransport:
    def __init__(
        self,
        host: str,
        headers: dict[str, str],
        per_second: float,
        *,
        transport: httpx.BaseTransport | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._host, self._sleep = host, sleep
        self._limiter = RateLimiter(per_second, clock, sleep)
        # Redirects are not followed: they could take the headers to another host.
        self._client = httpx.Client(
            headers=headers, timeout=30, follow_redirects=False, transport=transport
        )

    def get(self, url: str) -> bytes:
        parsed = httpx.URL(url)
        if parsed.scheme != "https" or parsed.host != self._host:
            raise IngestionError("HOST_NOT_ALLOWED", parsed.host)
        failure = "no answer"
        for attempt in range(ATTEMPTS):
            self._limiter.wait()
            wait = float(2**attempt)
            try:
                with self._client.stream("GET", url) as response:
                    if response.status_code == 200:
                        return self._body(response)
                    if response.status_code not in _RETRY:
                        raise self._final(response.status_code)
                    failure = f"HTTP {response.status_code}"
                    wait = max(wait, _retry_after(response))
            except httpx.TransportError as exc:
                failure = type(exc).__name__
            if wait > MAX_WAIT_SECONDS:
                break  # it asks for a long pause: respect it by stopping
            if attempt < ATTEMPTS - 1:
                self._sleep(wait)
        raise IngestionError("SOURCE_UNAVAILABLE", failure, resumable=True)

    @staticmethod
    def _body(response: httpx.Response) -> bytes:
        chunks, size = [], 0
        for chunk in response.iter_bytes():
            size += len(chunk)
            if size > MAX_BYTES:
                raise IngestionError("ANSWER_TOO_LARGE", f"over {MAX_BYTES} bytes")
            chunks.append(chunk)
        return b"".join(chunks)

    @staticmethod
    def _final(status: int) -> IngestionError:
        code = {401: "SOURCE_REFUSED", 403: "SOURCE_REFUSED", 404: "NOT_FOUND_IN_SOURCE"}
        return IngestionError(code.get(status, "UNEXPECTED_ANSWER"), f"HTTP {status}")


def _retry_after(response: httpx.Response) -> float:
    value = response.headers.get("Retry-After", "")
    return float(value) if value.isdigit() else 0.0


class RawArchive:
    """Original answers, each in a file named after its own SHA-256."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder / "raw"

    def _path(self, sha256: str) -> Path:
        return self._folder / sha256[:2] / sha256

    def write(self, body: bytes) -> str:
        sha256 = hashlib.sha256(body).hexdigest()
        path = self._path(sha256)
        if not self._intact(path, sha256):
            path.parent.mkdir(parents=True, exist_ok=True)
            descriptor, name = tempfile.mkstemp(dir=path.parent)
            with os.fdopen(descriptor, "wb") as file:
                file.write(body)
            os.replace(name, path)
        return sha256

    def read(self, sha256: str) -> bytes:
        try:
            body = self._path(sha256).read_bytes()
        except OSError:
            raise IngestionError("ARCHIVE_DAMAGED", f"{sha256[:12]} is missing") from None
        if hashlib.sha256(body).hexdigest() != sha256:
            raise IngestionError("ARCHIVE_DAMAGED", f"{sha256[:12]} was altered")
        return body

    @staticmethod
    def _intact(path: Path, sha256: str) -> bool:
        return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == sha256
