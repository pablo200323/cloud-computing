import asyncio
import json

import aio_pika
import psycopg
import pytest

from app.clock import release_and_notify
from app.config import Settings
from app.database import create_pool
from app.events import EXCHANGE, EventsUnavailable

ACTIVITY_ID = "00000000-0000-0000-0000-000000000101"
OTHER_ACTIVITY_ID = "00000000-0000-0000-0000-000000000102"
ANA = "00000000-0000-0000-0000-000000000004"
LUIS = "00000000-0000-0000-0000-000000000005"


def add_hold(database_url, activity_id, user_id, expires):
    with psycopg.connect(database_url) as connection:
        connection.execute(
            "INSERT INTO retenciones VALUES (%s, %s, now() + %s::interval)",
            [activity_id, user_id, expires],
        )
        connection.execute(
            """
            UPDATE cupos SET plazas_libres = plazas_libres - 1
            WHERE actividad_id = %s
            """,
            [activity_id],
        )


def read(database_url, query):
    with psycopg.connect(database_url) as connection:
        return [str(row[0]) for row in connection.execute(query)]


async def run_round(database_url, rabbitmq_url):
    async with create_pool(database_url) as pool:
        await release_and_notify(pool, rabbitmq_url)


def test_only_expired_holds_are_released(bookings_database, add_quota):
    add_quota(ACTIVITY_ID, places=5)
    add_quota(OTHER_ACTIVITY_ID, places=5)
    add_hold(bookings_database, ACTIVITY_ID, ANA, "-1 minute")
    add_hold(bookings_database, ACTIVITY_ID, LUIS, "-1 minute")
    add_hold(bookings_database, OTHER_ACTIVITY_ID, ANA, "-1 minute")
    add_hold(bookings_database, OTHER_ACTIVITY_ID, LUIS, "1 minute")

    asyncio.run(run_round(bookings_database, Settings().rabbitmq_url))

    places = "SELECT plazas_libres FROM cupos ORDER BY actividad_id"
    assert read(bookings_database, places) == ["5", "4"]
    holds = "SELECT usuario_id FROM retenciones"
    assert read(bookings_database, holds) == [LUIS]


def test_an_expired_hold_sends_a_notice(bookings_database, add_quota):
    add_quota(ACTIVITY_ID, places=5)
    add_hold(bookings_database, ACTIVITY_ID, ANA, "-1 minute")
    rabbitmq_url = Settings().rabbitmq_url

    async def run():
        async with await aio_pika.connect(rabbitmq_url) as connection:
            channel = await connection.channel()
            exchange = await channel.declare_exchange(
                EXCHANGE, aio_pika.ExchangeType.TOPIC, durable=True
            )
            queue = await channel.declare_queue(exclusive=True)
            await queue.bind(exchange, "retencion.caducada")
            await run_round(bookings_database, rabbitmq_url)
            message = await queue.get(no_ack=True, timeout=5)
            return json.loads(message.body)

    assert asyncio.run(run()) == {
        "actividad_id": ACTIVITY_ID,
        "usuario_id": ANA,
        "titulo": "Taller",
    }


def test_places_are_released_when_rabbitmq_is_down(
    bookings_database, add_quota
):
    add_quota(ACTIVITY_ID, places=5)
    add_hold(bookings_database, ACTIVITY_ID, ANA, "-1 minute")

    with pytest.raises(EventsUnavailable):
        asyncio.run(run_round(bookings_database, "amqp://localhost:1/"))

    places = "SELECT plazas_libres FROM cupos"
    assert read(bookings_database, places) == ["5"]
