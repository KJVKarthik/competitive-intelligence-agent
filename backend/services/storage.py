import sqlite3
from contextlib import contextmanager
from pathlib import Path

from backend.config.settings import get_settings

ROOT = Path(__file__).resolve().parents[2]


class Database:
    def __init__(self, connection, postgres=False):
        self.connection = connection
        self.postgres = postgres

    def execute(self, sql, params=()):
        return self.connection.execute(sql.replace("?", "%s") if self.postgres else sql, params)

    def rows(self, sql, params=()):
        return [dict(row) for row in self.execute(sql, params).fetchall()]

    def one(self, sql, params=()):
        row = self.execute(sql, params).fetchone()
        return dict(row) if row is not None else None


@contextmanager
def database():
    settings = get_settings()
    if settings.database_url:
        import psycopg
        from psycopg.rows import dict_row

        connection = psycopg.connect(settings.database_url, row_factory=dict_row, connect_timeout=5)
    else:
        path = Path(settings.sqlite_path)
        if not path.is_absolute():
            path = ROOT / path
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(path, timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield Database(connection, bool(settings.database_url))
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():
    if get_settings().data_mode not in ("demo", "live"):
        raise ValueError("DATA_MODE must be demo or live")
    if not get_settings().database_url:
        with database() as db:
            db.connection.executescript((ROOT / "database/migrations/202612190001_initial.sql").read_text())
    else:
        with database() as db:
            db.one("select count(*) as count from competitors")
