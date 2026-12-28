"""The simulator against figures worked out by hand. Every price here is SINTETICO/DEMO."""

import json
import uuid
from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.orm import Session

from app import cli
from app.core.config import get_settings
from app.core.errors import ApiError
from app.modules.backtest import engine, service, words
from app.modules.backtest.engine import Book, Costs, Side, Wanted
from app.modules.backtest.rules import RulesPolicy
from app.modules.backtest.tape import Listing, LookAhead, Tape, Track, Unsupported
from app.modules.identity.models import User
from app.modules.market import service as market_service
from app.modules.market import synthetic
from app.modules.market.bars import BarStore
from app.modules.market.calendar import new_york, sessions_between
from app.modules.market.dataset import (
    ActionRow,
    ActionType,
    BarRow,
    Dataset,
    Exchange,
    FactRow,
    InstrumentType,
    Metric,
    SymbolRow,
)
from app.modules.market.models import DatasetSnapshot
from app.modules.strategy.dsl import Delisting, StrategyDefinition, digest, to_json
from app.modules.strategy.models import Strategy, StrategyVersion
from app.modules.strategy.templates import TEMPLATES

Json = dict[str, Any]
ANYONE = uuid.UUID(int=1)  # synthetic data are for everybody
Bars = Sequence[tuple[str, str, int] | None]  # open, close and volume
SPIKE = Path(__file__).parents[3] / "spikes" / "e3_0_engines"
FIRST, SOURCE = date(2022, 1, 3), "demo"
FREE = Costs(Decimal(0), Decimal(0))


def days(first: date, count: int) -> list[date]:
    return [s.session_date for s in sessions_between(first, first + timedelta(days=60))][:count]


def key(symbol: str) -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_DNS, symbol)


def listing(
    symbol: str, bars: Bars, *actions: ActionRow, first: date = FIRST, cap: FactRow | None = None
) -> Listing:
    rows = [
        BarRow(
            key(symbol), day, Decimal(bar[0]),
            max(Decimal(bar[0]), Decimal(bar[1])), min(Decimal(bar[0]), Decimal(bar[1])),
            Decimal(bar[1]), bar[2], SOURCE,
        )
        for day, bar in zip(days(first, len(bars)), bars, strict=True)
        if bar
    ]  # fmt: skip
    name = SymbolRow(key(symbol), symbol, symbol, Exchange.NASDAQ, first, None, SOURCE)
    caps = [cap] if cap else []
    return Listing(key(symbol), InstrumentType.COMMON_STOCK, [name], actions, caps, rows)


def action(
    symbol: str, kind: ActionType, on: date, known: datetime | None = None, **extra: Any
) -> ActionRow:
    known = known or new_york(date(2021, 12, 1), 17)
    return ActionRow(key(symbol), kind, on, known, known, SOURCE, **extra)


def tape(*listings: Listing, first: date = FIRST) -> Tape:
    size = max(max((b.session_date for b in one.bars), default=first) for one in listings)
    return Tape(sessions_between(first, size), listings)


class Script:
    """Decisions written beforehand, to test the accounts without any strategy."""

    def __init__(self, *decisions: tuple[int, str, int]) -> None:
        self.decisions = decisions

    def decide(self, tape: Tape, book: Book) -> tuple[list[Wanted], Json]:
        tracks = {track.id: track for track in tape.tracks}
        return [
            Wanted(Side.BUY if n > 0 else Side.SELL, tracks[key(symbol)], abs(n))
            for index, symbol, n in self.decisions
            if index == tape.closed
        ], {}


def play(
    one: Tape,
    *decisions: tuple[int, str, int],
    cash: str = "1000",
    costs: Costs = FREE,
    delisting: Delisting = Delisting.STOP,
) -> Json:
    script = Script(*decisions)
    return engine.run(one, 0, len(one.days) - 1, Decimal(cash), costs, script, delisting=delisting)


# Cases worked out by hand


