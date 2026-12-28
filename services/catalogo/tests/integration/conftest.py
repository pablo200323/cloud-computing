import asyncio
from uuid import uuid4

import aio_pika
import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

from app.config import Settings
from app.events import EXCHANGE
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


def with_channel(action):
    async def run():
        url = Settings().rabbitmq_url
        async with await aio_pika.connect(url) as connection:
            return await action(await connection.channel())

    return asyncio.run(run())


@pytest.fixture
def no_queues():
    async def reset(channel):
        await channel.exchange_delete(EXCHANGE)

    with_channel(reset)


@pytest.fixture
def event_queue(no_queues):
    name = f"test_{uuid4().hex}"

    async def create(channel):
        exchange = await channel.declare_exchange(
            EXCHANGE, aio_pika.ExchangeType.TOPIC, durable=True
        )
        queue = await channel.declare_queue(name, durable=True)
        await queue.bind(exchange, "actividad.publicada")

    async def read(channel):
        queue = await channel.get_queue(name)
        bodies = []
        while message := await queue.get(no_ack=True, fail=False):
            bodies.append(message.body)
        return bodies

    async def delete(channel):
        await channel.queue_delete(name)

    with_channel(create)
    yield lambda: with_channel(read)
    with_channel(delete)
