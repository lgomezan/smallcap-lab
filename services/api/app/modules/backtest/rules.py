"""Reads a strategy at the close of a session: what to sell, what to buy and how much.

A figure that cannot be known makes a condition fail. It is counted, never replaced.
"""

from collections import Counter
from collections.abc import Sequence
from datetime import timedelta
from decimal import Decimal
from fractions import Fraction
from typing import Any

from app.modules.backtest.engine import Book, Costs, Reason, Side, Wanted, plain
from app.modules.backtest.tape import TICKS, Tape, Track
from app.modules.market.pit import ListingStatus
from app.modules.screener.engine import MAX_CAP_AGE_DAYS
from app.modules.strategy.dsl import (
    BarField,
    BarValue,
    Change,
    Condition,
    Number,
    Op,
    Priority,
    Rolling,
    StrategyRules,
    Summary,
)

Figure = int | Fraction


class RulesPolicy:
    def __init__(self, rules: StrategyRules, costs: Costs) -> None:
        self.rules, self.costs = rules, costs

    def decide(self, tape: Tape, book: Book) -> tuple[Sequence[Wanted], dict[str, Any]]:
        exits, unknown = self._exits(tape, book)
        entries, seen = self._entries(tape, book)
        notes = {"universe": dict(sorted(seen.items())), "exits_unknown": unknown}
        return [*exits, *entries], notes

    # Selling

    def _exits(self, tape: Tape, book: Book) -> tuple[list[Wanted], list[str]]:
        exits, unknown = [], []
        leaving = {o.track.id for o in book.waiting}
        for position in sorted(book.positions.values(), key=lambda p: int(p.trade["number"])):
            if position.track.id in leaving:
                continue
            why = []
            for number, rule in enumerate(self.rules.exit.any, 1):
                met, detail = _test(tape, position.track, rule)
                if met:
                    why.append({"condition": number} | detail)
                elif met is None:
                    unknown.append(tape.name(position.track))
            held = tape.closed - position.opened + 1
            if held >= self.rules.exit.max_sessions:
                why.append({"condition": "max_sessions", "left": str(held)})
            if why:
                exits.append(Wanted(Side.SELL, position.track, position.shares, why=why))
        return exits, sorted(set(unknown))

    # Buying

    def _entries(self, tape: Tape, book: Book) -> tuple[list[Wanted], Counter[str]]:
        seen = Counter[str]()
        chosen: list[tuple[Fraction, Wanted]] = []
        for track in tape.tracks:
            if tape.symbol(track) is None:
                continue  # it did not exist yet
            if track.id in book.positions:
                seen["held"] += 1
                continue
            reason, why = self._judge(tape, track)
            seen[reason] += 1
            if reason == "matched":
                chosen.append((self._rank(tape, track), Wanted(Side.BUY, track, why=why)))
        # Stable: with the same money, by identifier, which is the order of the tape.
        chosen.sort(key=lambda pair: -pair[0])
        self._size(tape, book, [wanted for _, wanted in chosen])
        return [wanted for _, wanted in chosen], seen

    def _judge(self, tape: Tape, track: Track) -> tuple[str, list[dict[str, Any]]]:
        universe, today = self.rules.universe, tape.closed
        status = tape.status(track)
        if status is not ListingStatus.LISTED:
            return status.value, []
        symbol = tape.symbol(track)
        if symbol is None or symbol.exchange not in universe.exchanges:
            return "other_exchange", []
        if track.instrument_type not in universe.instrument_types:
            return "other_type", []
        closes = tape.window(track, "close", today, today)
        if not closes:
            return "no_price", []
        if universe.minimum_close and closes[0] < Fraction(universe.minimum_close) * TICKS:
            return "low_price", []
        if limits := universe.market_cap:
            cap = tape.market_cap(track)
            if cap is None:
                return "market_cap_unknown", []
            if tape.days[today] - cap.period_end > timedelta(days=MAX_CAP_AGE_DAYS):
                return "market_cap_outdated", []
            if (limits.minimum and cap.value < limits.minimum) or (
                limits.maximum and cap.value > limits.maximum
            ):
                return "other_market_cap", []
        if liquidity := universe.liquidity:
            traded = _mean(tape.window(track, "dollars", today - liquidity.sessions, today - 1))
            if traded is None:
                return "missing_sessions", []
            if traded < Fraction(liquidity.minimum_dollar_volume) * TICKS:
                return "illiquid", []
        why = []
        for number, rule in enumerate(self.rules.entry.all, 1):
            met, detail = _test(tape, track, rule)
            if met is None:
                return "missing_sessions", []
            if not met:
                return "not_met", []
            why.append({"condition": number} | detail)
        return "matched", why

    def _recent(self, tape: Tape, track: Track, name: str) -> Fraction | None:
        sessions = self.rules.portfolio.volume_sessions
        return _mean(tape.window(track, name, tape.closed - sessions + 1, tape.closed))

    def _rank(self, tape: Tape, track: Track) -> Fraction:
        if self.rules.portfolio.priority is Priority.INSTRUMENT_ID:
            return Fraction(0)
        return self._recent(tape, track, "dollars") or Fraction(0)

    def _size(self, tape: Tape, book: Book, chosen: list[Wanted]) -> None:
        """With what is there at the close. A sale still to be made gives no room and no cash."""
        slots = self.rules.portfolio.max_positions - len(book.positions)
        cash = Fraction(book.cash)
        commission = Fraction(self.costs.commission)
        for wanted in chosen:
            if not slots:
                wanted.rejected = Reason.NO_SLOT
                continue
            close = tape.window(wanted.track, "close", tape.closed, tape.closed)
            if not close:
                raise AssertionError("A match has a price")
            price = Fraction(close[0], TICKS) * Fraction(1 + self.costs.slippage)
            limits = self._limits(tape, book, wanted.track, price, cash - commission)
            if isinstance(limits, Reason):
                wanted.rejected = limits
                continue
            limit = min(limits, key=lambda reason: limits[reason])
            wanted.quantity = max(limits[limit], 0)
            if not wanted.quantity:
                wanted.rejected = limit
                continue
            wanted.limited_by = None if limit is Reason.TOO_EXPENSIVE else limit.value
            slots -= 1
            cash -= wanted.quantity * price + commission

    def _limits(
        self, tape: Tape, book: Book, track: Track, price: Fraction, cash: Fraction
    ) -> dict[Reason, int] | Reason:
        """How many shares fit in each limit. The first of the smallest is the one told."""
        sizing, equity = self.rules.sizing, Fraction(book.equity)
        limits = {
            Reason.TOO_EXPENSIVE: int(equity * Fraction(sizing.position_fraction) / price),
            Reason.NOT_ENOUGH_CASH: int(cash / price),
        }
        volume = self._recent(tape, track, "volume")
        if volume is None:
            return Reason.VOLUME_UNKNOWN
        limits[Reason.TOO_ILLIQUID] = int(volume * Fraction(self.rules.portfolio.volume_fraction))
        if risk := sizing.risk:
            move = average_true_range(tape, track, risk.atr_sessions)
            if not move:
                return Reason.VOLATILITY_UNKNOWN
            limits[Reason.TOO_VOLATILE] = int(
                equity * Fraction(risk.fraction) / (move / TICKS * Fraction(risk.atr_times))
            )
        return limits