def test_the_case_of_the_engine_comparison() -> None:
    """The 13 decisions that LEAN also reproduced. The figures come from expected.json."""
    scenario = json.loads((SPIKE / "scenario.json").read_text(encoding="utf-8"))
    expected = json.loads((SPIKE / "expected.json").read_text(encoding="utf-8"))
    first = date.fromisoformat(scenario["sessions"][0])
    actions: dict[str, list[ActionRow]] = {}
    for one in scenario["actions"]:
        extra = {k: one[k] for k in ("shares_before", "shares_after") if k in one}
        if "amount" in one:
            extra["amount"] = Decimal(one["amount"])
        on, symbol = date.fromisoformat(one["effective_on"]), one["symbol"]
        actions.setdefault(symbol, []).append(action(symbol, ActionType(one["type"]), on, **extra))
    listings = [
        listing(symbol, bars, *actions.get(symbol, []), first=first)
        for symbol, bars in scenario["bars"].items()
    ]
    sessions = scenario["sessions"]
    # The scenario buys in alphabetical order, and gives the quantities before the volume limit.
    decisions = sorted(scenario["decisions"], key=lambda d: (d["after_close_of"], d["symbol"]))
    script = [
        (sessions.index(d["after_close_of"]), d["symbol"], 500 if d["id"] == 7 else d["quantity"])
        for d in decisions
    ]
    costs = Costs(Decimal(1), Decimal("0.01"))
    found = play(tape(*listings, first=first), *script, cash="10000", costs=costs)

    names = {"no_price": "NO_BAR", "end_of_period": "END_OF_DATA"}
    for decision, order in zip(decisions, found["orders"], strict=True):
        wanted = expected["orders"][str(decision["id"])]
        if wanted["status"] == "filled":
            assert (order["filled_on"], order["price"]) == (wanted["on"], wanted["price"])
            assert order["filled"] == abs(wanted["quantity"])
        else:
            assert names.get(order["reason"], order["reason"].upper()) == wanted["reason"]
    assert {s["on"]: s["cash"] for s in found["sessions"]} == expected["cash"]
    symbols = {t["number"]: t["symbol"] for t in found["trades"]}
    assert {symbols[p["trade"]]: p["shares"] for p in found["open"]} == expected["positions"]
    assert found["equity"] == expected["equity"]


def rules(**changes: Any) -> StrategyDefinition:
    """Buys above the highest price of 3 sessions. Sells below the mean of 3, or at the third."""
    definition = TEMPLATES[0].rules.model_dump(mode="json")
    close = {"kind": "bar", "field": "close", "sessions_ago": 0}
    rolling = {"kind": "rolling", "sessions": 3, "times": "1"}
    highest = rolling | {"summary": "max", "field": "high", "includes_today": False}
    mean = rolling | {"summary": "mean", "field": "close", "includes_today": True}
    definition["universe"] |= {"minimum_close": None, "market_cap": None, "liquidity": None}
    definition["entry"]["all"] = [{"left": close, "op": "gt", "right": highest}]
    definition["exit"] |= {"any": [{"left": close, "op": "lt", "right": mean}], "max_sessions": 3}
    definition["sizing"] = {"initial_cash": 10_000, "position_fraction": "0.4", "risk": None}
    definition["portfolio"] |= {
        "max_positions": 2, "volume_fraction": "0.1", "volume_sessions": 2,
    }  # fmt: skip
    definition["costs"] = {
        "commission_per_order": 1, "slippage_bps_optimistic": 0,
        "slippage_bps_base": 100, "slippage_bps_stress": 200,
    }  # fmt: skip
    definition["validation"] = {
        "snapshot_id": str(uuid.UUID(int=1)),
        "start": "2022-01-05",
        "in_sample_end": "2022-01-14",
        "out_of_sample_start": "2022-01-18",
        "end": "2022-01-31",
    }
    for section, values in changes.items():
        definition[section] |= values
    return StrategyDefinition.model_validate(definition)


def follow(one: Tape, wanted: StrategyDefinition, first: int = 2, slippage: str = "0.01") -> Json:
    costs = Costs(wanted.costs.commission_per_order, Decimal(slippage))
    cash = wanted.sizing.initial_cash
    return engine.run(one, first, len(one.days) - 1, cash, costs, RulesPolicy(wanted, costs))


