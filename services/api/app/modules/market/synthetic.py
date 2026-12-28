"""Invented markets for tests and demonstrations. SINTÉTICO/DEMO: no figure here is real.

Everything comes from a fixed seed and integer arithmetic, so any system produces the same
bytes. Tickers contain digits, which no US ticker does, so they cannot be taken for real ones.
The cases are listed in fixtures/market_synthetic/README.md.
"""

import random
import uuid
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from decimal import Decimal
from functools import lru_cache

from app.modules.market.calendar import CALENDAR_VERSION, new_york, sessions_between
from app.modules.market.dataset import (
    ActionRow,
    ActionType,
    BarRow,
    Confidence,
    Dataset,
    Exchange,
    FactRow,
    FloatRow,
    InstrumentRow,
    InstrumentType,
    Metric,
    SourceInfo,
    SymbolRow,
)

SEED = 20211
FIRST, LAST = date(2021, 1, 4), date(2022, 12, 30)
SOURCE_GAP = date(2021, 6, 16)
INSTRUMENTS = 60
RIGHTS = "Datos inventados por SmallCap Lab para pruebas. No describen ninguna empresa ni mercado."
MARKET = SourceInfo("synthetic-market", "Mercado sintético", True, RIGHTS, True)
DEFECTS = SourceInfo("synthetic-defects", "Datos sintéticos defectuosos", True, RIGHTS, True)
_NAMESPACE = uuid.UUID("0d3c1a52-3f0e-5f0b-8a39-7a5f1f1f6c21")
_TICK = 10_000  # prices are whole numbers of 0.0001 USD


@dataclass
class _Plan:
    """What happens to one instrument. By default, nothing in two years."""

    first: date = FIRST
    symbols: list[tuple[date, str, str, Exchange]] = field(default_factory=list)
    delisted: tuple[date, datetime, str] | None = None  # effective, published
    splits: dict[date, tuple[int, int, datetime]] = field(default_factory=dict)
    suspensions: list[tuple[date, date | None]] = field(default_factory=list)
    unexplained: set[date] = field(default_factory=set)
    shocks: dict[date, int] = field(default_factory=dict)  # overnight move, in basis points
    drift: int = 0
    dividends: list[date] = field(default_factory=list)
    kind: InstrumentType = InstrumentType.COMMON_STOCK
    illiquid: bool = False


def instrument_id(source: SourceInfo, external_id: str) -> uuid.UUID:
    return uuid.uuid5(_NAMESPACE, f"{source.id}:{external_id}")


def _base_symbol(n: int) -> tuple[str, str, Exchange]:
    return f"DM{n:02d}", f"Demo Compañía {n:02d}", Exchange.NYSE if n % 3 == 0 else Exchange.NASDAQ


