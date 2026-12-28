"""Decides which instruments met some limits on a day of the past. Pure: no storage, no clock.

A figure that was not known is never replaced by another one: it is left out with its reason.
Everything that comes out is text or whole numbers, so that it has the same hash everywhere.
"""

import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Any

from app.modules.market import pit
from app.modules.market.dataset import (
    ActionRow,
    ActionType,
    BarRow,
    Exchange,
    FactRow,
    InstrumentType,
)
from app.modules.market.pit import ListingStatus

ENGINE_VERSION = "screener-1"  # raise it whenever the same question could get another answer
LOOKBACK = 50  # sessions before the current one, the longest that any figure needs
MAX_CAP_AGE_DAYS = 200  # a quarter and the time to publish the next one, with some margin

_SIX = Decimal("0.000001")


class Field(StrEnum):
    """Averages, highs and relative volume look only at sessions before the current one."""

    PRICE = "price"  # as it was traded
    CHANGE_1 = "change_1"  # changes and highs: adjusted for the splits in force
    CHANGE_5 = "change_5"
    CHANGE_20 = "change_20"
    HIGH_20 = "from_high_20"  # close against the highest price; above zero, it broke it
    HIGH_50 = "from_high_50"
    RELATIVE_VOLUME = "relative_volume_20"
    VOLUME = "average_volume_20"  # adjusted for splits
    DOLLAR_VOLUME = "average_dollar_volume_20"
    MARKET_CAP = "market_cap"


class Missing(StrEnum):
    BEFORE_DATA = "before_data"  # the dataset does not go back far enough
    RECENTLY_LISTED = "recently_listed"
    MISSING_SESSION = "missing_session"
    NO_VOLUME = "no_volume"
    NOT_KNOWN = "not_known"
    OUTDATED = "outdated"


class Flag(StrEnum):
    RECENT_SPLIT = "recent_split"
    ANNOUNCED_EVENT = "announced_event"  # a split, suspension or delisting still to come
    MISSING_SESSIONS = "missing_sessions"


class Verdict(StrEnum):
    """In the order in which they are decided: each instrument gets the first that applies."""

    DELISTED = "delisted"
    SUSPENDED = "suspended"
    INSTRUMENT_TYPE = "instrument_type"
    EXCHANGE = "exchange"
    FLAGGED = "flagged"
    MISSING_DATA = "missing_data"
    NOT_MET = "not_met"
    MATCHED = "matched"


class Availability(StrEnum):
    AVAILABLE = "available"
    PARTIAL = "partial"
    MISSING = "missing"
    NOT_VALID = "not_valid"  # for nobody, because the data start too late


@dataclass(frozen=True)
class Criterion:
    field: Field
    minimum: Decimal | None
    maximum: Decimal | None

    def met(self, value: Decimal) -> bool:
        return (self.minimum is None or value >= self.minimum) and (
            self.maximum is None or value <= self.maximum
        )


@dataclass(frozen=True)
class Question:
    instrument_types: frozenset[InstrumentType]
    exchanges: frozenset[Exchange]
    match_all: bool
    criteria: Sequence[Criterion]
    exclude_flags: frozenset[Flag]
    order_by: Field | None  # None: by ticker
    descending: bool


@dataclass(frozen=True)
class Candidate:
    """What was known about an instrument at the moment of the question."""

    id: uuid.UUID
    symbol: str
    name: str
    exchange: Exchange
    instrument_type: InstrumentType
    status: ListingStatus
    listed_from: date
    actions: Sequence[ActionRow]
    bars: Sequence[BarRow]
    market_caps: Sequence[FactRow]  # oldest period first


@dataclass
class _Tally:
    met: int = 0
    not_met: int = 0
    missing: dict[Missing, int] = field(default_factory=dict)


