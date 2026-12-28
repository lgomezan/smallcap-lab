import hashlib
import uuid
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import astuple, dataclass, fields
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import Select, func, select, text
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session, aliased

from app.core.config import Settings
from app.modules.ingest import sec, simulated
from app.modules.ingest.fetching import (
    Fetch,
    IngestionError,
    RawArchive,
    Request,
    Transport,
)
from app.modules.ingest.models import IngestionRun, RawCapture, SecFiling
from app.modules.ingest.provider import load
from app.modules.market import service as market
from app.modules.market.bars import BarStore
from app.modules.market.dataset import Dataset, build_manifest, checksum

# After this, a half-done run is not continued: it would mix answers from different days.
RESUME_WITHIN = timedelta(hours=24)


@dataclass(frozen=True)
class Outcome:
    """What an adapter got out of the answers. `sha256` identifies it whatever the order."""

    sha256: str
    save: Callable[[Session, IngestionRun], dict[str, Any]]


Collect = Callable[[Fetch], Outcome]


@dataclass(frozen=True)
class Job:
    adapter: str
    version: str
    params: dict[str, str]
    collect: Collect


# --- Jobs ----------------------------------------------------------------------------------


def simulated_job(store: BarStore) -> Job:
    provider = simulated.SimulatedProvider()

    def collect(fetch: Fetch) -> Outcome:
        data = load(provider, fetch, simulated.FIRST, simulated.LAST)
        return _dataset_outcome(store, data)

    period = {"from": str(simulated.FIRST), "to": str(simulated.LAST)}
    return Job(provider.source.id, provider.version, period, collect)


def _dataset_outcome(store: BarStore, data: Dataset) -> Outcome:
    def save(db: Session, run: IngestionRun) -> dict[str, Any]:
        snapshot, created = market.register(db, store, data)
        run.snapshot_id = snapshot.id
        return {"bars": len(data.bars), "new_dataset": created, "status": snapshot.status}

    return Outcome(checksum(build_manifest(data)), save)


def sec_job(cik: str) -> Job:
    code = sec.normalize_cik(cik)

    def collect(fetch: Fetch) -> Outcome:
        company = sec.collect(fetch, code)
        lines = "\n".join(sec.as_text(f) for f in company.filings)
        return Outcome(
            hashlib.sha256(lines.encode()).hexdigest(),
            lambda db, run: _save_filings(db, run, code, company),
        )

    return Job(sec.ADAPTER, sec.VERSION, {"cik": code}, collect)


def _save_filings(db: Session, run: IngestionRun, cik: str, company: sec.Company) -> dict[str, Any]:
    filings = company.filings
    names = [f.name for f in fields(sec.Filing)]
    known = {row.accession: row for row in db.scalars(_latest(cik))}
    new = revised = 0
    for filing in filings:
        before = known.get(filing.accession)
        if before and astuple(filing) == tuple(getattr(before, name) for name in names):
            continue
        new, revised = new + (before is None), revised + (before is not None)
        revision = before.revision + 1 if before else 1
        db.add(SecFiling(cik=cik, revision=revision, run_id=run.id, **vars(filing)))
    return {
        "filings": len(filings),
        "new": new,
        "revised": revised,
        "gone": len(known.keys() - {f.accession for f in filings}),
        "without_time": sum(f.accepted_raw is None for f in filings),
        "name_today": company.name_today,
        "former_names": company.former_names,
    }


def _latest(cik: str) -> Select[SecFiling]:
    """What EDGAR last said of each filing."""
    return (
        select(SecFiling)
        .where(SecFiling.cik == cik)
        .ext(distinct_on(SecFiling.accession))
        .order_by(SecFiling.accession, SecFiling.revision.desc())
    )


# --- Running -------------------------------------------------------------------------------


@contextmanager
def _alone(db: Session, adapter: str) -> Iterator[None]:
    """One run per adapter at a time, so that the rate limit is really respected."""
    with db.get_bind().engine.connect() as connection:
        key = {"key": f"ingest:{adapter}"}
        taken = connection.scalar(text("SELECT pg_try_advisory_lock(hashtext(:key))"), key)
        connection.commit()
        if not taken:
            raise IngestionError("ALREADY_RUNNING", adapter)
        try:
            yield
        finally:
            connection.execute(text("SELECT pg_advisory_unlock(hashtext(:key))"), key)
            connection.commit()