def _plans() -> dict[int, _Plan]:
    nasdaq, nyse = Exchange.NASDAQ, Exchange.NYSE
    d = date
    plans = {n: _Plan() for n in range(1, INSTRUMENTS + 1)}
    plans[1].symbols = [(d(2022, 3, 1), "DN01", "Demo Renombrada 01", nasdaq)]
    plans[2].delisted = (d(2021, 9, 1), new_york(d(2021, 8, 20), 17), "Exclusión voluntaria")
    plans[3].first = d(2022, 2, 1)  # takes the ticker that instrument 2 had
    plans[4].delisted = (d(2022, 6, 21), new_york(d(2022, 3, 10), 8), "Adquisición")
    plans[5].delisted = (
        d(2022, 10, 3),
        new_york(d(2022, 9, 22), 17),
        "Incumplimiento de requisitos",
    )
    plans[5].drift = -60
    # The notice arrives three sessions after the last trade.
    plans[6].delisted = (
        d(2022, 8, 15),
        new_york(d(2022, 8, 18), 17, 30),
        "Exclusión comunicada tarde",
    )
    plans[7].splits = {d(2021, 8, 16): (1, 3, new_york(d(2021, 7, 28), 16, 5))}
    plans[8].splits = {d(2022, 5, 2): (10, 1, new_york(d(2022, 4, 20), 8))}
    plans[9].splits = {
        d(2021, 6, 1): (5, 1, new_york(d(2021, 5, 20), 8)),
        d(2022, 9, 1): (20, 1, new_york(d(2022, 8, 25), 17)),
    }
    plans[10].splits = {d(2022, 4, 4): (15, 1, new_york(d(2022, 3, 25), 17))}
    plans[10].symbols = [(d(2022, 4, 4), "DN10", "Demo Renombrada 10", nasdaq)]
    plans[11].suspensions = [(d(2022, 1, 12), d(2022, 1, 25))]
    plans[11].shocks = {d(2022, 1, 25): -4000}
    plans[12].suspensions = [(d(2022, 7, 7), None)]
    plans[12].delisted = (d(2022, 9, 12), new_york(d(2022, 9, 1), 17), "Exclusión tras suspensión")
    plans[13].unexplained = {d(2021, 11, 8), d(2021, 11, 9), d(2021, 11, 10), d(2022, 2, 14)}
    plans[14].unexplained = {d(2022, 3, 14)}  # first session of daylight saving time
    plans[15].shocks = {d(2021, 5, 19): 13_000}
    plans[16].first = d(2022, 1, 18)
    plans[17].symbols = [(d(2021, 10, 1), "DM17", "Demo Compañía 17", nyse)]
    plans[23].dividends = [d(2021, 3, 15), d(2021, 9, 15), d(2022, 3, 15), d(2022, 9, 15)]
    plans[24].illiquid = True
    plans[25].kind = plans[26].kind = InstrumentType.ADR
    plans[27].kind = plans[28].kind = InstrumentType.ETF
    plans[31].delisted = (d(2021, 12, 27), new_york(d(2021, 12, 10), 17), "Adquisición")
    plans[32].delisted = (d(2022, 12, 1), new_york(d(2022, 11, 14), 17), "Quiebra")
    plans[32].drift = -50
    plans[33].first = d(2021, 7, 6)
    # Takes the ticker that instrument 1 had given up.
    plans[35].symbols = [(d(2022, 10, 3), "DM01", "Demo Renombrada 35", nyse)]
    return plans


@lru_cache(maxsize=1)
def market() -> Dataset:
    data = _empty(MARKET, FIRST, LAST)
    data.source_gaps = [SOURCE_GAP]
    data.universe_complete = True  # invented as a whole, so nothing can be missing
    for n, plan in _plans().items():
        rng = random.Random(f"{SEED}:{n}")  # noqa: S311 - not a secret
        key = instrument_id(MARKET, f"S{n:03d}")
        data.instruments.append(InstrumentRow(key, MARKET.id, f"S{n:03d}", plan.kind))
        ticker, name, exchange = _base_symbol(n)
        if n == 3:
            ticker = "DM02"
        _add_symbols(data, key, plan, (plan.first, ticker, name, exchange))
        _add_actions(data, key, plan)
        bars = _bars(rng, key, MARKET.id, plan)
        data.bars += bars
        if plan.kind is not InstrumentType.ETF:
            _add_fundamentals(data, rng, n, key, plan, bars)
    return data


def _empty(source: SourceInfo, first: date, last: date) -> Dataset:
    return Dataset(
        source=source,
        version="1",
        calendar_version=CALENDAR_VERSION,
        first_session=first,
        last_session=last,
        universe_complete=False,
        generator={"name": "app.modules.market.synthetic", "version": 1, "seed": SEED},
    )


def _add_symbols(
    data: Dataset, key: uuid.UUID, plan: _Plan, first: tuple[date, str, str, Exchange]
) -> None:
    periods = [first, *plan.symbols]
    ends = [start - timedelta(days=1) for start, *_ in periods[1:]]
    end = plan.delisted[0] - timedelta(days=1) if plan.delisted else None
    for (start, ticker, name, exchange), last in zip(periods, [*ends, end], strict=True):
        data.symbols.append(SymbolRow(key, ticker, name, exchange, start, last, data.source.id))


def _add_actions(data: Dataset, key: uuid.UUID, plan: _Plan) -> None:
    def add(kind: ActionType, on: date, published: datetime, **extra: object) -> None:
        row = ActionRow(key, kind, on, published, published, data.source.id)
        data.actions.append(replace(row, **extra))  # type: ignore[arg-type]

    for day, (before, after, published) in plan.splits.items():
        add(ActionType.SPLIT, day, published, shares_before=before, shares_after=after)
    for start, end in plan.suspensions:
        add(ActionType.SUSPENSION, start, new_york(start, 7))
        if end:
            add(ActionType.RESUMPTION, end, new_york(end, 8))
    for day in plan.dividends:
        add(
            ActionType.CASH_DIVIDEND,
            day,
            new_york(day - timedelta(days=30), 17),
            amount=Decimal("0.0500"),
        )
    if plan.delisted:
        day, published, note = plan.delisted
        add(ActionType.DELISTING, day, published, note=note)