def golden() -> list[Listing]:
    def bars(volume: int, *prices: tuple[int, int]) -> Bars:
        return [(str(a), str(b), volume) for a, b in prices]

    flat = [(10, 10)] * 3
    return [
        listing("AAAX", bars(10_000, *flat, (10, 11), (12, 12), (12, 13), (13, 13), (14, 14),
                             (14, 14), (14, 14))),
        listing("BBBX", bars(1_000, *[(20, 20)] * 3, (20, 22), (21, 21), (21, 19), (18, 18),
                             *[(18, 18)] * 3)),
        listing("CCCX", bars(100, *[(5, 5)] * 3, (5, 6), *[(6, 6)] * 6)),
    ]  # fmt: skip


def test_a_strategy_worked_out_by_hand() -> None:
    """Commission of 1 USD and slippage of 1 %. The arithmetic is in docs/MOTOR_DE_BACKTEST.md."""
    found = follow(tape(*golden()), rules())
    orders = [
        (o["symbol"], o["side"], o["decided_on"], o["filled"], o["price"], o["reason"])
        for o in found["orders"]
    ]
    assert orders == [
        ("AAAX", "buy", "2022-01-06", 360, "12.12", None),
        ("BBBX", "buy", "2022-01-06", 100, "21.21", None),
        ("CCCX", "buy", "2022-01-06", 0, None, "no_slot"),
        ("BBBX", "sell", "2022-01-10", 100, "17.82", None),
        ("AAAX", "sell", "2022-01-11", 360, "13.86", None),
        ("AAAX", "buy", "2022-01-12", 290, "14.14", None),
    ]
    assert [o["limited_by"] for o in found["orders"][:2]] == [None, "too_illiquid"]
    assert found["orders"][0]["why"] == [{"condition": 1, "left": "11", "op": "gt", "right": "10"}]
    assert found["orders"][3]["why"] == [
        {"condition": 1, "left": "19", "op": "lt", "right": "20.666667"}
    ]
    assert found["orders"][4]["why"] == [{"condition": "max_sessions", "left": "3"}]
    assert [(s["on"][-2:], s["cash"], s["equity"]) for s in found["sessions"]] == [
        ("05", "10000", "10000"),
        ("06", "10000", "10000"),
        ("07", "3513.8", "9933.8"),
        ("10", "3513.8", "10093.8"),
        ("11", "5294.8", "9974.8"),
        ("12", "10283.4", "10283.4"),
        ("13", "6181.8", "10241.8"),
        ("14", "6181.8", "10241.8"),
    ]
    assert [(t["symbol"], t["result"], t["slippage"]) for t in found["trades"]] == [
        ("AAAX", "624.4", "93.6"),  # 360 × 0,12 al comprar y 360 × 0,14 al vender
        ("BBBX", "-341", "39"),
        ("AAAX", None, "40.6"),
    ]
    assert found["open"][0]["value"] == "4060"
    assert found["sessions"][0]["universe"] == {"missing_sessions": 3}


# Before the open


def flat(price: str = "10", count: int = 6, volume: int = 100) -> list[tuple[str, str, int] | None]:
    return [(price, price, volume)] * count


DAYS = days(FIRST, 6)


def test_a_reverse_split_that_leaves_nothing_is_paid() -> None:
    split = action("AAAX", ActionType.SPLIT, DAYS[3], shares_before=20, shares_after=1)
    bars = flat("1", 3) + flat("20", 3)
    found = play(tape(listing("AAAX", bars, split)), (0, "AAAX", 5), (2, "AAAX", -5))
    assert found["orders"][1]["reason"] == "nothing_left"
    assert found["trades"][0]["closed_by"] == "split"
    assert found["trades"][0]["result"] == "0"  # paid at the last close: 5 shares of 1 USD
    assert found["equity"] == "1000"


def test_a_fraction_of_a_share_is_paid_and_never_rounded_up() -> None:
    """3 shares of 10 become 1,5 of 20: one share, and half of another in cash."""
    split = action("AAAX", ActionType.SPLIT, DAYS[2], shares_before=2, shares_after=1)
    found = play(tape(listing("AAAX", flat("10", 2) + flat("20", 4), split)), (0, "AAAX", 3))
    assert (found["open"][0]["shares"], found["cash"], found["equity"]) == (1, "980", "1000")


def test_a_split_changes_a_purchase_that_was_waiting() -> None:
    split = action("AAAX", ActionType.SPLIT, DAYS[2], shares_before=20, shares_after=1)
    found = play(tape(listing("AAAX", flat("1", 2) + flat("20", 4), split)), (1, "AAAX", 5))
    assert (found["orders"][0]["reason"], found["trades"]) == ("nothing_left", [])


