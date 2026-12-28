"""Daily bars in Parquet, read with DuckDB. Nothing outside this module knows about files."""

import os
import tempfile
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path

import duckdb

from app.modules.market.calendar import last_complete_session
from app.modules.market.dataset import BarRow, digest, to_csv

_COLUMNS = {
    "instrument_id": "UUID",
    "session_date": "DATE",
    "open": "DECIMAL(18,4)",
    "high": "DECIMAL(18,4)",
    "low": "DECIMAL(18,4)",
    "close": "DECIMAL(18,4)",
    "volume": "BIGINT",
    "source_id": "VARCHAR",
}


class DatasetCorrupted(Exception):
    """The stored prices are missing or are not the ones that were registered."""


@contextmanager
def _duckdb() -> Iterator[duckdb.DuckDBPyConnection]:
    config: dict[str, str | bool | int | float | list[str]] = {
        "autoinstall_known_extensions": "false",
        "autoload_known_extensions": "false",
    }
    connection = duckdb.connect(config=config)
    try:
        yield connection
    finally:
        connection.close()


def _query(path: Path, where: str = "", params: list[object] | None = None) -> list[BarRow]:
    sql = f"SELECT {', '.join(_COLUMNS)} FROM read_parquet(?) {where}"  # noqa: S608 - constants
    try:
        with _duckdb() as connection:
            rows = connection.execute(sql, [str(path), *(params or [])]).fetchall()
    except duckdb.Error as exc:
        raise DatasetCorrupted(path.parent.name) from exc
    return [BarRow(*row) for row in rows]


@lru_cache(maxsize=64)
def _sha256(path: Path, _modified_ns: int, _size: int) -> str:
    return str(digest(_query(path))["sha256"])


class BarStore:
    """One immutable file per snapshot, named after the snapshot's checksum."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder

    def _path(self, checksum: str) -> Path:
        return self._folder / "snapshots" / checksum / "bars.parquet"

    def write(self, checksum: str, bars: list[BarRow]) -> None:
        path = self._path(checksum)
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as folder:
            text, parquet = Path(folder) / "bars.csv", Path(folder) / "bars.parquet"
            text.write_text(to_csv(bars), encoding="utf-8", newline="\n")
            columns = ", ".join(f"'{name}': '{kind}'" for name, kind in _COLUMNS.items())
            with _duckdb() as connection:
                connection.execute(
                    "CREATE TABLE bars AS SELECT * FROM "  # noqa: S608 - constants
                    f"read_csv(?, header = false, columns = {{{columns}}})",
                    [str(text)],
                )
                target = str(parquet).replace("'", "''")
                connection.execute(f"COPY bars TO '{target}' (FORMAT parquet, COMPRESSION zstd)")
            os.replace(parquet, path)

    def verify(self, checksum: str, bars_sha256: str) -> Path:
        path = self._path(checksum)
        try:
            stat = path.stat()
        except OSError as exc:
            raise DatasetCorrupted(checksum) from exc
        if _sha256(path, stat.st_mtime_ns, stat.st_size) != bars_sha256:
            raise DatasetCorrupted(checksum)
        return path

    def read(
        self,
        checksum: str,
        bars_sha256: str,
        instrument_id: uuid.UUID | None,
        start: date,
        end: date,
        as_of: datetime,
    ) -> list[BarRow]:
        """Bars of the sessions already closed at `as_of`. Nobody can ask for later ones.

        Without an instrument, those of all of them.
        """
        path = self.verify(checksum, bars_sha256)
        params: list[object]
        last = last_complete_session(as_of)
        if last is None:
            return []
        where, params = "session_date BETWEEN ? AND ?", [start, min(end, last)]
        if instrument_id is not None:
            where, params = f"instrument_id = ? AND {where}", [instrument_id, *params]
        return _query(path, f"WHERE {where} ORDER BY instrument_id, session_date", params)
