"""Конфигурация приложения MealCraft через переменные окружения."""
from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent.parent


def resolve_sqlite_path(database_url: str | None = None) -> str:
    url = database_url or os.getenv("DATABASE_URL", "sqlite:///instance/mealcraft.db")
    if url == "sqlite:///:memory:":
        return ":memory:"
    if url.startswith("sqlite:///"):
        rel = url[len("sqlite:///"):]
        path = Path(rel)
        if not path.is_absolute():
            path = BASE_DIR / path
        return str(path)
    return url


class Config:
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-insecure-fallback-change-in-env")
    DATABASE_PATH: str = resolve_sqlite_path()
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "Lax"
    TESTING: bool = False
    WTF_CSRF_ENABLED: bool = True


class TestConfig(Config):
    TESTING: bool = True
    SECRET_KEY: str = "test-secret-key-mealcraft"
    WTF_CSRF_ENABLED: bool = False
