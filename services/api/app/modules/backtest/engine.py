"""Cash, orders and positions, one session after another. Buying only, with one's own cash.

Each session has three moments: before the open, what companies do to their shares; at the open,
the orders decided at an earlier close; at the close, the value and the decisions for the next open.
Pure: no storage, and all that comes out is text and whole numbers with the same hash everywhere.
"""

import uuid
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from decimal import Decimal, localcontext
from enum import StrEnum
from fractions import Fraction
from typing import Any, Protocol

from app.modules.backtest.tape import TICKS, Tape, Track, Unsupported
from app.modules.market.dataset import ActionRow, ActionType
from app.modules.market.pit import ListingStatus
from app.modules.strategy.dsl import Delisting

ENGINE_VERSION = "backtest-1"  # raise it whenever the same run could get another result


class Side(StrEnum):
    BUY = "buy"
    SELL = "sell"


class Reason(StrEnum):
    """Why an order was not filled, at the time of deciding it or at the open."""

    NO_SLOT = "no_slot"
    NOT_ENOUGH_CASH = "not_enough_cash"
    TOO_EXPENSIVE = "too_expensive"  # one share is already more than a whole position
    TOO_VOLATILE = "too_volatile"
    TOO_ILLIQUID = "too_illiquid"
    VOLUME_UNKNOWN = "volume_unknown"
    VOLATILITY_UNKNOWN = "volatility_unknown"
    NO_PRICE = "no_price"
    SUSPENDED = "suspended"
    DELISTED = "delisted"
    NOTHING_LEFT = "nothing_left"  # after a reverse split
    END_OF_PERIOD = "end_of_period"


@dataclass(frozen=True)
class Costs:
    commission: Decimal
    slippage: Decimal  # 0.01 is 1 % against us


@dataclass
class Wanted:
    """A decision. With a reason, it is recorded but never sent."""

    side: Side
    track: Track
    quantity: int = 0
    limited_by: str | None = None
    why: list[dict[str, Any]] = field(default_factory=list)
    rejected: Reason | None = None


@dataclass
class Order:
    number: int
    side: Side
    track: Track
    quantity: int
    record: dict[str, Any]


@dataclass
class Position:
    track: Track
    shares: int
    opened: int  # index of the session
    trade: dict[str, Any]
    price: Decimal  # last known close, in today's shares
    priced: int  # the session of that close


@dataclass
class Book:
    cash: Decimal
    equity: Decimal
    positions: dict[uuid.UUID, Position] = field(default_factory=dict)
    waiting: list[Order] = field(default_factory=list)


class Policy(Protocol):
    def decide(self, tape: Tape, book: Book) -> tuple[Sequence[Wanted], dict[str, Any]]:
        """What to do at the next open, and notes about the session."""


Progress = Callable[[int, int], None]  # sessions done, and how many there are


def run(
    tape: Tape,
    first: int,
    last: int,
    cash: Decimal,
    costs: Costs,
    policy: Policy,
    progress: Progress | None = None,
    delisting: Delisting = Delisting.STOP,
) -> dict[str, Any]:
    """`progress` is told after each session, and may raise to stop. It changes nothing else."""
    with localcontext(prec=40):
        return _Run(tape, cash, costs, policy, delisting).through(first, last, progress)


def plain(value: Decimal) -> str:
    text = format(value.normalize(), "f")
    return "0" if text == "-0" else text


def _decimal(value: Fraction) -> Decimal:
    return Decimal(value.numerator) / value.denominator