def test_a_dividend_is_for_who_already_had_the_shares() -> None:
    paid = action("AAAX", ActionType.CASH_DIVIDEND, DAYS[2], amount=Decimal("0.5"))
    one = [listing("AAAX", flat(), paid)]
    before = play(tape(*one), (0, "AAAX", 10), (1, "AAAX", -10))
    assert before["trades"][0]["dividends"] == "5"
    assert play(tape(*one), (1, "AAAX", 10))["cash"] == "900"


def stops(one: Listing, *decisions: tuple[int, str, int]) -> str:
    with pytest.raises(Unsupported) as stop:
        play(tape(one), *decisions)
    return stop.value.code


def test_it_stops_when_nobody_knows_what_happened() -> None:
    late = new_york(DAYS[4], 17)
    held = (0, "AAAX", 5)
    split = action("AAAX", ActionType.SPLIT, DAYS[2], late, shares_before=1, shares_after=2)
    paid = action("AAAX", ActionType.CASH_DIVIDEND, DAYS[2], amount=Decimal(1))
    known = replace(split, available_at=paid.available_at)
    gone = action("AAAX", ActionType.DELISTING, DAYS[2])
    assert stops(listing("AAAX", flat(), split), held) == "late_action"
    assert stops(listing("AAAX", flat(), split), (1, "AAAX", 5)) == "late_action"
    # Bought when the price already had a split that nobody had announced.
    assert stops(listing("AAAX", flat(), split), (3, "AAAX", 5)) == "late_action"
    assert stops(listing("AAAX", flat(), known, paid), held) == "several_actions"
    assert stops(
        listing("AAAX", [*flat(count=2), None, None, None, ("1", "1", 1)], gone), held
    ) == ("unknown_amount")
    # Nobody had it: it is not a problem.
    assert play(tape(listing("AAAX", flat(), split, gone)))["equity"] == "1000"


@pytest.mark.parametrize(
    ("how", "amount", "closed_by", "equity"),
    [
        (Delisting.NOTHING, None, "delisting_nothing", "900"),
        # Bought at 10, closed at 8, and 4 after the split: 20 shares at 4.
        (Delisting.LAST_PRICE, None, "delisting_last_price", "980"),
        # What was announced always wins, and it is never called an assumption.
        (Delisting.NOTHING, "2.5", "delisting", "950"),
        (Delisting.LAST_PRICE, "2.5", "delisting", "950"),
        (Delisting.LAST_PRICE, "0", "delisting", "900"),
    ],
)
def test_a_delisting_without_an_amount_uses_the_assumption_of_the_strategy(
    how: Delisting, amount: str | None, closed_by: str, equity: str
) -> None:
    split = action("AAAX", ActionType.SPLIT, DAYS[3], shares_before=1, shares_after=2)
    paid = Decimal(amount) if amount is not None else None
    gone = action("AAAX", ActionType.DELISTING, DAYS[4], amount=paid)
    bars = [("10", "10", 1000), ("10", "10", 1000), ("9", "8", 1000), None, None, None]
    one = tape(listing("AAAX", bars, split, gone), listing("B", flat()))
    # The sale decided the day before cannot be filled any more.
    found = play(one, (0, "AAAX", 10), (3, "AAAX", -20), delisting=how)
    trade, move = found["trades"][0], found["ledger"][-1]
    assert (trade["closed_by"], move["kind"], found["equity"]) == (closed_by, closed_by, equity)
    assert (trade["closed_on"], trade["result"]) == (DAYS[4].isoformat(), plus(equity))
    assert found["orders"][-1]["reason"] == "delisted"
    assert {closed_by} <= words.CLOSED_BY.keys() & words.MOVES.keys()


def plus(equity: str) -> str:
    return str(int(equity) - 1000)


def test_a_late_notice_of_delisting_is_applied_when_it_is_known() -> None:
    gone = action(
        "AAAX", ActionType.DELISTING, DAYS[2], new_york(DAYS[3], 17), amount=Decimal("2.5")
    )
    one = tape(
        listing("AAAX", [*flat(count=2), None, None, None, None], gone), listing("B", flat())
    )
    found = play(one, (0, "AAAX", 10))
    assert [s["old_prices"] for s in found["sessions"]] == [[], [], ["AAAX"], ["AAAX"], [], []]
    assert found["trades"][0]["closed_on"] == DAYS[4].isoformat()
    assert found["equity"] == "925"


