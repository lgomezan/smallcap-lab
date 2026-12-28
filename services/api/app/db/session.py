from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().database_url,
        pool_pre_ping=True,
        max_overflow=5,  # ten connections in all: free databases allow few
        hide_parameters=True,  # keep emails and hashes out of exception messages
        connect_args={"connect_timeout": 3},
    )


def get_db() -> Iterator[Session]:
    with Session(get_engine(), expire_on_commit=False) as db:
        yield db


Db = Annotated[Session, Depends(get_db)]