def _mean(values: Sequence[Figure] | Sequence[Fraction] | None) -> Fraction | None:
    return None if values is None else Fraction(sum(values)) / len(values)


def average_true_range(tape: Tape, track: Track, sessions: int) -> Fraction | None:
    """Plain mean of the largest of the day's range and the jumps from the previous close."""
    first = tape.closed - sessions
    high = tape.window(track, "high", first, tape.closed)
    low = tape.window(track, "low", first, tape.closed)
    close = tape.window(track, "close", first, tape.closed)
    if high is None or low is None or close is None:
        return None
    ranges = []
    for i in range(1, sessions + 1):
        top, bottom, before = Fraction(high[i]), Fraction(low[i]), Fraction(close[i - 1])
        ranges.append(max(top - bottom, abs(top - before), abs(bottom - before)))
    return _mean(ranges)


def _figure(tape: Tape, track: Track, operand: BarValue | Rolling | Change) -> Figure | None:
    today = tape.closed
    match operand:
        case BarValue():
            day = today - operand.sessions_ago
            found = tape.window(track, operand.field.value, day, day)
            return found[0] if found else None
        case Rolling():
            last = today if operand.includes_today else today - 1
            values = tape.window(track, operand.field.value, last - operand.sessions + 1, last)
            if values is None:
                return None
            match operand.summary:
                case Summary.MAX:
                    figure: Figure = max(values)
                case Summary.MIN:
                    figure = min(values)
                case Summary.MEAN:
                    figure = Fraction(sum(values)) / len(values)
            return figure * Fraction(operand.times)
        case Change():
            first, final = today - operand.sessions, today
            before = tape.window(track, "close", first, first)
            after = tape.window(track, "close", final, final)
            return Fraction(after[0]) / Fraction(before[0]) - 1 if before and after else None


def _is_price(operand: BarValue | Rolling | Change) -> bool:
    return not isinstance(operand, Change) and operand.field is not BarField.VOLUME


def _test(tape: Tape, track: Track, rule: Condition) -> tuple[bool | None, dict[str, Any]]:
    """Whether it is met, or None if it cannot be known, with the figures that were compared."""
    scale = TICKS if _is_price(rule.left) else 1
    left = _figure(tape, track, rule.left)
    if isinstance(rule.right, Number):
        right: Figure | None = Fraction(rule.right.value) * scale
    else:
        right = _figure(tape, track, rule.right)
    if left is None or right is None:
        return None, {}
    met = {
        Op.GT: left > right,
        Op.GTE: left >= right,
        Op.LT: left < right,
        Op.LTE: left <= right,
    }[rule.op]
    return met, {"left": _shown(left, scale), "op": rule.op.value, "right": _shown(right, scale)}


def _shown(value: Figure, scale: int) -> str:
    """Rounded only to be read: the comparison was exact."""
    exact = Fraction(value) / scale
    return plain((Decimal(exact.numerator) / exact.denominator).quantize(Decimal("0.000001")))