def test_a_change_of_ticker_is_still_the_same_company() -> None:
    one = listing("AAAX", flat())
    old = replace(one.symbols[0], valid_to=DAYS[1])
    new = replace(old, symbol="NEWX", valid_from=DAYS[2], valid_to=None)
    found = play(tape(replace(one, symbols=[old, new])), (0, "AAAX", 5), (3, "AAAX", -5))
    assert [move["symbol"] for move in found["ledger"]] == ["AAAX", "NEWX"]
    assert found["open"] == []


# At the open


def test_nothing_is_filled_without_a_price() -> None:
    bars = flat()
    bars[1] = None
    bars[3] = ("10", "10", 0)  # nobody traded: the price is only the previous one
    found = play(tape(listing("AAAX", bars)), (0, "AAAX", 5), (2, "AAAX", 5), (3, "AAAX", 5))
    assert [(o["reason"], o["filled_on"]) for o in found["orders"]] == [
        ("no_price", None),
        ("no_price", None),
        (None, DAYS[4].isoformat()),
    ]


def test_a_sale_is_tried_again_until_there_is_a_price() -> None:
    bars = [*flat(count=2), None, None, ("6", "6", 100), ("6", "6", 100)]
    halt = action("AAAX", ActionType.SUSPENSION, DAYS[2], new_york(DAYS[2], 7))
    found = play(tape(listing("AAAX", bars, halt)), (0, "AAAX", 10), (1, "AAAX", -10))
    sale = found["orders"][1]
    assert [e["reason"] for e in sale["events"]] == ["suspended", "suspended"]
    assert (sale["filled_on"], sale["price"]) == (DAYS[4].isoformat(), "6")
    assert found["trades"][0]["result"] == "-40"


def test_a_purchase_is_never_paid_with_borrowed_money() -> None:
    bars = flat()
    bars[1] = ("11", "11", 100)
    found = play(tape(listing("AAAX", bars)), (0, "AAAX", 100))
    assert found["orders"][0]["reason"] == "not_enough_cash"
    assert found["orders"][0]["events"][0]["amount"] == "1100"
    assert found["cash"] == "1000"


def test_the_commission_also_has_to_be_paid() -> None:
    one = [listing("AAAX", flat())]
    costs = Costs(Decimal(1), Decimal(0))
    assert play(tape(*one), (0, "AAAX", 10), cash="101", costs=costs)["cash"] == "0"
    short = play(tape(*one), (0, "AAAX", 10), cash="100.99", costs=costs)
    assert short["orders"][0]["reason"] == "not_enough_cash"


def test_sales_go_before_purchases_at_the_same_open() -> None:
    one = tape(listing("AAAX", flat()), listing("BBBX", flat()))
    found = play(one, (0, "AAAX", 10), (1, "BBBX", 10), (1, "AAAX", -10), cash="100")
    assert [(o["symbol"], o["status"]) for o in found["orders"]] == [
        ("AAAX", "filled"),
        ("BBBX", "filled"),
        ("AAAX", "filled"),
    ]


def test_the_clock_does_not_let_anyone_look_ahead() -> None:
    one = tape(listing("AAAX", flat()))
    track = one.tracks[0]
    one.close(1)
    with pytest.raises(LookAhead):
        one.opening(track, 2)
    with pytest.raises(LookAhead):
        one.window(track, "close", 1, 2)
    one.open(2)
    assert one.opening(track, 2) == 100_000
    with pytest.raises(LookAhead):
        one.window(track, "close", 2, 2)  # the close of a session that is still open
    with pytest.raises(LookAhead):
        one.close(1)


# Rules


def judge(one: Tape, wanted: StrategyDefinition, track: Track | None = None) -> str:
    one.close(len(one.days) - 1)
    policy = RulesPolicy(wanted, FREE)
    return policy._judge(one, track or one.tracks[0])[0]


def rising(volume: int = 1000) -> Bars:
    return [*flat(count=5, volume=volume), ("10", "12", volume)]


