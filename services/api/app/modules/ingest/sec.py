"""Filings from SEC EDGAR: which exist and from when they could be read.

Three facts shape this module (docs/PROVEEDORES_DE_DATOS.md):

- `acceptanceDateTime` ends in "Z", but EDGAR has served New York times under that mark. Both
  readings are 4 or 5 hours apart and nothing in the answer tells which one it is, so the later
  one counts. A filing may appear some hours late in a historical query, never early.
- What is accepted after hours is not public until the next business day, which is the filing
  date it receives.

- Drafts and the letters between the SEC and the company become public weeks later, and keep the
  date on which they were sent. EDGAR does not say when they came out: they are saved, not served.

The names in the answer are seen from today. They are only kept to choose a company from a list,
and no filing carries them. The tickers are not stored.
"""

import json
import re
from collections.abc import Iterable
from dataclasses import astuple, dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from app.modules.ingest.fetching import Fetch, HttpTransport, InvalidAnswer, Request
from app.modules.market.calendar import NEW_YORK, new_york

ADAPTER = "sec-edgar"
VERSION = "1"
HOST = "data.sec.gov"
PER_SECOND = 4  # the SEC allows 10 per user, adding up everything that user runs
_BASE = f"https://{HOST}/submissions"
_ACCESSION = re.compile(r"\d{10}-\d{2}-\d{6}")
_DOCUMENT = re.compile(r"[A-Za-z0-9_\-][A-Za-z0-9_.\-]*(/[A-Za-z0-9_\-][A-Za-z0-9_.\-]*)*")
_OLDER_FILE = re.compile(r"CIK\d{10}-submissions-\d{3}\.json")
RELEASED_LATER = ("DRS", "DRS/A", "DRSLTR", "CORRESP", "UPLOAD")
_COLUMNS = (
    "accessionNumber",
    "filingDate",
    "reportDate",
    "acceptanceDateTime",
    "form",
    "items",
    "primaryDocument",
)


@dataclass(frozen=True)
class Filing:
    accession: str
    form: str
    filed_on: date
    period_end: date | None
    accepted_raw: str | None
    available_at: datetime
    items: str
    document: str | None


@dataclass(frozen=True)
class Company:
    name_today: str
    former_names: str
    filings: list[Filing]


def normalize_cik(value: str) -> str:
    digits = value.strip().upper().removeprefix("CIK")
    if not re.fullmatch(r"[0-9]{1,10}", digits) or int(digits) == 0:
        raise ValueError("a CIK has between 1 and 10 digits")
    return digits.zfill(10)


def transport(contact: str) -> HttpTransport:
    """The SEC asks automated clients to say who they are and how to reach them."""
    return HttpTransport(HOST, {"User-Agent": f"SmallCap Lab {contact}"}, PER_SECOND)


def collect(fetch: Fetch, cik: str) -> Company:
    main = _object(fetch(Request(f"CIK{cik}.json", f"{_BASE}/CIK{cik}.json")), "submissions")
    try:
        if normalize_cik(str(main["cik"])) != cik:
            raise InvalidAnswer("it is about another company")
        recent, files = main["filings"]["recent"], main["filings"]["files"]
        names = [str(file["name"]) for file in files]
    except (KeyError, TypeError, ValueError) as exc:
        raise InvalidAnswer(f"submissions: {type(exc).__name__}") from None

    found = {f.accession: f for f in _filings(recent)}
    for name in names:
        if not _OLDER_FILE.fullmatch(name) or cik not in name:
            raise InvalidAnswer("unexpected file name")
        older = _object(fetch(Request(name, f"{_BASE}/{name}")), name)
        for filing in _filings(older):
            found.setdefault(filing.accession, filing)
    former = main.get("formerNames")
    before = [
        _name(one.get("name"))
        for one in (former if isinstance(former, list) else [])
        if isinstance(one, dict)
    ]
    return Company(
        name_today=_name(main.get("name")),
        former_names=" · ".join(filter(None, before[:5])),
        filings=sorted(found.values(), key=lambda f: f.accession),
    )


def _name(value: object) -> str:
    return " ".join(value.split())[:150] if isinstance(value, str) else ""


def _object(body: bytes, what: str) -> dict[str, Any]:
    try:
        value = json.loads(body)
    except ValueError:
        value = None
    if not isinstance(value, dict):
        raise InvalidAnswer(f"{what}: not a JSON object")
    return value


def _filings(columns: dict[str, Any]) -> Iterable[Filing]:
    try:
        rows = list(zip(*(columns[name] for name in _COLUMNS), strict=True))
        return [_filing(*row) for row in rows]
    except (KeyError, TypeError, ValueError) as exc:
        raise InvalidAnswer(f"filings: {type(exc).__name__}") from None


def _filing(
    accession: str,
    filed: str,
    period: str | None,
    accepted: str | None,
    form: str,
    items: str | None,
    document: str | None,
) -> Filing:
    if not _ACCESSION.fullmatch(accession) or not form or len(form) > 40:
        raise ValueError(accession)
    filed_on = date.fromisoformat(filed)
    safe = document and len(document) <= 300 and _DOCUMENT.fullmatch(document)
    return Filing(
        accession=accession,
        form=form,
        filed_on=filed_on,
        period_end=date.fromisoformat(period) if period else None,
        accepted_raw=accepted or None,
        available_at=available_at(accepted or None, filed_on),
        items=(items or "")[:500],
        document=document if safe else None,
    )


def available_at(accepted: str | None, filed_on: date) -> datetime:
    """The earliest moment at which it was certainly public."""
    if accepted is None:
        return new_york(filed_on + timedelta(days=1), 0)
    clock = datetime.fromisoformat(accepted)
    as_utc = clock if clock.tzinfo else clock.replace(tzinfo=UTC)
    as_new_york = clock.replace(tzinfo=NEW_YORK)
    return max(as_utc, as_new_york, new_york(filed_on, 6)).astimezone(UTC)


def urls(cik: str, accession: str, document: str | None) -> tuple[str, str | None]:
    folder = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}"
    return f"{folder}/{accession}-index.htm", f"{folder}/{document}" if document else None


def as_text(filing: Filing) -> str:
    return json.dumps([str(value) for value in astuple(filing)], ensure_ascii=False)