class Measures:
    """The figures of one candidate at the close of the last of `sessions`."""

    def __init__(self, candidate: Candidate, sessions: Sequence[date]) -> None:
        self._sessions = sessions
        self._listed_from = candidate.listed_from
        self._caps = candidate.market_caps
        self._today = sessions[-1]
        actions = candidate.actions
        in_force = [
            a
            for a in actions
            if a.action_type is ActionType.SPLIT and a.effective_on <= self._today
        ]
        seen = [b for b in candidate.bars if b.session_date <= self._today]
        self._raw = {b.session_date: b for b in seen}
        self._adjusted = {b.session_date: b for b in pit.adjust(seen, in_force)}
        self.flags = [
            flag
            for flag, raised in (
                (
                    Flag.RECENT_SPLIT,
                    any(a.effective_on > sessions[-LOOKBACK - 1 :][0] for a in in_force),
                ),
                (
                    Flag.ANNOUNCED_EVENT,
                    any(
                        a.effective_on > self._today
                        and a.action_type
                        in (ActionType.SPLIT, ActionType.SUSPENSION, ActionType.DELISTING)
                        for a in actions
                    ),
                ),
                (
                    Flag.MISSING_SESSIONS,
                    any(
                        day >= self._listed_from and day not in self._raw
                        for day in sessions[-LOOKBACK - 1 :]
                    ),
                ),
            )
            if raised
        ]

    def value(self, wanted: Field) -> Decimal | Missing:
        found = self._value(wanted)
        # Rounded before it is compared: what is shown is what was judged. The sum drops "-0".
        return found if isinstance(found, Missing) else found.quantize(_SIX) + 0

    def _value(self, wanted: Field) -> Decimal | Missing:
        match wanted:
            case Field.PRICE:
                return self._over(0, self._raw, lambda bars: bars[-1].close)
            case Field.CHANGE_1:
                return self._change(1)
            case Field.CHANGE_5:
                return self._change(5)
            case Field.CHANGE_20:
                return self._change(20)
            case Field.HIGH_20:
                return self._from_high(20)
            case Field.HIGH_50:
                return self._from_high(50)
            case Field.VOLUME:
                return self._over(20, self._adjusted, _average_volume)
            case Field.RELATIVE_VOLUME:
                average = self._over(20, self._adjusted, _average_volume)
                if isinstance(average, Missing):
                    return average
                if not average:
                    return Missing.NO_VOLUME
                return self._adjusted[self._today].volume / average
            case Field.DOLLAR_VOLUME:
                return self._over(
                    20, self._raw, lambda bars: sum((b.close * b.volume for b in bars[:-1]), _ZERO)
                    / 20,
                )  # fmt: skip
            case Field.MARKET_CAP:
                if not self._caps:
                    return Missing.NOT_KNOWN
                last = self._caps[-1]
                old = (self._today - last.period_end).days > MAX_CAP_AGE_DAYS
                return Missing.OUTDATED if old else last.value

    @property
    def market_cap_period(self) -> date | None:
        return self._caps[-1].period_end if self._caps else None

    def _change(self, sessions: int) -> Decimal | Missing:
        return self._over(sessions, self._adjusted, lambda bars: bars[-1].close / bars[0].close - 1)

    def _from_high(self, sessions: int) -> Decimal | Missing:
        return self._over(
            sessions,
            self._adjusted,
            lambda bars: bars[-1].close / max(b.high for b in bars[:-1]) - 1,
        )

    def _over(
        self,
        before: int,
        bars: Mapping[date, BarRow],
        compute: Callable[[list[BarRow]], Decimal],
    ) -> Decimal | Missing:
        """Uses the current session and the `before` previous ones, or nothing if one is absent."""
        if len(self._sessions) <= before:
            return Missing.BEFORE_DATA
        days = self._sessions[-before - 1 :]
        if days[0] < self._listed_from:
            return Missing.RECENTLY_LISTED
        if any(day not in bars for day in days):
            return Missing.MISSING_SESSION
        return compute([bars[day] for day in days])


_ZERO = Decimal(0)


def _average_volume(bars: list[BarRow]) -> Decimal:
    return Decimal(sum(b.volume for b in bars[:-1])) / 20


