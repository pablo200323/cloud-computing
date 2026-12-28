from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

from app.config import Settings
from app.main import app, settings
from app.migrate import SQL_FOLDER, migrate
from app.seed import seed


@pytest.fixture
def empty_database():
    server_url = Settings().database_url
    name = f"test_{uuid4().hex}"
    with psycopg.connect(server_url, autocommit=True) as connection:
        identifier = sql.Identifier(name)
        connection.execute(sql.SQL("CREATE DATABASE {}").format(identifier))
        yield make_conninfo(server_url, dbname=name)
        connection.execute(
            sql.SQL("DROP DATABASE {} WITH (FORCE)").format(identifier)
        )


@pytest.fixture
def catalog_database(empty_database):
    migrate(empty_database, SQL_FOLDER)
    seed(empty_database)
    return empty_database


@pytest.fixture
def client(catalog_database, monkeypatch):
    monkeypatch.setattr(settings, "database_url", catalog_database)
    with TestClient(app) as client:
        yield client