def cap(value: int, known: datetime, period: date = date(2021, 12, 31)) -> FactRow:
    return FactRow(
        key("AAAX"), Metric.MARKET_CAP, period, 1, Decimal(value), "USD", known, known, SOURCE
    )


def test_an_unknown_market_cap_is_never_inside_the_limits() -> None:
    limits = {"market_cap": {"minimum": 50, "maximum": 100}}
    wanted = rules(universe=limits)
    at_close = new_york(DAYS[5], 16)
    for fact, reason in (
        (None, "market_cap_unknown"),
        (cap(70, at_close), "matched"),
        (cap(70, at_close + timedelta(minutes=1)), "market_cap_unknown"),
        (cap(70, at_close, date(2021, 3, 31)), "market_cap_outdated"),
        (cap(101, at_close), "other_market_cap"),
    ):
        assert judge(tape(listing("AAAX", rising(), cap=fact)), wanted) == reason


def test_the_universe_is_that_of_the_day() -> None:
    assert judge(tape(listing("AAAX", rising())), rules(universe={"exchanges": ["NYSE"]})) == (
        "other_exchange"
    )
    assert judge(tape(listing("AAAX", rising())), rules(universe={"minimum_close": 13})) == (
        "low_price"
    )
    liquid = {"liquidity": {"minimum_dollar_volume": 10_001, "sessions": 3}}
    assert judge(tape(listing("AAAX", rising())), rules(universe=liquid)) == "illiquid"
    halt = action("AAAX", ActionType.SUSPENSION, DAYS[5])
    assert judge(tape(listing("AAAX", rising(), halt)), rules()) == "suspended"
    bars = list(rising())
    bars[3] = None
    assert judge(tape(listing("AAAX", bars)), rules()) == "missing_sessions"


def test_past_prices_are_read_in_the_shares_of_the_day() -> None:
    """20 before a 1-for-2 split are 10 now: 12 is a new high. Undivided, it would not be."""
    split = action("AAAX", ActionType.SPLIT, DAYS[4], shares_before=1, shares_after=2)
    bars = [*flat("20", 4), *flat("10", 1, 200), ("10", "12", 200)]
    one = tape(listing("AAAX", bars, split))
    assert judge(one, rules()) == "matched"
    assert list(one.window(one.tracks[0], "volume", 3, 5) or []) == [200, 200, 200]
    assert judge(tape(listing("AAAX", bars)), rules()) == "not_met"


def test_a_split_nobody_had_announced_does_not_change_past_prices() -> None:
    late = new_york(DAYS[5], 17)
    split = action("AAAX", ActionType.SPLIT, DAYS[4], late, shares_before=1, shares_after=2)
    one = tape(listing("AAAX", [*flat("20", 4), *flat("10", 2)], split))
    one.close(5)
    track = one.tracks[0]
    assert list(one.window(track, "close", 3, 5) or []) == [200_000, 100_000, 100_000]
    assert one.hides_split(track)


def test_volatility_makes_the_position_smaller() -> None:
    """True ranges 0, 0 and 2: a mean of 2/3. 1 % of 10.000 over 2 × 2/3 is 75 shares."""
    risk = {"risk": {"fraction": "0.01", "atr_sessions": 3, "atr_times": 2}}
    one = tape(listing("AAAX", [*rising(100_000), ("12", "12", 100_000)]))
    found = follow(one, rules(sizing=risk), first=4, slippage="0")
    assert (found["orders"][0]["filled"], found["orders"][0]["limited_by"]) == (75, "too_volatile")


def test_with_the_same_money_traded_the_order_is_always_the_same() -> None:
    listings = [listing(name, [*rising(), ("12", "12", 1000)]) for name in ("A", "B", "C", "D")]
    first = follow(tape(*listings), rules(), first=4)
    assert follow(tape(*reversed(listings)), rules(), first=4) == first
    chosen = [o["instrument"] for o in first["orders"]]
    assert chosen == sorted(chosen, key=uuid.UUID)
    assert [o["reason"] for o in first["orders"]] == [None, None, "no_slot", "no_slot"]


def test_more_slippage_costs_more_for_the_same_shares() -> None:
    results = []
    for slippage in ("0", "0.01", "0.02"):
        costs = Costs(Decimal(1), Decimal(slippage))
        one = tape(listing("AAAX", flat()))
        found = play(one, (0, "AAAX", 10), (2, "AAAX", -10), costs=costs)
        results.append(Decimal(found["trades"][0]["result"]))
    assert results == [Decimal(-2), Decimal(-4), Decimal(-6)]


