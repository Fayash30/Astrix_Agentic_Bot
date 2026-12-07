
import sqlite3

from contextlib import contextmanager, closing
from pathlib import Path

import psycopg

from app.core.config import get_settings


settings = get_settings()


def using_postgres():
    return settings.database_backend == "postgres"


class DatabaseConnection:

    def __init__(self, connection):
        self.connection = connection

    def execute(self, query, params=()):

        if using_postgres():
            query = query.replace("?", "%s")

        return self.connection.execute(
            query,
            params
        )


@contextmanager
def database_connection(sqlite_path):

    if using_postgres():

        if not settings.database_url:
            raise RuntimeError(
                "DATABASE_URL is required"
            )

        with psycopg.connect(
            settings.database_url,
            connect_timeout=15,
        ) as conn:

            yield DatabaseConnection(conn)

    else:

        path = Path(sqlite_path)

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with closing(
            sqlite3.connect(path, timeout=30)
        ) as conn:

            with conn:
                yield DatabaseConnection(conn)


def acquire_write_lock(conn):

    if using_postgres():

        conn.execute(
            "SELECT pg_advisory_xact_lock(7842001)"
        )

    else:

        conn.execute("BEGIN IMMEDIATE")
    