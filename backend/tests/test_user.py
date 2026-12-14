import os

os.environ.setdefault("DB_ADDR", "localhost")
os.environ.setdefault("DB_USER", "postgres")
os.environ.setdefault("DB_PASSWORD", "postgres")
os.environ.setdefault("DB_NAME", "test")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from user_backend.__main__ import app
from user_backend.models.base import Base
from user_backend.models.user import User

client = TestClient(app)

USERS = [
    {"id": 1, "name": "Ivan Ivanov", "age": 25, "male": True},
    {"id": 2, "name": "Petr Petrov", "age": 30, "male": True},
]


@pytest.fixture(autouse=True)
def prepare_db(monkeypatch):
    """Создаёт чистую in-memory БД SQLite перед каждым тестом."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    maker = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    monkeypatch.setattr("user_backend.db.session.engine", engine)
    monkeypatch.setattr("user_backend.db.session._session", maker)

    with maker() as db:
        db.add_all([User(**user) for user in USERS])
        db.commit()

    yield


def test_get_existed_user():
    """Получение существующего пользователя."""
    response = client.get("/api/v1/users/1")
    assert response.status_code == 200
    assert response.json() == USERS[0]


def test_get_unexisted_user():
    """Получение несуществующего пользователя."""
    response = client.get("/api/v1/users/999")
    assert response.status_code == 404


def test_get_all_users():
    """Получение списка пользователей."""
    response = client.get("/api/v1/users/")
    assert response.status_code == 200
    assert sorted(response.json(), key=lambda item: item["id"]) == USERS


def test_create_user():
    """Создание пользователя."""
    response = client.post(
        "/api/v1/users/",
        json={"name": "New User", "age": 20, "male": True},
    )
    assert response.status_code == 201
    assert response.json() == 3

    check = client.get("/api/v1/users/3")
    assert check.status_code == 200
    assert check.json()["name"] == "New User"


def test_update_user():
    """Изменение имени пользователя."""
    response = client.put("/api/v1/users/1", json={"name": "Ivan Updated"})
    assert response.status_code == 204

    check = client.get("/api/v1/users/1")
    assert check.status_code == 200
    assert check.json() == {
        "id": 1,
        "name": "Ivan Updated",
        "age": 25,
        "male": True,
    }


def test_delete_user():
    """Удаление пользователя."""
    response = client.delete("/api/v1/users", params={"user_id": 2})
    assert response.status_code == 204
    assert client.get("/api/v1/users/2").status_code == 404
