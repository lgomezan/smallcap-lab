"""US stock market sessions (NYSE and Nasdaq share them). Times are UTC; dates are New York's.

The dates are facts, not rules, because one-off closures follow no rule (2018-12-05, 2025-01-09).
Checked session by session against two public libraries: see docs/TEST_EVIDENCE.md, E2.1.
"""

from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

CALENDAR_VERSION = "us-equities-2015-2026.1"
FIRST_DAY, LAST_DAY = date(2015, 1, 1), date(2026, 12, 31)
NEW_YORK = ZoneInfo("America/New_York")

_CLOSED = """
2015 0101 0119 0216 0403 0525 0703 0907 1126 1225
2016 0101 0118 0215 0325 0530 0704 0905 1124 1226
2017 0102 0116 0220 0414 0529 0704 0904 1123 1225
2018 0101 0115 0219 0330 0528 0704 0903 1122 1205 1225
2019 0101 0121 0218 0419 0527 0704 0902 1128 1225
2020 0101 0120 0217 0410 0525 0703 0907 1126 1225
2021 0101 0118 0215 0402 0531 0705 0906 1125 1224
2022 0117 0221 0415 0530 0620 0704 0905 1124 1226
2023 0102 0116 0220 0407 0529 0619 0704 0904 1123 1225
2024 0101 0115 0219 0329 0527 0619 0704 0902 1128 1225
2025 0101 0109 0120 0217 0418 0526 0619 0704 0901 1127 1225
2026 0101 0119 0216 0403 0525 0619 0703 0907 1126 1225
"""
_EARLY = """
2015 1127 1224
2016 1125
2017 0703 1124
2018 0703 1123 1224
2019 0703 1129 1224
2020 1127 1224
2021 1126
2022 1125
2023 0703 1124
2024 0703 1129 1224
2025 0703 1128 1224
2026 1127 1224
"""


def _dates(table: str) -> frozenset[date]:
    return frozenset(
        date(int(year), int(day[:2]), int(day[2:]))
        for year, *days in map(str.split, table.strip().splitlines())
        for day in days
    )


CLOSED, EARLY_CLOSE = _dates(_CLOSED), _dates(_EARLY)


@dataclass(frozen=True)
class MarketSession:
    session_date: date
    opens_at: datetime
    closes_at: datetime
    early_close: bool


def new_york(day: date, hour: int, minute: int = 0) -> datetime:
    """The offset from UTC changes twice a year, so it is never assumed."""
    return datetime.combine(day, time(hour, minute), NEW_YORK).astimezone(UTC)


@lru_cache
def _all() -> tuple[list[date], list[MarketSession], list[datetime]]:
    sessions = []
    for offset in range((LAST_DAY - FIRST_DAY).days + 1):
        day = FIRST_DAY + timedelta(days=offset)
        if day.weekday() < 5 and day not in CLOSED:
            early = day in EARLY_CLOSE
            sessions.append(
                MarketSession(day, new_york(day, 9, 30), new_york(day, 13 if early else 16), early)
            )
    return [s.session_date for s in sessions], sessions, [s.closes_at for s in sessions]


def sessions_between(start: date, end: date) -> list[MarketSession]:
    if start < FIRST_DAY or end > LAST_DAY:
        raise ValueError(f"The calendar only covers {FIRST_DAY} to {LAST_DAY}")
    days, sessions, _ = _all()
    return sessions[bisect_left(days, start) : bisect_right(days, end)]


def is_session(day: date) -> bool:
    return bool(sessions_between(day, day))


def neighbours(day: date) -> tuple[date | None, date | None]:
    """The sessions before and after a day, which need not be a session itself."""
    days, _, _ = _all()
    before, after = bisect_left(days, day), bisect_right(days, day)
    return (days[before - 1] if before else None, days[after] if after < len(days) else None)


def last_complete_session(as_of: datetime) -> date | None:
    """A daily bar exists only once its session has closed."""
    days, _, closes = _all()
    position = bisect_right(closes, as_of)
    return days[position - 1] if position else None
