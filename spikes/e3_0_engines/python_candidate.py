"""Candidate B of the E3.0 comparison: a daily, long-only, cash-only engine.

A SPIKE, not the product's engine: decisions come written in the scenario, there is no strategy
language, no persistence and no metrics. The application does not import it.
"""

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent


class Unsupported(Exception):
    """The data does not say what happened, so there is no honest result to give."""


@dataclass(frozen=True)
class Bar:
    open: Decimal
    close: Decimal
    volume: int


class Market:
    """What is known. Asking for a later session than the current one is an error, not a price."""

    def __init__(self, scenario: dict[str, Any]) -> None:
        self.sessions: list[str] = scenario["sessions"]
        self.actions: list[dict[str, Any]] = scenario["actions"]
        self._bars = {
            symbol: [b and Bar(Decimal(b[0]), Decimal(b[1]), b[2]) for b in bars]
            for symbol, bars in scenario["bars"].items()
        }
        self.now = -1

    def bar(self, symbol: str, index: int) -> Bar | None:
        if index > self.now:
            raise LookupError(f"{self.sessions[index]} has not happened yet")
        return self._bars[symbol][index]

    def last_close(self, symbol: str) -> Decimal:
        for index in range(self.now, -1, -1):
            if bar := self.bar(symbol, index):
                return bar.close
        raise Unsupported(f"{symbol} never had a price")

    def mean_volume(self, symbol: str, sessions: int) -> Fraction:
        """Up to the current session. A session without a bar counts as no volume."""
        bars = [self.bar(symbol, i) for i in range(self.now - sessions + 1, self.now + 1) if i >= 0]
        return Fraction(sum(b.volume for b in bars if b), sessions)


@dataclass
class Order:
    id: int
    symbol: str
    decided_on: str
    asked: int
    quantity: int
    events: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class Result:
    label: str
    orders: dict[str, dict[str, Any]] = field(default_factory=dict)
    ledger: list[dict[str, Any]] = field(default_factory=list)
    cash: dict[str, Decimal] = field(default_factory=dict)
    positions: dict[str, int] = field(default_factory=dict)
    equity: dict[str, Decimal] = field(default_factory=dict)


def run(scenario: dict[str, Any]) -> Result:
    with localcontext(prec=34):
        return _run(scenario)


def _run(scenario: dict[str, Any]) -> Result:
    rules = scenario["rules"]
    fee, slip = Decimal(rules["commission_per_fill"]), Decimal(rules["slippage_bps"]) / 10_000
    market, result = Market(scenario), Result(scenario["label"])
    cash, held = Decimal(scenario["initial_cash"]), dict[str, int]()
    waiting: list[Order] = []

    def book(day: str, kind: str, symbol: str, amount: Decimal, **detail: Any) -> None:
        nonlocal cash
        cash += amount
        result.ledger.append(
            {"on": day, "kind": kind, "symbol": symbol, "cash": amount, "balance": cash, **detail}
        )

    def close(order: Order, **outcome: Any) -> None:
        result.orders[str(order.id)] = {
            "symbol": order.symbol,
            "decided_on": order.decided_on,
            "asked": order.asked,
            "events": order.events,
            **outcome,
        }

    for index, day in enumerate(market.sessions):
        # 1. Before the open: what happens to shares held and to orders still waiting.
        gone = set()
        for action in (a for a in market.actions if a["effective_on"] == day):
            symbol, shares = action["symbol"], held.get(action["symbol"], 0)
            if action["type"] == "split":
                ratio = Fraction(action["shares_after"], action["shares_before"])
                for order in waiting:
                    if order.symbol == symbol:
                        order.quantity = int(order.quantity * ratio)
                        order.events.append({"split": str(ratio), "quantity": order.quantity})
                whole = int(shares * ratio)
                part = shares * ratio - whole
                if shares:
                    held[symbol] = whole
                    # The last close, in new shares: the only price known before the open.
                    price = market.last_close(symbol) / _decimal(ratio)
                    book(day, "split", symbol, _decimal(part) * price, shares=whole)
            elif action["type"] == "cash_dividend":
                if shares:
                    book(day, "dividend", symbol, shares * Decimal(action["amount"]))
            elif action["type"] == "delisting":
                gone.add(symbol)
                if shares:
                    if action.get("amount") is None:
                        raise Unsupported(f"{symbol}: nobody says what its shareholders received")
                    book(day, "delisting", symbol, shares * Decimal(action["amount"]))
                    del held[symbol]
            else:
                raise Unsupported(action["type"])

        # 2. The open: only orders decided at an earlier close. Stable order: sales, then symbol.
        market.now = index
        for order in sorted(waiting, key=lambda o: (o.quantity > 0, o.symbol, o.id)):
            bar = market.bar(order.symbol, index)
            if order.symbol in gone:
                close(order, status="not_filled", reason="DELISTED")
                continue
            if bar is None:
                close(order, status="not_filled", reason="NO_BAR")
                continue
            price = bar.open * (1 + slip if order.quantity > 0 else 1 - slip)
            amount = -order.quantity * price - fee
            if cash + amount < 0:
                close(order, status="not_filled", reason="NOT_ENOUGH_CASH")
                continue
            if held.get(order.symbol, 0) + order.quantity < 0:
                close(order, status="not_filled", reason="NOT_HELD")
                continue
            book(day, "fill", order.symbol, amount, order=order.id, open=bar.open, price=price)
            held[order.symbol] = held.get(order.symbol, 0) + order.quantity
            if not held[order.symbol]:
                del held[order.symbol]
            close(order, status="filled", on=day, quantity=order.quantity, price=price)

        # 3. The close: value, and decide for the next session with what is known now.
        result.cash[day] = cash
        result.equity[day] = cash + sum(n * market.last_close(s) for s, n in held.items())
        waiting = []
        for d in (d for d in scenario["decisions"] if d["after_close_of"] == day):
            order = Order(d["id"], d["symbol"], day, d["quantity"], d["quantity"])
            if order.quantity > 0:
                volume = market.mean_volume(order.symbol, rules["volume_sessions"])
                cap = int(volume * Fraction(rules["volume_cap"]))
                if cap < order.quantity:
                    order.quantity = cap
                    order.events.append({"volume_cap": cap})
            waiting.append(order)

    for order in waiting:
        close(order, status="not_filled", reason="END_OF_DATA")
    result.positions = dict(sorted(held.items()))
    return result


def _decimal(value: Fraction) -> Decimal:
    return Decimal(value.numerator) / value.denominator


def load() -> dict[str, Any]:
    scenario: dict[str, Any] = json.loads((HERE / "scenario.json").read_text())
    return scenario


def lines(result: Result) -> Iterator[str]:
    for row in result.ledger:
        yield f"{row['on']} {row['kind']:<9} {row['symbol']} {row['cash']:>10} {row['balance']:>10}"


if __name__ == "__main__":
    print("\n".join(lines(run(load()))))
