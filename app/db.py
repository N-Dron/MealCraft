"""Слой подключения к базе данных SQLite с контролем внешних ключей."""
from __future__ import annotations

import sqlite3


class DatabaseError(Exception):
    """Исключение уровня доступа к данным."""


def get_db() -> sqlite3.Connection:
    """Возвращает соединение SQLite в рамках текущего HTTP-запроса."""
    from flask import current_app, g

    if "db" not in g:
        db_path = current_app.config["DATABASE_PATH"]
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        g.db = conn
    return g.db


def close_db(exception: BaseException | None = None) -> None:
    from flask import g

    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db_hooks(app) -> None:
    app.teardown_appcontext(close_db)
