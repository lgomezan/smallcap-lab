"""Start on a hosting service: database up to date, demo data in place, and then the API.

All in one process, because the free machines are slow and starting Python three times is not free.
"""

import os
import sys

import uvicorn
from alembic.config import Config
from sqlalchemy.orm import Session

from alembic import command
from app.core.config import REPO_ROOT, get_settings
from app.db.session import get_engine
from app.modules.content.seed import seed as seed_content
from app.modules.market import synthetic
from app.modules.market.bars import BarStore
from app.modules.market.dataset import build_manifest, checksum
from app.modules.market.seed import seed as seed_market


def bake() -> None:
    """Writes the synthetic prices, without a database, while the image is being built."""
    store = BarStore(REPO_ROOT / "data")
    for data in (synthetic.market(), synthetic.defects()):
        store.write(checksum(build_manifest(data)), data.bars)


def prepare() -> None:
    command.upgrade(Config(str(REPO_ROOT / "services" / "api" / "alembic.ini")), "head")
    with Session(get_engine()) as db:
        seed_content(db)
        seed_market(db, BarStore(get_settings().data_dir))


def main() -> None:
    if "--bake" in sys.argv:
        bake()
        return
    prepare()
    # The address of the visitor comes from our web, with its key: nothing else is believed.
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",  # noqa: S104 - inside its container
        port=int(os.environ.get("PORT", "10000")),
        access_log=False,
        proxy_headers=False,
    )


if __name__ == "__main__":
    main()