def run(db: Session, archive: RawArchive, transport: Transport, job: Job) -> IngestionRun:
    """Downloads what is missing, translates and saves. Repeating it duplicates nothing."""
    with _alone(db, job.adapter):
        current = _unfinished(db, job) or IngestionRun(
            adapter=job.adapter, adapter_version=job.version, params=job.params
        )
        current.status, current.error_code, current.error_detail = "running", None, None
        db.add(current)
        db.commit()
        run_id = current.id
        try:
            outcome = job.collect(_recorder(db, archive, transport, run_id))
            current.stats = outcome.save(db, current)
            current.result_sha256 = outcome.sha256
            current.status, current.resumable = "succeeded", False
            current.finished_at = datetime.now(UTC)
            db.commit()
        except Exception as exc:
            db.rollback()
            current = db.get_one(IngestionRun, run_id)
            known = exc if isinstance(exc, IngestionError) else None
            current.status = "failed"
            current.finished_at = datetime.now(UTC)
            current.error_code = known.code if known else "INTERNAL"
            current.error_detail = (known.detail if known else type(exc).__name__)[:300]
            current.resumable = known is not None and known.resumable
            db.commit()
            raise
        return current


def _unfinished(db: Session, job: Job) -> IngestionRun | None:
    return db.scalars(
        select(IngestionRun)
        .where(
            IngestionRun.adapter == job.adapter,
            IngestionRun.adapter_version == job.version,
            IngestionRun.params == job.params,
            IngestionRun.resumable,
            IngestionRun.started_at > datetime.now(UTC) - RESUME_WITHIN,
        )
        .order_by(IngestionRun.started_at.desc())
        .limit(1)
    ).first()


def _recorder(db: Session, archive: RawArchive, transport: Transport, run_id: uuid.UUID) -> Fetch:
    def fetch(request: Request) -> bytes:
        capture = db.get(RawCapture, (run_id, request.key))
        if capture is not None:
            return archive.read(capture.sha256)
        body = transport.get(request.url)
        db.add(
            RawCapture(
                run_id=run_id,
                key=request.key,
                url=request.url,
                sha256=archive.write(body),
                size=len(body),
            )
        )
        db.commit()
        return body

    return fetch


def replay(db: Session, archive: RawArchive, store: BarStore, run_id: uuid.UUID) -> bool:
    """Translates the archived answers again, offline. True if the result is the same."""
    past = db.get(IngestionRun, run_id)
    if past is None or past.status != "succeeded":
        raise IngestionError("NOT_REPLAYABLE", "no finished run has that identifier")
    job = sec_job(past.params["cik"]) if past.adapter == sec.ADAPTER else simulated_job(store)

    def fetch(request: Request) -> bytes:
        capture = db.get(RawCapture, (run_id, request.key))
        if capture is None:
            raise IngestionError("NOT_REPLAYABLE", f"{request.key} was never downloaded")
        return archive.read(capture.sha256)

    return job.collect(fetch).sha256 == past.result_sha256


# --- Asking --------------------------------------------------------------------------------


def runs(db: Session, limit: int) -> Sequence[tuple[IngestionRun, int]]:
    captures = (
        select(func.count())
        .where(RawCapture.run_id == IngestionRun.id)
        .correlate(IngestionRun)
        .scalar_subquery()
    )
    query = select(IngestionRun, captures).order_by(IngestionRun.started_at.desc(), IngestionRun.id)
    return [(run, count) for run, count in db.execute(query.limit(limit))]


def last_filings_run(db: Session, cik: str) -> IngestionRun | None:
    return db.scalars(
        select(IngestionRun)
        .where(
            IngestionRun.adapter == sec.ADAPTER,
            IngestionRun.params == {"cik": cik},
            IngestionRun.status == "succeeded",
        )
        .order_by(IngestionRun.finished_at.desc())
        .limit(1)
    ).first()


def issuers(db: Session) -> list[IngestionRun]:
    """The last finished download of each company, in the order of their names today."""
    cik = IngestionRun.params["cik"].as_string()
    rows = db.scalars(
        select(IngestionRun)
        .where(IngestionRun.adapter == sec.ADAPTER, IngestionRun.status == "succeeded")
        .ext(distinct_on(cik))
        .order_by(cik, IngestionRun.finished_at.desc())
    )
    return sorted(rows, key=lambda r: (r.stats.get("name_today", "").casefold(), r.params["cik"]))


def filings(
    db: Session, cik: str, as_of: datetime, form: str | None, limit: int, offset: int
) -> tuple[int, Sequence[SecFiling]]:
    latest = aliased(SecFiling, _latest(cik).subquery())
    """Without those whose real date is unknown: showing them would tell the future."""
    conditions = [latest.available_at <= as_of, latest.form.not_in(sec.RELEASED_LATER)]
    if form:
        conditions.append(latest.form == form)
    total = db.scalar(select(func.count()).select_from(latest).where(*conditions)) or 0
    query = select(latest).where(*conditions)
    ordered = query.order_by(latest.available_at.desc(), latest.accession.desc())
    return total, db.scalars(ordered.limit(limit).offset(offset)).all()


def sec_transport(settings: Settings) -> Transport:
    if not settings.sec_contact:
        raise IngestionError("CONTACT_MISSING", "SCL_SEC_CONTACT")
    return sec.transport(settings.sec_contact)