def _round(ticks: int) -> int:
    ticks = max(ticks, 500)
    return ticks - ticks % 100 if ticks >= _TICK else ticks


def _bars(rng: random.Random, key: uuid.UUID, source_id: str, plan: _Plan,
          first: date = FIRST, last: date = LAST) -> list[BarRow]:  # fmt: skip
    price = _round(rng.randint(8_000, 180_000))
    usual_volume = rng.randint(200, 3_000) if plan.illiquid else rng.randint(30_000, 900_000)
    bars = []
    for session in sessions_between(first, last):
        day = session.session_date
        if day in plan.splits:
            before, after, _ = plan.splits[day]
            price = price * before // after
        gap, move = rng.randint(-150, 150), rng.randint(-450, 450) + plan.drift
        volume = usual_volume * rng.randint(40, 180) // 100
        if rng.randint(1, 100) == 1:  # news
            gap += rng.choice([-1, 1]) * rng.randint(1_000, 3_500)
            volume *= rng.randint(5, 12)
        if session.early_close:
            volume //= 2
        gap += plan.shocks.get(day, 0)
        idle = plan.illiquid and rng.randint(1, 12) == 1
        opening = price if idle else _round(price * (10_000 + gap) // 10_000)
        close = price if idle else _round(opening * (10_000 + move) // 10_000)
        high = _round(max(opening, close) * (10_000 + rng.randint(0, 250)) // 10_000)
        low = _round(min(opening, close) * (10_000 - rng.randint(0, 250)) // 10_000)
        if idle:
            high, low, volume = price, price, 0
        price = close
        if day < plan.first or _absent(day, plan):
            continue
        # The absolute floor of _round could cross the others at tiny prices.
        high, low = max(high, opening, close), min(low, opening, close)
        bars.append(
            BarRow(key, day, _usd(opening), _usd(high), _usd(low), _usd(close), volume, source_id)
        )
    return bars


def _absent(day: date, plan: _Plan) -> bool:
    return (
        day == SOURCE_GAP
        or day in plan.unexplained
        or any(start <= day and (end is None or day < end) for start, end in plan.suspensions)
        or (plan.delisted is not None and day >= plan.delisted[0])
    )


def _usd(ticks: int) -> Decimal:
    return Decimal(ticks).scaleb(-4)


QUARTERS = [
    date(year, month, day)
    for year in (2020, 2021, 2022)
    for month, day in ((3, 31), (6, 30), (9, 30), (12, 31))
    if date(2020, 12, 31) <= date(year, month, day) <= date(2022, 9, 30)
]


def _next_session(day: date) -> date:
    return sessions_between(day, day + timedelta(days=7))[0].session_date


def _add_fundamentals(
    data: Dataset, rng: random.Random, n: int, key: uuid.UUID, plan: _Plan, bars: list[BarRow]
) -> None:
    base_shares = rng.randint(50, 600) * 100_000
    revenue = rng.randint(5, 900) * 100_000
    end = plan.delisted[0] if plan.delisted else LAST

    def shares_on(day: date) -> int:
        shares = base_shares
        for split, (before, after, _) in sorted(plan.splits.items()):
            if split <= day:
                shares = shares * after // before
        return shares

    def add(metric: Metric, period: date, value: int | Decimal, published: datetime,
            revision: int = 1) -> None:  # fmt: skip
        unit = "shares" if metric is Metric.SHARES_OUTSTANDING else "USD"
        # Source of instrument 26 distributes a day late; that of 22 does not say when.
        available = published + timedelta(days=1) if n == 26 else published
        data.facts.append(
            FactRow(
                key,
                metric,
                period,
                revision,
                Decimal(value).quantize(Decimal("0.0001")),
                unit,
                None if n == 22 else published,
                available,
                data.source.id,
            )
        )

    for period in QUARTERS:
        hour, minute = rng.choice([(7, 30), (16, 5), (17, 10)])
        day = _next_session(period + timedelta(days=rng.randint(30, 44)))
        revenue = revenue * rng.randint(85, 118) // 100
        if n == 18 and period == date(2021, 12, 31):
            day, hour, minute = date(2022, 3, 15), 16, 1  # one minute after the close
        if n == 20 and period == date(2022, 3, 31):
            day = date(2022, 5, 16)
        published = new_york(day, hour, minute)
        if n == 21 or day >= end or (plan.first > FIRST and period < plan.first):
            continue
        add(Metric.REVENUE, period, revenue, published)
        add(Metric.SHARES_OUTSTANDING, period, shares_on(period), published)
        # Instrument 20 has no market cap until May 2022; one in seven never has it.
        if n % 7 and not (n == 20 and period < date(2022, 3, 31)):
            seen = [b.close for b in bars if b.session_date <= period]
            price = seen[-1] if seen else bars[0].open
            add(Metric.MARKET_CAP, period, price * shares_on(period), published)
        if n == 19 and period == date(2021, 12, 31):
            restated = new_york(date(2022, 6, 10), 17)
            add(Metric.REVENUE, period, revenue * 7 // 10, restated, revision=2)

    if n % 2 == 0:
        for observed in (date(2021, 6, 30), date(2022, 6, 30)):
            published = new_york(_next_session(observed + timedelta(days=20)), 17)
            if observed < plan.first or published.date() >= end:
                continue
            data.floats.append(
                FloatRow(
                    key,
                    observed,
                    shares_on(observed) * rng.randint(35, 92) // 100,
                    rng.choice(list(Confidence)),
                    published,
                    published,
                    data.source.id,
                )
            )


@lru_cache(maxsize=1)
def defects() -> Dataset:
    """One wrong record of each kind that the quality rules must catch."""
    first, last = date(2022, 1, 3), date(2022, 3, 31)
    data = _empty(DEFECTS, first, last)
    bars: dict[tuple[int, date], BarRow] = {}
    keys = {n: instrument_id(DEFECTS, f"X{n:02d}") for n in range(1, 9)}
    plans = {n: _Plan(first=first) for n in keys}
    plans[8].delisted = (date(2022, 3, 1), new_york(date(2022, 2, 15), 17), "Exclusión")
    for n, key in keys.items():
        rng = random.Random(f"{SEED}:defects:{n}")  # noqa: S311 - not a secret
        data.instruments.append(
            InstrumentRow(key, DEFECTS.id, f"X{n:02d}", InstrumentType.COMMON_STOCK)
        )
        symbol = (first, f"DX{n:02d}", f"Demo Defectuosa {n:02d}", Exchange.NASDAQ)
        _add_symbols(data, key, plans[n], symbol)
        _add_actions(data, key, plans[n])
        for bar in _bars(rng, key, DEFECTS.id, plans[n], first, last):
            bars[n, bar.session_date] = bar

    day = date(2022, 2, 8)
    good = bars[1, day]
    bars[1, day] = replace(good, high=good.low, low=good.high)
    bars[2, day] = replace(bars[2, day], volume=-100)
    bars[3, day] = replace(bars[3, day], open=Decimal("0.0000"), low=Decimal("0.0000"))
    bars[5, day] = replace(bars[5, day], source_id="desconocida")
    holiday = date(2022, 1, 17)
    bars[6, holiday] = replace(bars[6, date(2022, 1, 14)], session_date=holiday)
    late = date(2022, 3, 2)
    bars[8, late] = replace(bars[8, date(2022, 2, 28)], session_date=late)
    data.bars = [
        *bars.values(),
        replace(bars[4, day], volume=bars[4, day].volume + 1),  # same session, other figure
        replace(bars[4, day], instrument_id=instrument_id(DEFECTS, "X99")),
    ]
    # Announced split that the prices do not show.
    announced = new_york(date(2022, 2, 1), 17)
    data.actions.append(
        ActionRow(keys[7], ActionType.SPLIT, day, announced, announced, DEFECTS.id, 10, 1)
    )
    # Two instruments with the same ticker at the same time.
    data.symbols = [
        replace(s, symbol="DX01") if s.instrument_id == keys[2] else s for s in data.symbols
    ]
    noon = new_york(day, 12)
    data.facts.append(
        FactRow(
            keys[1],
            Metric.REVENUE,
            date(2021, 12, 31),
            1,
            Decimal("1000000.0000"),
            "USD",
            noon,
            noon - timedelta(days=1),
            DEFECTS.id,
        )
    )
    return data
