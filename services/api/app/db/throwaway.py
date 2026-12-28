"""Creates disposable databases for automated tests. Refuses to touch any other database."""

import psycopg
from psycopg import sql
from sqlalchemy import make_url

SAFE_SUFFIXES = ("_test", "_e2e")


def throwaway_url(base_url: str, suffix: str) -> str:
    """Same server and credentials as base_url, with a database name ending in suffix."""
    url = make_url(base_url)
    name = url.database or ""
    if not name.endswith(suffix):
        url = url.set(database=f"{name}{suffix}")
    return url.render_as_string(hide_password=False)


def recreate(database_url: str) -> None:
    url = make_url(database_url)
    if not url.database or not url.database.endswith(SAFE_SUFFIXES):
        raise ValueError(f"only databases ending in {SAFE_SUFFIXES} can be recreated")
    with psycopg.connect(
        host=url.host,
        port=url.port,
        user=url.username,
        password=url.password,
        dbname="postgres",
        autocommit=True,
        connect_timeout=5,
    ) as admin:
        name = sql.Identifier(url.database)
        admin.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(name))
        admin.execute(sql.SQL("CREATE DATABASE {}").format(name))
