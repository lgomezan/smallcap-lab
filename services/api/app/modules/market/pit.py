"""What was known about an instrument at a given moment. Pure functions, no storage.

Every function takes `as_of` and drops what became available later, so that a screen, a
replay or a backtest built on them cannot see the future.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from fractions import Fraction

from app.modules.market.calendar import NEW_YORK, last_complete_session, sessions_between
from app.modules.market.dataset import (
    ActionRow,
    ActionType,
    BarRow,
    FactRow,
    FloatRow,
    SymbolRow,
)


class ListingStatus(StrEnum):
    LISTED = "listed"
    SUSPENDED = "suspended"
    DELISTED = "delisted"


class AbsenceReason(StrEnum):
    """Why a session has no bar. An absent bar is never filled in."""

    NOT_LISTED = "not_listed"
    SUSPENDED = "suspended"
    DELISTED = "delisted"
    NO_COVERAGE = "no_coverage"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Absence:
    first_session: date
    last_session: date
    sessions: int
    reason: AbsenceReason


def market_date(as_of: datetime) -> date:
    return as_of.astimezone(NEW_YORK).date()


def known_actions(actions: Iterable[ActionRow], as_of: datetime) -> list[ActionRow]:
    known = [a for a in actions if a.available_at <= as_of]
    return sorted(known, key=lambda a: (a.effective_on, a.available_at, a.action_type))


def splits_in_force(actions: Iterable[ActionRow], as_of: datetime, day: date) -> list[ActionRow]:
    """Splits known at `as_of` that already apply to the prices of `day`."""
    known = known_actions(actions, as_of)
    return [a for a in known if a.action_type is ActionType.SPLIT and a.effective_on <= day]


def adjust(bars: Sequence[BarRow], splits: Sequence[ActionRow]) -> list[BarRow]:
    """Expresses every bar in the shares of the last one. Dividends are left out.

    `splits` decides what is known: with a later split the same past day has other figures.
    """
    adjusted = []
    for bar in bars:
        factor = Fraction(1)  # old shares per new share
        for split in splits:
            if bar.session_date < split.effective_on and split.shares_before and split.shares_after:
                factor *= Fraction(split.shares_before, split.shares_after)
        adjusted.append(
            replace(
                bar,
                open=_decimal(bar.open, factor),
                high=_decimal(bar.high, factor),
                low=_decimal(bar.low, factor),
                close=_decimal(bar.close, factor),
                volume=round(bar.volume / factor),
            )
        )
    return adjusted


def _decimal(price: Decimal, factor: Fraction) -> Decimal:
    exact = price * factor.numerator / factor.denominator
    return exact.quantize(Decimal("0.000001"))


def known_symbols(
    symbols: Iterable[SymbolRow], actions: Iterable[ActionRow], as_of: datetime
) -> list[SymbolRow]:
    """Periods already begun. The end of the last one is told only if it was public."""
    today = market_date(as_of)
    begun = sorted((s for s in symbols if s.valid_from <= today), key=lambda s: s.valid_from)
    if begun and listing_status(actions, as_of) is not ListingStatus.DELISTED:
        begun[-1] = replace(begun[-1], valid_to=None)
    return begun


def listing_status(actions: Iterable[ActionRow], as_of: datetime) -> ListingStatus:
    return _status_on(market_date(as_of), known_actions(actions, as_of))


def _status_on(day: date, known: Sequence[ActionRow]) -> ListingStatus:
    status = ListingStatus.LISTED
    for action in known:
        if action.effective_on > day:
            break
        match action.action_type:
            case ActionType.DELISTING:
                return ListingStatus.DELISTED
            case ActionType.SUSPENSION:
                status = ListingStatus.SUSPENDED
            case ActionType.RESUMPTION:
                status = ListingStatus.LISTED
    return status


def known_facts(facts: Iterable[FactRow], as_of: datetime) -> list[FactRow]:
    """For each metric and period, the last revision published by then."""
    latest: dict[tuple[str, date], FactRow] = {}
    for fact in facts:
        if fact.available_at > as_of:
            continue
        key = (fact.metric, fact.period_end)
        if key not in latest or fact.revision > latest[key].revision:
            latest[key] = fact
    return [latest[key] for key in sorted(latest)]


def known_float(floats: Iterable[FloatRow], as_of: datetime) -> FloatRow | None:
    """None when nobody had measured it: a later figure is never carried backwards."""
    known = [f for f in floats if f.available_at <= as_of]
    return max(known, key=lambda f: (f.observed_on, f.available_at), default=None)


def explain_absences(
    present: set[date],
    symbols: Sequence[SymbolRow],
    actions: Iterable[ActionRow],
    source_gaps: Iterable[date],
    start: date,
    end: date,
    as_of: datetime,
) -> list[Absence]:
    """Sessions without a bar, grouped, each with the reason that could be known at `as_of`.

    Days without a session (weekends and holidays) are not absences.
    """
    last = last_complete_session(as_of)
    if last is None or not symbols:
        return []
    listed_from = min(s.valid_from for s in symbols)
    known, gaps = known_actions(actions, as_of), set(source_gaps)
    absences: list[Absence] = []
    previous_missing = False
    for session in sessions_between(start, min(end, last)) if start <= last else []:
        day = session.session_date
        if day in present:
            previous_missing = False
            continue
        status = _status_on(day, known)
        if day < listed_from:
            reason = AbsenceReason.NOT_LISTED
        elif status is not ListingStatus.LISTED:
            reason = AbsenceReason(status.value)
        else:
            reason = AbsenceReason.NO_COVERAGE if day in gaps else AbsenceReason.UNKNOWN
        if previous_missing and absences[-1].reason is reason:
            group = absences[-1]
            absences[-1] = replace(group, last_session=day, sessions=group.sessions + 1)
        else:
            absences.append(Absence(day, day, 1, reason))
        previous_missing = True
    return absences
