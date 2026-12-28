"""What any provider of market data has to offer, whoever it is."""

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Protocol

from app.modules.ingest.fetching import Fetch
from app.modules.market.calendar import CALENDAR_VERSION
from app.modules.market.dataset import (
    ActionRow,
    BarRow,
    Dataset,
    FactRow,
    FloatRow,
    InstrumentRow,
    SourceInfo,
    SymbolRow,
    build_manifest,
    checksum,
)


@dataclass(frozen=True)
class Instruments:
    rows: Sequence[InstrumentRow]
    symbols: Sequence[SymbolRow]


class MarketDataProvider(Protocol):
    """Translates the answers of a source. It only knows the network through `fetch`.

    What the source does not have is returned empty, never estimated. Prices are raw: a source
    that only has adjusted ones cannot implement `bars`.
    """

    source: SourceInfo
    version: str  # changes whenever the same answers would be translated differently
    universe_complete: bool  # only with evidence that nothing listed is missing

    def instruments(self, fetch: Fetch) -> Instruments: ...

    def bars(self, fetch: Fetch, start: date, end: date) -> Sequence[BarRow]: ...

    def actions(self, fetch: Fetch) -> Sequence[ActionRow]: ...

    def facts(self, fetch: Fetch) -> Sequence[FactRow]: ...

    def floats(self, fetch: Fetch) -> Sequence[FloatRow]: ...

    def source_gaps(self, fetch: Fetch, start: date, end: date) -> Sequence[date]: ...


def load(provider: MarketDataProvider, fetch: Fetch, start: date, end: date) -> Dataset:
    """The version comes from the contents: the same data are always the same dataset."""
    found = provider.instruments(fetch)
    data = Dataset(
        source=provider.source,
        version="",
        calendar_version=CALENDAR_VERSION,
        first_session=start,
        last_session=end,
        universe_complete=provider.universe_complete,
        generator={"adapter": provider.source.id, "adapter_version": provider.version},
        source_gaps=list(provider.source_gaps(fetch, start, end)),
        instruments=list(found.rows),
        symbols=list(found.symbols),
        bars=list(provider.bars(fetch, start, end)),
        actions=list(provider.actions(fetch)),
        facts=list(provider.facts(fetch)),
        floats=list(provider.floats(fetch)),
    )
    contents = hashlib.sha256(checksum(build_manifest(data)).encode()).hexdigest()
    data.version = f"{end.isoformat()}-{contents[:12]}"
    return data
