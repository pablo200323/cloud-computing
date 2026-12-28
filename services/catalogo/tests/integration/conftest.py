from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from app.config import Settings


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
