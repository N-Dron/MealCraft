"""Фикстуры pytest для изолированного тестирования MealCraft."""
from __future__ import annotations
import pytest
from app import create_app
from app.config import TestConfig
from seed import seed_database


@pytest.fixture()
def app(tmp_path):
    db_file = str(tmp_path / "test_mealcraft.db")
    class LocalTestConfig(TestConfig):
        DATABASE_PATH = db_file
    seed_database(db_file)
    flask_app = create_app(LocalTestConfig)
    yield flask_app


@pytest.fixture()
def client(app):
    return app.test_client()


def login_as(client, identifier: str, password: str):
    return client.post("/login", data={"identifier": identifier, "password": password}, follow_redirects=False)
