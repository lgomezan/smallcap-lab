"""Rules that decide whether a dataset can be trusted. A critical failure blocks it."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import StrEnum
from itertools import pairwise
from typing import Any

from app.modules.market.calendar import is_session, sessions_between
from app.modules.market.dataset import (
    ActionRow,
    ActionType,
    BarRow,
    Dataset,
    FactRow,
    FloatRow,
    Metric,
    SymbolRow,
)
from app.modules.market.pit import AbsenceReason, explain_absences

RULES_VERSION = "1"
MAX_SAMPLES = 5
EXTREME_MOVE = Decimal(2)  # price doubled or halved overnight with no split
SPLIT_TOLERANCE = Decimal("1.6")  # a normal overnight move on top of the split
HINDSIGHT = datetime(9999, 1, 1, tzinfo=UTC)


class Severity(StrEnum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


RULES: dict[str, Severity] = {
    "ohlc_inconsistent": Severity.CRITICAL,
    "price_not_positive": Severity.CRITICAL,
    "volume_negative": Severity.CRITICAL,
    "duplicate_bar": Severity.CRITICAL,
    "unknown_source": Severity.CRITICAL,
    "unknown_instrument": Severity.CRITICAL,
    "bar_without_session": Severity.CRITICAL,
    "bar_outside_listing": Severity.CRITICAL,
    "symbol_overlap": Severity.CRITICAL,
    "available_before_published": Severity.CRITICAL,
    "split_not_in_prices": Severity.CRITICAL,
    "extreme_move": Severity.WARNING,
    "unexplained_absence": Severity.WARNING,
    "publication_time_unknown": Severity.WARNING,
    "universe_incomplete": Severity.WARNING,
    "source_gap": Severity.INFO,
    "zero_volume": Severity.INFO,
}


@dataclass(frozen=True)
class Assessment:
    checks: list[dict[str, Any]]
    coverage: dict[str, Any]

    @property
    def blocked(self) -> bool:
        return any(c["count"] and c["severity"] == Severity.CRITICAL for c in self.checks)


def assess(data: Dataset) -> Assessment:
    findings: dict[str, list[str]] = defaultdict(list)
    labels = {i.id: i.external_id for i in data.instruments}
    symbols: dict[Any, list[SymbolRow]] = defaultdict(list)
    for symbol in data.symbols:
        symbols[symbol.instrument_id].append(symbol)

    by_instrument: dict[Any, dict[date, BarRow]] = defaultdict(dict)
    for bar in data.bars:
        where = f"{labels.get(bar.instrument_id, bar.instrument_id)} {bar.session_date}"
        for rule in _bar_problems(bar, data, symbols):
            findings[rule].append(where)
        if bar.session_date in by_instrument[bar.instrument_id]:
            findings["duplicate_bar"].append(where)
        by_instrument[bar.instrument_id].setdefault(bar.session_date, bar)

    _check_symbols(data, labels, findings)
    _check_times(data, labels, findings)
    if not data.universe_complete:
        findings["universe_incomplete"].append(data.source.id)
    findings["source_gap"] += [day.isoformat() for day in data.source_gaps]

    absences: Counter[str] = Counter()
    present = 0
    for instrument in data.instruments:
        bars = by_instrument[instrument.id]
        actions = [a for a in data.actions if a.instrument_id == instrument.id]
        splits = {a.effective_on: a for a in actions if a.action_type is ActionType.SPLIT}
        _check_moves(labels[instrument.id], bars, splits, findings)
        for absence in explain_absences(
            set(bars),
            symbols[instrument.id],
            actions,
            data.source_gaps,
            data.first_session,
            data.last_session,
            HINDSIGHT,
        ):
            absences[absence.reason] += absence.sessions
            if absence.reason is AbsenceReason.UNKNOWN:
                findings["unexplained_absence"].append(
                    f"{labels[instrument.id]} {absence.first_session} ({absence.sessions})"
                )
        present += sum(
            is_session(day) and any(_in_force(s, day) for s in symbols[instrument.id])
            for day in bars
        )
    out_of_market = (AbsenceReason.NOT_LISTED, AbsenceReason.DELISTED, AbsenceReason.SUSPENDED)
    expected = present + sum(n for r, n in absences.items() if r not in out_of_market)

    facts = {f.instrument_id for f in data.facts}
    coverage = {
        "instruments": len(data.instruments),
        "delisted": len(
            {a.instrument_id for a in data.actions if a.action_type is ActionType.DELISTING}
        ),
        "sessions": len(sessions_between(data.first_session, data.last_session)),
        "bars": len(data.bars),
        "bars_expected": expected,
        "bars_absent": {reason.value: absences[reason] for reason in AbsenceReason},
        "with_fundamentals": len(facts),
        "with_market_cap": len(
            {f.instrument_id for f in data.facts if f.metric is Metric.MARKET_CAP}
        ),
        "with_float": len({f.instrument_id for f in data.floats}),
        "corporate_actions": len(data.actions),
        "universe_complete": data.universe_complete,
    }
    checks = [
        {
            "code": code,
            "severity": severity.value,
            "count": len(findings[code]),
            "samples": sorted(findings[code])[:MAX_SAMPLES],
        }
        for code, severity in RULES.items()
    ]
    return Assessment(checks, coverage)


def _bar_problems(bar: BarRow, data: Dataset, symbols: dict[Any, list[SymbolRow]]) -> list[str]:
    problems = []
    if min(bar.open, bar.high, bar.low, bar.close) <= 0:
        problems.append("price_not_positive")
    if bar.high < max(bar.open, bar.close) or bar.low > min(bar.open, bar.close):
        problems.append("ohlc_inconsistent")
    if bar.volume < 0:
        problems.append("volume_negative")
    if bar.volume == 0:
        problems.append("zero_volume")
    if bar.source_id != data.source.id:
        problems.append("unknown_source")
    if not is_session(bar.session_date):
        problems.append("bar_without_session")
    if bar.instrument_id not in symbols:
        problems.append("unknown_instrument")
    elif not any(_in_force(s, bar.session_date) for s in symbols[bar.instrument_id]):
        problems.append("bar_outside_listing")
    return problems


def _in_force(symbol: SymbolRow, day: date) -> bool:
    return symbol.valid_from <= day and (symbol.valid_to is None or day <= symbol.valid_to)


def _check_symbols(data: Dataset, labels: dict[Any, str], findings: dict[str, list[str]]) -> None:
    """At any moment, a ticker names one instrument and an instrument has one ticker."""
    groups: dict[object, list[SymbolRow]] = defaultdict(list)
    for symbol in data.symbols:
        groups[symbol.symbol].append(symbol)
        groups[symbol.instrument_id].append(symbol)
    for key, periods in groups.items():
        periods.sort(key=lambda s: s.valid_from)
        for one, following in pairwise(periods):
            if one.valid_to is None or one.valid_to >= following.valid_from:
                label = labels.get(key, str(key)) if not isinstance(key, str) else key
                findings["symbol_overlap"].append(f"{label} {following.valid_from}")


def _check_times(data: Dataset, labels: dict[Any, str], findings: dict[str, list[str]]) -> None:
    rows: list[ActionRow | FactRow | FloatRow] = [*data.actions, *data.facts, *data.floats]
    for row in rows:
        where = f"{labels.get(row.instrument_id)} {row.available_at:%Y-%m-%d}"
        if row.published_at is None:
            findings["publication_time_unknown"].append(where)
        elif row.available_at < row.published_at:
            findings["available_before_published"].append(where)


def _check_moves(
    label: str, bars: dict[date, BarRow], splits: dict[date, Any], findings: dict[str, list[str]]
) -> None:
    for before, after in pairwise(sorted(bars)):
        close, opening = bars[before].close, bars[after].open
        if close <= 0 or opening <= 0:
            continue
        # A split may fall on a session without a bar, so it counts from the previous one on.
        expected = Decimal(1)
        found = [s for day, s in splits.items() if before < day <= after]
        for split in found:
            expected *= Decimal(split.shares_before) / Decimal(split.shares_after)
        ratio = opening / close / expected
        limit = SPLIT_TOLERANCE if found else EXTREME_MOVE
        if ratio >= limit or ratio <= 1 / limit:
            rule = "split_not_in_prices" if found else "extreme_move"
            findings[rule].append(f"{label} {after}")
