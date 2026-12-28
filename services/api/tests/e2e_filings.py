"""Invented filings for the browser tests, which never talk to the SEC."""

import json
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_engine
from app.modules.ingest import service
from app.modules.ingest.fetching import RawArchive

CIK = "9999999901"  # not assigned
COLUMNS = ("accessionNumber", "filingDate", "reportDate", "acceptanceDateTime", "form", "items",
           "primaryDocument")  # fmt: skip


class Invented:
    def get(self, url: str) -> bytes:
        rows = [
            ("2022-03-01", "DRS", ""),
            ("2022-03-15", "10-K", ""),
            ("2022-04-20", "8-K", "3.01,9.01"),
            ("2022-05-02", "424B5", ""),
            *((str(date(2021, 1, 4) + timedelta(days=n)), "4", "") for n in range(40)),
        ]
        table = [
            (f"{CIK}-22-{n:06}", day, "", f"{day}T18:00:00.000Z", form, items, "demo.htm")
            for n, (day, form, items) in enumerate(rows)
        ]
        recent = {name: list(values) for name, values in zip(COLUMNS, zip(*table, strict=True),
                                                             strict=True)}  # fmt: skip
        body = {"cik": CIK, "name": "Demo Documentos", "filings": {"recent": recent, "files": []}}
        return json.dumps(body).encode()


if __name__ == "__main__":
    settings = get_settings()
    if not settings.database_url.split("?")[0].endswith("_e2e"):
        raise SystemExit("only for the disposable database of the browser tests")
    with Session(get_engine()) as db:
        service.run(db, RawArchive(settings.data_dir), Invented(), service.sec_job(CIK))
