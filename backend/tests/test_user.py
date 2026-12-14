import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from testcontainers.postgres import PostgresContainer

URL = "/api/v1/users"
USER = {"name": "Ivan Ivanov", "age": 21, "male": True}

@pytest.fixture(scope = "session")
def postgres():
    with PostgresContainer("postgres:16") as container:
        yield container


@pytest.fixture
def client(tmp_path, monkeypatch):
    for key in ("DB_USER", "DB_PASSWORD", "DB_NAME", "DB_ADDR"):
        monkeypatch.setenv(key, "test")

    from user_backend.__main__ import app
    from user_backend.db import session
    from user_backend.models.base import Base

    engine = create_engine(postgres.get_connection_url())
    Base.metadata.create_all(engine)
    monkeypatch.setattr(session, "_session", sessionmaker(bind=engine))
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def user_id(client):
    response = client.post(URL + "/", json=USER)
    assert response.status_code == 201
    assert isinstance(response.json(), int)
    return response.json()


def test_create_and_get(client, user_id):
    response = client.get(f"{URL}/{user_id}")
    assert response.status_code == 200
    assert response.json() == {"id": user_id, **USER}


def test_list(client, user_id):
    response = client.get(URL + "/")
    assert response.status_code == 200
    assert response.json() == [{"id": user_id, **USER}]


def test_get_missing(client):
    response = client.get(f"{URL}/1")
    assert response.status_code == 404
    assert response.json() == {"detail": "User not found"}


def test_update(client, user_id):
    path = f"{URL}/{user_id}"
    response = client.put(path, json={"name": "Petr"})
    assert response.status_code == 204
    expected = {"id": user_id, **USER, "name": "Petr"}
    assert client.get(path).json() == expected


def test_update_missing(client):
    response = client.put(f"{URL}/1", json={"age": 22})
    assert response.status_code == 404


def test_delete(client, user_id):
    response = client.delete(URL, params={"user_id": user_id})
    assert response.status_code == 204
    assert client.get(f"{URL}/{user_id}").status_code == 404


def test_create_without_age(client):
    response = client.post(URL + "/", json={"name": "Ivan"})
    assert response.status_code == 422


def test_empty_list(client):
    response = client.get(URL + "/")
    assert response.status_code == 200
    assert response.json() == []
