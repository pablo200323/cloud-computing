import asyncio
from uuid import uuid4

import aio_pika
import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from app.config import Settings
from app.events import EXCHANGE, QUEUE
from app.logic.notices import MESSAGES
from app.main import settings
from app.migrate import SQL_FOLDER, migrate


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
def notices_database(empty_database, monkeypatch):
    migrate(empty_database, SQL_FOLDER)
    monkeypatch.setattr(settings, "database_url", empty_database)
    return empty_database


@pytest.fixture
def send_event():
    def with_channel(action):
        async def run():
            url = Settings().rabbitmq_url
            async with await aio_pika.connect(url) as connection:
                await action(await connection.channel())

        asyncio.run(run())

    async def reset(channel):
        await channel.queue_delete(QUEUE)
        exchange = await channel.declare_exchange(
            EXCHANGE, aio_pika.ExchangeType.TOPIC, durable=True
        )
        queue = await channel.declare_queue(QUEUE, durable=True)
        for event_type in MESSAGES:
            await queue.bind(exchange, event_type)

    def send(event_type: str, body: str):
        async def publish(channel):
            exchange = await channel.get_exchange(EXCHANGE)
            message = aio_pika.Message(body.encode())
            await exchange.publish(message, event_type)

        with_channel(publish)

    with_channel(reset)
    return send
