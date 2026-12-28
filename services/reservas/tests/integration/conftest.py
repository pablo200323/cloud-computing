import asyncio
import json
from uuid import uuid4

import aio_pika
import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from app.config import Settings
from app.events import EXCHANGE, QUEUE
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
def bookings_database(empty_database, monkeypatch):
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
        await queue.bind(exchange, "actividad.publicada")

    def send(body: str):
        async def publish(channel):
            exchange = await channel.get_exchange(EXCHANGE)
            message = aio_pika.Message(body.encode())
            await exchange.publish(message, "actividad.publicada")

        with_channel(publish)

    with_channel(reset)
    return send


@pytest.fixture
def add_quota(bookings_database):
    def add(activity_id, places, opens="-1 hour", closes="1 day"):
        with psycopg.connect(bookings_database) as connection:
            connection.execute(
                """
                INSERT INTO cupos VALUES (
                    %s, gen_random_uuid(), 'Taller', %s, %s,
                    now() + interval '2 days',
                    now() + %s::interval, now() + %s::interval
                )
                """,
                [activity_id, places, places, opens, closes],
            )

    return add


@pytest.fixture
def capture_event():
    def capture(event, action):
        async def run():
            url = Settings().rabbitmq_url
            async with await aio_pika.connect(url) as connection:
                channel = await connection.channel()
                exchange = await channel.declare_exchange(
                    EXCHANGE, aio_pika.ExchangeType.TOPIC, durable=True
                )
                queue = await channel.declare_queue(exclusive=True)
                await queue.bind(exchange, event)
                await asyncio.to_thread(action)
                message = await queue.get(no_ack=True, timeout=5)
                return json.loads(message.body)

        return asyncio.run(run())

    return capture
