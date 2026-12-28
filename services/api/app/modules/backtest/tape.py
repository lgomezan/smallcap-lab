"""History with a clock. What has not happened yet cannot be read: asking for it is an error.

Prices are whole numbers of 0.0001 USD, and every comparison is exact: there is nothing to round.
"""

import uuid
from bisect import bisect_left
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from fractions import Fraction
from math import prod

from app.modules.market import pit
from app.modules.market.calendar import MarketSession
from app.modules.market.dataset import (
    ActionRow,
    ActionType,
    BarRow,
    FactRow,
    InstrumentType,
    SymbolRow,
)

TICKS = 10_000  # per USD


class LookAhead(Exception):
    """A mistake in the program, never in the data: someone asked for the future."""


class Unsupported(Exception):
    """The data do not say what happened, so there is no honest result to give."""

    def __init__(self, code: str, symbol: str, day: date) -> None:
        super().__init__(f"{code} {symbol} {day}")
        self.code, self.symbol, self.day = code, symbol, day


@dataclass(frozen=True)
class Listing:
    """All that the dataset has about an instrument, the future included. Only a tape reads it."""

    id: uuid.UUID
    instrument_type: InstrumentType
    symbols: Sequence[SymbolRow]
    actions: Sequence[ActionRow]
    market_caps: Sequence[FactRow]
    bars: Sequence[BarRow]


class Track:
    """A listing laid out by session."""

    def __init__(self, listing: Listing, days: Sequence[date]) -> None:
        self.id = listing.id
        self.instrument_type = listing.instrument_type
        self.symbols = sorted(listing.symbols, key=lambda s: s.valid_from)
        self.actions = sorted(listing.actions, key=lambda a: (a.effective_on, a.available_at))
        self.market_caps = listing.market_caps
        # The first session with the change in force.
        self.due = [bisect_left(days, a.effective_on) for a in self.actions]
        size = len(days)
        self.values = {
            name: [0] * size for name in ("open", "high", "low", "close", "volume", "dollars")
        }
        self.has = [False] * size
        position = {day: index for index, day in enumerate(days)}
        for bar in listing.bars:
            index = position[bar.session_date]
            self.has[index] = True
            close = _ticks(bar.close)
            for name, value in (
                ("open", _ticks(bar.open)),
                ("high", _ticks(bar.high)),
                ("low", _ticks(bar.low)),
                ("close", close),
                ("volume", bar.volume),
                ("dollars", close * bar.volume),  # no split changes it
            ):
                self.values[name][index] = value
        self.bars_before = [0]
        for has in self.has:
            self.bars_before.append(self.bars_before[-1] + has)


def _ticks(price: Decimal) -> int:
    ticks = int(price * TICKS)
    if ticks != price * TICKS:
        raise ValueError(f"{price} has more than four decimals")
    return ticks


class Tape:
    def __init__(self, sessions: Sequence[MarketSession], listings: Sequence[Listing]) -> None:
        self.sessions = sessions
        self.days = [s.session_date for s in sessions]
        ordered = sorted(listings, key=lambda one: one.id)  # nothing depends on how they arrived
        self.tracks = [Track(one, self.days) for one in ordered]
        self.opened = self.closed = -1
        self.moment: datetime | None = None

    # The clock only goes forward.

    def before_open(self, index: int) -> None:
        self._move(index - 1, index - 1, self.sessions[index].opens_at)

    def open(self, index: int) -> None:
        self._move(index, index - 1, self.sessions[index].opens_at)

    def close(self, index: int) -> None:
        self._move(index, index, self.sessions[index].closes_at)

    def _move(self, opened: int, closed: int, moment: datetime) -> None:
        if opened < self.opened or closed < self.closed:
            raise LookAhead("The clock does not go back")
        self.opened, self.closed, self.moment = opened, closed, moment

    @property
    def now(self) -> datetime:
        if self.moment is None:
            raise LookAhead("The clock has not started")
        return self.moment

    # What could be known.

    def opening(self, track: Track, index: int) -> int | None:
        """None when nobody traded that day: then there was no price to buy or sell at."""
        if index > self.opened:
            raise LookAhead(f"{self.days[index]} has not opened yet")
        return track.values["open"][index] if track.values["volume"][index] else None

    def window(
        self, track: Track, name: str, first: int, last: int
    ) -> Sequence[int | Fraction] | None:
        """In shares of the last closed session. Nothing if any session is missing."""
        if last > self.closed:
            raise LookAhead(f"{self.days[last]} has not closed yet")
        if first < 0 or track.bars_before[last + 1] - track.bars_before[first] <= last - first:
            return None
        values = track.values[name][first : last + 1]
        if name == "dollars":
            return values
        splits = [
            (due, Fraction(action.shares_before or 1, action.shares_after or 1))
            for action, due in self.known(track)
            if action.action_type is ActionType.SPLIT and first < due <= self.closed
        ]
        if not splits:
            return values
        adjusted: list[int | Fraction] = []
        for index, value in enumerate(values, first):
            factor = prod((ratio for due, ratio in splits if index < due), start=Fraction(1))
            adjusted.append(value / factor if name == "volume" else value * factor)
        return adjusted

    def known(self, track: Track) -> list[tuple[ActionRow, int]]:
        pairs = zip(track.actions, track.due, strict=True)
        return [(a, due) for a, due in pairs if a.available_at <= self.now]

    def symbol(self, track: Track) -> SymbolRow | None:
        today = pit.market_date(self.now)
        begun = [s for s in track.symbols if s.valid_from <= today]
        return begun[-1] if begun else None

    def name(self, track: Track) -> str:
        found = self.symbol(track)
        return found.symbol if found else str(track.id)

    def status(self, track: Track) -> pit.ListingStatus:
        return pit.listing_status(track.actions, self.now)

    def market_cap(self, track: Track) -> FactRow | None:
        known = pit.known_facts(track.market_caps, self.now)
        return known[-1] if known else None

    def hides_split(self, track: Track) -> bool:
        """A split already in the prices that nobody had announced.

        It is the only question about the future, and it only serves to stop.
        """
        return any(
            action.action_type is ActionType.SPLIT
            and due <= self.closed
            and action.available_at > self.now
            for action, due in zip(track.actions, track.due, strict=True)
        )