def screen(
    question: Question, candidates: Sequence[Candidate], sessions: Sequence[date]
) -> dict[str, Any]:
    """`sessions` are all those of the dataset up to the one in question, which is the last."""
    tallies = {c.field: _Tally() for c in question.criteria}
    judged = [_judge(question, c, sessions, tallies) for c in candidates]
    order = {verdict: n for n, verdict in enumerate(reversed(Verdict))}
    judged.sort(key=lambda j: (j[0]["symbol"], j[0]["id"]))
    if question.order_by is not None:
        judged.sort(key=lambda j: j[1] or _ZERO, reverse=question.descending)
        judged.sort(key=lambda j: j[1] is None)  # what is not known goes last either way
    judged.sort(key=lambda j: order[j[0]["verdict"]])
    rows = [row for row, _ in judged]
    return {
        "session": sessions[-1].isoformat(),
        "counts": {v.value: sum(r["verdict"] == v for r in rows) for v in Verdict},
        "criteria": [
            {
                "field": c.field.value,
                "met": tallies[c.field].met,
                "not_met": tallies[c.field].not_met,
                "missing": {m.value: n for m, n in sorted(tallies[c.field].missing.items())},
                "availability": _availability(tallies[c.field]).value,
            }
            for c in question.criteria
        ],
        "rows": rows,
    }


def _judge(
    question: Question,
    candidate: Candidate,
    sessions: Sequence[date],
    tallies: dict[Field, _Tally],
) -> tuple[dict[str, Any], Decimal | None]:
    """The row, and the figure it is ordered by."""
    row: dict[str, Any] = {
        "id": str(candidate.id),
        "symbol": candidate.symbol,
        "name": candidate.name,
        "exchange": candidate.exchange.value,
        "instrument_type": candidate.instrument_type.value,
        "values": {},
        "missing": {},
        "flags": [],
        "market_cap_period": None,
    }
    if candidate.status is not ListingStatus.LISTED:
        return row | {"verdict": candidate.status.value}, None
    if candidate.instrument_type not in question.instrument_types:
        return row | {"verdict": Verdict.INSTRUMENT_TYPE.value}, None
    if candidate.exchange not in question.exchanges:
        return row | {"verdict": Verdict.EXCHANGE.value}, None
    measures = Measures(candidate, sessions)
    row["flags"] = [flag.value for flag in measures.flags]
    if question.exclude_flags.intersection(measures.flags):
        return row | {"verdict": Verdict.FLAGGED.value}, None

    answers: list[bool | None] = []
    for criterion in question.criteria:
        value, tally = measures.value(criterion.field), tallies[criterion.field]
        if isinstance(value, Missing):
            tally.missing[value] = tally.missing.get(value, 0) + 1
            answers.append(None)
        else:
            met = criterion.met(value)
            tally.met, tally.not_met = tally.met + met, tally.not_met + (not met)
            answers.append(met)
    verdict = _combine(answers, match_all=question.match_all)

    # Everything about those that met it; about the rest, only what decided it.
    asked = [c.field for c in question.criteria]
    shown = list(Field) if verdict is Verdict.MATCHED else asked
    for name in shown:
        value = measures.value(name)
        if isinstance(value, Missing):
            row["missing"][name.value] = value.value
        else:
            row["values"][name.value] = plain(value)
    if Field.MARKET_CAP.value in row["values"] and measures.market_cap_period:
        row["market_cap_period"] = measures.market_cap_period.isoformat()
    sorting = measures.value(question.order_by) if question.order_by else None
    return (
        row | {"verdict": verdict.value},
        sorting if isinstance(sorting, Decimal) else None,
    )


def _combine(answers: Sequence[bool | None], *, match_all: bool) -> Verdict:
    """An unknown never counts as met. It only matters if the known ones do not settle it."""
    if (False in answers) if match_all else (True in answers):
        return Verdict.NOT_MET if match_all else Verdict.MATCHED
    if None in answers:
        return Verdict.MISSING_DATA
    return Verdict.MATCHED if match_all else Verdict.NOT_MET


def _availability(tally: _Tally) -> Availability:
    if not tally.missing:
        return Availability.AVAILABLE
    if tally.met or tally.not_met:
        return Availability.PARTIAL
    return Availability.NOT_VALID if set(tally.missing) == {Missing.BEFORE_DATA} else (
        Availability.MISSING
    )  # fmt: skip


def plain(value: Decimal) -> str:
    """One way of writing each number: 1.50 and 1.5 are the same."""
    return format(value.normalize() + 0, "f")