# The whole synthetic market


def whole(data: Dataset, end: date) -> Tape:
    by: dict[str, dict[uuid.UUID, list[Any]]] = {}
    for name in ("symbols", "actions", "facts", "bars"):
        for row in getattr(data, name):
            by.setdefault(name, {}).setdefault(row.instrument_id, []).append(row)
    return Tape(
        sessions_between(data.first_session, end),
        [
            Listing(
                one.id,
                one.instrument_type,
                by["symbols"].get(one.id, []),
                by["actions"].get(one.id, []),
                [f for f in by["facts"].get(one.id, []) if f.metric is Metric.MARKET_CAP],
                [b for b in by["bars"].get(one.id, []) if b.session_date <= end],
            )
            for one in data.instruments
        ],
    )


def loose() -> StrategyDefinition:
    """The first template with wide limits, so that a lot happens."""
    base = json.loads(json.dumps(to_json(rules())))
    base["portfolio"] |= {"max_positions": 5}
    base["sizing"] |= {"position_fraction": "0.2"}
    return StrategyDefinition.model_validate(base)


def test_changing_the_future_does_not_change_the_past() -> None:
    data = synthetic.market()
    cut, end = date(2021, 7, 30), date(2021, 8, 13)  # before anything held stops the run
    first = follow(whole(data, end), loose(), first=30)
    other = [
        replace(b, open=b.open * 3, high=b.high * 3, low=b.low * 3, close=b.close * 3, volume=7)
        if b.session_date > cut
        else b
        for b in data.bars
    ]
    late = [f for f in data.facts if f.available_at < new_york(cut, 16)]
    known = [a for a in data.actions if a.available_at < new_york(cut, 16)]
    changed = replace(data, bars=other, facts=late, actions=known)
    second = follow(whole(changed, end), loose(), first=30)
    assert first != second

    def past(found: Json) -> Json:
        until = cut.isoformat()
        return {
            "sessions": [s for s in found["sessions"] if s["on"] <= until],
            "ledger": [m for m in found["ledger"] if m["on"] <= until],
            "decisions": [
                (o["symbol"], o["quantity"], o["why"], o["limited_by"])
                for o in found["orders"]
                if o["decided_on"] <= until
            ],
        }

    assert past(first) == past(second)
    assert len(past(first)["ledger"]) > 50


def test_the_accounts_always_add_up() -> None:
    found = follow(whole(synthetic.market(), date(2021, 8, 13)), loose(), first=30)
    cash = Decimal(10_000)
    for move in found["ledger"]:
        cash += Decimal(move["amount"])
        assert cash == Decimal(move["balance"]) >= 0
    assert cash == Decimal(found["cash"])
    held = sum((Decimal(p["value"]) for p in found["open"]), Decimal(0))
    assert cash + held == Decimal(found["equity"])
    assert max(s["positions"] for s in found["sessions"]) <= 5
    closed = [Decimal(t["result"]) for t in found["trades"] if t["result"]]
    paid = sum(Decimal(t["paid"]) - Decimal(t["dividends"]) for t in found["trades"]
               if not t["result"])  # fmt: skip
    assert cash == 10_000 + sum(closed) - paid
    for order in found["orders"]:
        if order["filled_on"]:
            assert order["filled_on"] > order["decided_on"], "never at the close it has seen"


# From the stored dataset


@pytest.fixture
def store() -> BarStore:
    return BarStore(get_settings().data_dir)


@pytest.fixture
def snapshot(db: Session, store: BarStore) -> DatasetSnapshot:
    return market_service.register(db, store, synthetic.market())[0]


def stored(snapshot: DatasetSnapshot, end: str = "2021-08-13") -> StrategyDefinition:
    base = to_json(loose())
    base["validation"] = {
        "snapshot_id": str(snapshot.id),
        "start": "2021-02-16",
        "in_sample_end": end,
        "out_of_sample_start": "2022-06-01",
        "end": "2022-12-30",
    }
    return StrategyDefinition.model_validate(base)