class _Run:
    def __init__(
        self, tape: Tape, cash: Decimal, costs: Costs, policy: Policy, delisting: Delisting
    ) -> None:
        self.tape, self.costs, self.policy, self.delisting = tape, costs, policy, delisting
        self.book = Book(cash, cash)
        self.orders: list[dict[str, Any]] = []
        self.ledger: list[dict[str, Any]] = []
        self.trades: list[dict[str, Any]] = []
        self.sessions: list[dict[str, Any]] = []

    def through(self, first: int, last: int, progress: Progress | None) -> dict[str, Any]:
        for index in range(first, last + 1):
            if index > first:
                self.tape.before_open(index)
                self._companies(index)
                self.tape.open(index)
                self._fill(index)
            self.tape.close(index)
            self._value(index)
            self._decide()
            if progress:
                progress(index - first + 1, last - first + 1)
        for order in self.book.waiting:
            self._reject(order.record, Reason.END_OF_PERIOD)
        return {
            "orders": self.orders,
            "ledger": self.ledger,
            "trades": [self._text(trade) for trade in self.trades],
            "sessions": self.sessions,
            "open": [
                {
                    "trade": p.trade["number"],
                    "shares": p.shares,
                    "price": plain(p.price),
                    "priced_on": self.tape.days[p.priced].isoformat(),
                    "value": plain(p.shares * p.price),
                }
                for p in self._positions()
            ],
            "cash": plain(self.book.cash),
            "equity": plain(self.book.equity),
        }

    def _positions(self) -> Iterator[Position]:
        yield from sorted(self.book.positions.values(), key=lambda p: int(p.trade["number"]))

    @staticmethod
    def _text(trade: dict[str, Any]) -> dict[str, Any]:
        """The result exists only once it has been closed: before, it is an open position."""
        closed = trade["closed_on"] is not None
        shown = trade | {"result": trade["cash"] if closed else None}
        return {
            k: plain(v) if isinstance(v, Decimal) else v for k, v in shown.items() if k != "cash"
        }

    def _today(self, index: int) -> str:
        return self.tape.days[index].isoformat()

    # Before the open

    def _companies(self, index: int) -> None:
        """Splits, dividends and delistings of what is held or about to be bought."""
        touched = {p.track.id: p.track for p in self._positions()}
        touched |= {o.track.id: o.track for o in self.book.waiting}
        for track in touched.values():
            position = self.book.positions.get(track.id)
            now, gone = list[ActionRow](), None
            for action, due in zip(track.actions, track.due, strict=True):
                known = action.available_at <= self.tape.now
                if action.action_type is ActionType.DELISTING:
                    # The notice can come late. Until then there are only sessions without a price.
                    gone = action if known and due <= index else gone
                elif due == index and action.action_type in (
                    ActionType.SPLIT,
                    ActionType.CASH_DIVIDEND,
                ):
                    if not known:
                        self._stop("late_action", track, index)
                    now.append(action)
            if len(now) + (gone is not None and bool(now)) > 1:
                self._stop("several_actions", track, index)  # the order would change the result
            for action in now:
                if action.action_type is ActionType.SPLIT:
                    self._split(track, position, action, index)
                elif position:
                    self._dividend(position, action, index)
            if gone and position:
                self._delist(position, gone, index)

    def _stop(self, code: str, track: Track, index: int) -> None:
        raise Unsupported(code, self.tape.name(track), self.tape.days[index])

    def _split(
        self, track: Track, position: Position | None, action: ActionRow, index: int
    ) -> None:
        ratio = Fraction(action.shares_after or 1, action.shares_before or 1)
        for order in [o for o in self.book.waiting if o.track is track]:
            if order.side is Side.BUY:
                order.quantity = int(order.quantity * ratio)
                order.record["events"].append(
                    {"on": self._today(index), "kind": "split", "quantity": order.quantity}
                )
                if not order.quantity:
                    self.book.waiting.remove(order)
                    self._reject(order.record, Reason.NOTHING_LEFT)
        if not position:
            return
        whole = int(position.shares * ratio)
        part = position.shares * ratio - whole
        # The last close is the only price known before the open.
        position.price = position.price / _decimal(ratio)
        paid = _decimal(part) * position.price
        position.shares = whole
        self._book(index, "split", position, paid, price=position.price)
        if not whole:
            self._close(position, index, "split")

    def _dividend(self, position: Position, action: ActionRow, index: int) -> None:
        """For who held it at the previous close, on the first day without the right to it."""
        if action.amount is None:
            return self._stop("unknown_amount", position.track, index)
        self._book(
            index, "dividend", position, position.shares * action.amount, price=action.amount
        )

    def _delist(self, position: Position, action: ActionRow, index: int) -> None:
        """With what was announced. An assumption always has a name of its own, never that one."""
        if action.amount is not None:
            how, price = "delisting", action.amount
        elif self.delisting is Delisting.NOTHING:
            how, price = "delisting_nothing", Decimal(0)
        elif self.delisting is Delisting.LAST_PRICE:
            how, price = "delisting_last_price", position.price
        else:
            return self._stop("unknown_amount", position.track, index)
        amount = position.shares * price
        position.shares = 0
        self._book(index, how, position, amount, price=price)
        self._close(position, index, how)

    def _close(self, position: Position, index: int, how: str) -> None:
        position.trade |= {
            "closed_on": self._today(index),
            "closed_by": how,
            "sessions": index - position.opened + 1,
        }
        del self.book.positions[position.track.id]
        for order in [o for o in self.book.waiting if o.track is position.track]:
            self.book.waiting.remove(order)
            self._reject(order.record, Reason.NOTHING_LEFT if how == "split" else Reason.DELISTED)

    # The open

    def _fill(self, index: int) -> None:
        """Sales first. Then purchases, in the order in which they were chosen."""
        due = sorted(self.book.waiting, key=lambda o: (o.side is Side.BUY, o.number))
        self.book.waiting = []
        for order in due:
            opening = self.tape.opening(order.track, index)
            if opening is None:
                self._without_price(order, index)
                continue
            price = Decimal(opening) / TICKS
            if order.side is Side.BUY:
                self._buy(order, index, price)
            else:
                self._sell(order, index, price)

    def _without_price(self, order: Order, index: int) -> None:
        status = self.tape.status(order.track)
        reason = {
            ListingStatus.SUSPENDED: Reason.SUSPENDED,
            ListingStatus.DELISTED: Reason.DELISTED,
        }.get(status, Reason.NO_PRICE)
        if order.side is Side.BUY:
            return self._reject(order.record, reason)
        order.record["events"].append(
            {"on": self._today(index), "kind": "retry", "reason": reason.value}
        )
        self.book.waiting.append(order)

    def _buy(self, order: Order, index: int, opening: Decimal) -> None:
        price = opening * (1 + self.costs.slippage)
        amount = order.quantity * price + self.costs.commission
        if amount > self.book.cash:
            order.record["events"].append(
                {"on": self._today(index), "kind": "short_of", "amount": plain(amount)}
            )
            return self._reject(order.record, Reason.NOT_ENOUGH_CASH)
        trade: dict[str, Any] = {
            "number": len(self.trades) + 1,
            "instrument": str(order.track.id),
            "symbol": self.tape.name(order.track),
            "opened_on": self._today(index),
            "bought_by": order.number,
            "bought": order.quantity,
            "sold_by": None,
            "closed_on": None,
            "closed_by": None,
            "sessions": None,
            "paid": amount,
            "commissions": Decimal(0),
            "slippage": Decimal(0),
            "dividends": Decimal(0),
            "cash": Decimal(0),  # all that came in minus all that went out
        }
        self.trades.append(trade)
        position = Position(order.track, order.quantity, index, trade, opening, index)
        self.book.positions[order.track.id] = position
        self._filled(order, position, index, opening, price, -amount)

    def _sell(self, order: Order, index: int, opening: Decimal) -> None:
        position = self.book.positions[order.track.id]
        price = opening * (1 - self.costs.slippage)
        amount = position.shares * price - self.costs.commission
        if self.book.cash + amount < 0:  # the commission is more than all there is
            order.record["events"].append(
                {"on": self._today(index), "kind": "retry", "reason": "not_enough_cash"}
            )
            self.book.waiting.append(order)
            return
        order.quantity = position.shares
        position.shares = 0
        position.trade["sold_by"] = order.number
        self._filled(order, position, index, opening, price, amount)
        self._close(position, index, "sale")

    def _filled(
        self,
        order: Order,
        position: Position,
        index: int,
        opening: Decimal,
        price: Decimal,
        amount: Decimal,
    ) -> None:
        slippage = abs(price - opening) * order.quantity
        position.trade["commissions"] += self.costs.commission
        position.trade["slippage"] += slippage
        order.record |= {
            "status": "filled",
            "trade": position.trade["number"],
            "filled_on": self._today(index),
            "filled": order.quantity,
            "open": plain(opening),
            "price": plain(price),
            "commission": plain(self.costs.commission),
            "slippage": plain(slippage),
        }
        self._book(index, order.side.value, position, amount, price=price, order=order.number)

    def _book(
        self, index: int, kind: str, position: Position, amount: Decimal, price: Decimal,
        order: int | None = None,
    ) -> None:  # fmt: skip
        self.book.cash += amount
        trade = position.trade
        if kind == "dividend":
            trade["dividends"] += amount
        trade["cash"] += amount
        self.ledger.append(
            {
                "on": self._today(index),
                "kind": kind,
                "trade": trade["number"],
                "order": order,
                "symbol": self.tape.name(position.track),
                "shares": position.shares,  # after it
                "price": plain(price),
                "amount": plain(amount),
                "balance": plain(self.book.cash),
            }
        )

    def _reject(self, record: dict[str, Any], reason: Reason) -> None:
        record |= {"status": "rejected", "reason": reason.value}

    # The close

    def _value(self, index: int) -> None:
        old = []
        invested = Decimal(0)
        for position in self._positions():
            closes = self.tape.window(position.track, "close", index, index)
            if closes:
                position.price, position.priced = Decimal(int(closes[0])) / TICKS, index
            else:
                old.append(self.tape.name(position.track))
            invested += position.shares * position.price
        self.book.equity = self.book.cash + invested
        self.sessions.append(
            {
                "on": self._today(index),
                "cash": plain(self.book.cash),
                "equity": plain(self.book.equity),
                "positions": len(self.book.positions),
                "old_prices": old,  # held, but valued with an earlier close
            }
        )

    def _decide(self) -> None:
        wanted, notes = self.policy.decide(self.tape, self.book)
        self.sessions[-1] |= notes
        day = self.sessions[-1]["on"]
        for one in wanted:
            if not one.rejected and self.tape.hides_split(one.track):
                self._stop("late_action", one.track, self.tape.closed)
            position = self.book.positions.get(one.track.id)
            record: dict[str, Any] = {
                "number": len(self.orders) + 1,
                "side": one.side.value,
                "instrument": str(one.track.id),
                "symbol": self.tape.name(one.track),
                "decided_on": day,
                "quantity": one.quantity,
                "limited_by": one.limited_by,
                "why": one.why,
                "events": [],
                "status": "waiting",
                "reason": None,
                "trade": position.trade["number"] if position else None,
                "filled_on": None,
                "filled": 0,
                "open": None,
                "price": None,
                "commission": None,
                "slippage": None,
            }
            self.orders.append(record)
            if one.rejected:
                self._reject(record, one.rejected)
            else:
                self.book.waiting.append(
                    Order(record["number"], one.side, one.track, one.quantity, record)
                )
