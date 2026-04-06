from __future__ import annotations

from sqlite3 import OperationalError

from app.config import DB_PATH
from app.database import get_connection
from app.importer import import_all
from app.schema import create_schema


def ensure_database_initialized() -> None:
    if not DB_PATH.exists():
        create_schema()
        import_all()
        return

    try:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'users'"
            ).fetchone()
    except OperationalError:
        row = None

    if row is None:
        create_schema()
        import_all()