def test_the_same_run_gives_the_same_hash(
    db: Session, store: BarStore, snapshot: DatasetSnapshot
) -> None:
    wanted = stored(snapshot)
    first = service.simulate(db, store, ANYONE, wanted, "base")
    assert service.simulate(db, store, ANYONE, wanted, "base") == first
    assert (
        service.simulate(db, store, ANYONE, wanted, "stress").result_sha256 != first.result_sha256
    )
    manifest = first.manifest
    assert manifest["label"] == "SINTETICO/DEMO"
    assert manifest["strategy_sha256"] == digest(wanted)
    assert manifest["dataset"]["checksum"] == snapshot.checksum
    assert (manifest["part"], manifest["end"]) == ("in_sample", "2021-08-13")
    assert first.outcome["sessions"][-1]["on"] == "2021-08-13", "the final test is not touched"
    assert json.loads(json.dumps(first.outcome)) == first.outcome


def test_it_stops_without_a_result(db: Session, store: BarStore, snapshot: DatasetSnapshot) -> None:
    """Nobody says what the shareholders of the synthetic delistings were paid."""
    base = to_json(stored(snapshot, "2021-09-30"))
    close = {"kind": "bar", "field": "close", "sessions_ago": 0}
    base["entry"]["all"] = [{"left": close, "op": "gt", "right": {"kind": "number", "value": 0}}]
    base["exit"] |= {
        "any": [{"left": close, "op": "lt", "right": {"kind": "number", "value": "0.01"}}],
        "max_sessions": 200,
    }
    base["portfolio"]["max_positions"] = 50
    base["sizing"]["position_fraction"] = "0.02"
    base["exit"]["delisting"] = "announced_amount_or_stop"
    with pytest.raises(ApiError) as stop:
        service.simulate(db, store, ANYONE, StrategyDefinition.model_validate(base), "base")
    assert stop.value.code == "SIMULATION_STOPPED"
    assert "se ha detenido" in stop.value.message
    assert "01/09/2021" in stop.value.message
    with pytest.raises(ApiError) as blocked:
        service.simulate(db, store, ANYONE, rules(), "base")
    assert blocked.value.code == "CANNOT_SIMULATE"


def test_from_the_console(
    db: Session,
    snapshot: DatasetSnapshot,
    make_user: Callable[..., User],
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    wanted = stored(snapshot)
    strategy = Strategy(user_id=make_user("ana@example.com").id, origin="blank")
    db.add(strategy)
    db.flush()
    db.add(
        StrategyVersion(
            strategy_id=strategy.id,
            number=1,
            definition=to_json(wanted),
            definition_sha256=digest(wanted),
            reason="Primera",
        )
    )
    db.commit()
    output = tmp_path / "detalle.json"
    cli.main(["backtest", "--strategy", str(strategy.id), "--output", str(output)])
    said = capsys.readouterr().out
    assert said.startswith("SINTÉTICO/DEMO")
    assert "no demuestra" in said
    assert "sin sitio en la cartera" in said
    assert set(words.REASONS) == set(engine.Reason)
    detail = json.loads(output.read_text(encoding="utf-8"))
    assert detail["manifest"]["label"] == "SINTETICO/DEMO"
    assert detail["result_sha256"] in said
    with pytest.raises(SystemExit, match="No existe"):
        cli.main(["backtest", "--strategy", str(uuid.uuid4())])


def test_a_delisting_may_have_an_amount_but_a_suspension_may_not(
    db: Session, store: BarStore
) -> None:
    data = synthetic.market()
    paid = [
        replace(a, amount=Decimal("1.5")) if a.action_type is ActionType.DELISTING else a
        for a in data.actions
    ]
    found, _ = market_service.register(
        db, store, replace(data, actions=paid, version="con-importes")
    )
    amounts = {
        a.amount
        for m in market_service.members(db, found)
        for a in m.actions
        if a.action_type is ActionType.DELISTING
    }
    db.delete(found)
    db.commit()
    assert amounts == {Decimal("1.5")}


def test_fractions_are_exact() -> None:
    one = tape(listing("AAAX", [("0.1", "0.1", 1), ("0.1", "0.2", 1), ("0.1", "0.3", 1)]))
    one.close(2)
    closes = one.window(one.tracks[0], "close", 0, 2) or []
    assert Fraction(sum(closes)) / 3 == 2000
