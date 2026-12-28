"""An invented provider, to exercise the whole ingestion without network, cost or licence.

SINTÉTICO/DEMO. `SimulatedServer` answers like a vendor would, in pages of JSON, and
`SimulatedProvider` translates them like the adapter of a real vendor would.
"""

import json
import uuid
from collections.abc import Callable, Sequence
from dataclasses import fields
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from app.modules.ingest.fetching import Fetch, IngestionError, InvalidAnswer, Request
from app.modules.ingest.provider import Instruments
from app.modules.market import synthetic
from app.modules.market.dataset import (
    ActionRow,
    ActionType,
    BarRow,
    Confidence,
    Exchange,
    FactRow,
    FloatRow,
    InstrumentRow,
    InstrumentType,
    Metric,
    SourceInfo,
    SymbolRow,
)

FEED = SourceInfo("synthetic-feed", "Proveedor simulado", True, synthetic.RIGHTS, True)
BASE = "https://simulated.invalid/v1"  # .invalid never exists on the Internet
FIRST, LAST = date(2022, 1, 3), date(2022, 12, 30)
_INSTRUMENTS = 12

_Row = InstrumentRow | SymbolRow | BarRow | ActionRow | FactRow | FloatRow
_TYPES: dict[str, type[Any]] = {
    "instruments": InstrumentRow,
    "symbols": SymbolRow,
    "bars": BarRow,
    "actions": ActionRow,
    "facts": FactRow,
    "floats": FloatRow,
}


def _optional(read: Callable[[Any], Any]) -> Callable[[Any], Any]:
    return lambda value: None if value is None else read(value)


_READ: dict[str, Callable[[Any], Any]] = {
    "instrument_type": InstrumentType,
    "exchange": Exchange,
    "action_type": ActionType,
    "metric": Metric,
    "confidence": Confidence,
    **dict.fromkeys(("open", "high", "low", "close", "value"), Decimal),
    "amount": _optional(Decimal),
    **dict.fromkeys(
        ("valid_from", "session_date", "effective_on", "period_end", "observed_on"),
        date.fromisoformat,
    ),
    "valid_to": _optional(date.fromisoformat),
    **dict.fromkeys(("published_at", "available_at"), _optional(datetime.fromisoformat)),
}


class SimulatedServer:
    """Answers with the first instruments of the synthetic market, in 2022."""

    def __init__(self) -> None:
        data = synthetic.market()
        codes = {i.id: i.external_id for i in data.instruments[:_INSTRUMENTS]}
        self._tables: dict[str, list[dict[str, str | int | None]]] = {}
        for name in _TYPES:
            self._tables[name] = [
                {
                    "perma_id": codes[row.id if name == "instruments" else row.instrument_id],
                    **{
                        f.name: _plain(getattr(row, f.name))
                        for f in fields(row)
                        if f.name not in ("id", "instrument_id", "external_id", "source_id")
                    },
                }
                for row in getattr(data, name)
                if (row.id if name == "instruments" else row.instrument_id) in codes
            ]

    def get(self, url: str) -> bytes:
        table, _, month = url.removeprefix(f"{BASE}/").partition("/")
        if table not in self._tables:
            raise IngestionError("NOT_FOUND_IN_SOURCE", "HTTP 404")
        rows = self._tables[table]
        if month:
            rows = [r for r in rows if str(r["session_date"]).startswith(month)]
        return json.dumps({"label": "SINTETICO/DEMO", "rows": rows}).encode()


def _plain(value: object) -> str | int | None:
    if value is None or isinstance(value, int):
        return value
    return value.isoformat() if isinstance(value, datetime) else str(value)


class SimulatedProvider:
    source = FEED
    version = "1"
    universe_complete = False  # a sample of twelve

    def instruments(self, fetch: Fetch) -> Instruments:
        return Instruments(self._rows(fetch, "instruments"), self._rows(fetch, "symbols"))

    def bars(self, fetch: Fetch, start: date, end: date) -> Sequence[BarRow]:
        months = sorted(
            {
                f"{year}-{month:02d}"
                for year in range(start.year, end.year + 1)
                for month in range(1, 13)
                if (start.year, start.month) <= (year, month) <= (end.year, end.month)
            }
        )
        rows = [row for month in months for row in self._rows(fetch, f"bars/{month}")]
        return [row for row in rows if start <= row.session_date <= end]

    def actions(self, fetch: Fetch) -> Sequence[ActionRow]:
        return self._rows(fetch, "actions")

    def facts(self, fetch: Fetch) -> Sequence[FactRow]:
        return self._rows(fetch, "facts")

    def floats(self, fetch: Fetch) -> Sequence[FloatRow]:
        return self._rows(fetch, "floats")

    def source_gaps(self, fetch: Fetch, start: date, end: date) -> Sequence[date]:
        return []

    @staticmethod
    def _rows(fetch: Fetch, path: str) -> list[Any]:
        kind = _TYPES[path.partition("/")[0]]
        body = fetch(Request(path, f"{BASE}/{path}"))
        try:
            return [_translate(kind, row) for row in json.loads(body)["rows"]]
        except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
            raise InvalidAnswer(f"{path}: {type(exc).__name__}") from None


def _translate(kind: type[Any], row: dict[str, Any]) -> _Row:
    code = str(row["perma_id"])
    key: uuid.UUID = synthetic.instrument_id(FEED, code)
    known = {"id": key, "instrument_id": key, "external_id": code, "source_id": FEED.id}
    values = {
        f.name: known[f.name]
        if f.name in known
        else _READ.get(f.name, lambda value: value)(row[f.name])
        for f in fields(kind)
    }
    result: _Row = kind(**values)
    return result
