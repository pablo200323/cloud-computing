import asyncio
import logging
from datetime import UTC, datetime
from uuid import UUID, uuid4

import aio_pika
import psycopg
from aio_pika.abc import AbstractIncomingMessage
from aio_pika.exceptions import AMQPError
from psycopg_pool import AsyncConnectionPool
from pydantic import AwareDatetime, BaseModel, Field, ValidationError

from app.repositories.quotas import create_quota

EXCHANGE = "eventos"
QUEUE = "reservas"

logger = logging.getLogger(__name__)


class EventsUnavailable(Exception):
    pass


class ActivityPublished(BaseModel):
    id: UUID
    organizador_id: UUID
    titulo: str
    aforo: int
    inicio: AwareDatetime
    apertura_inscripcion: AwareDatetime
    cierre_inscripcion: AwareDatetime


class UserEvent(BaseModel):
    # RabbitMQ can deliver it twice, and the id shows that it is the same one
    id: UUID = Field(default_factory=uuid4)
    fecha: datetime = Field(default_factory=lambda: datetime.now(UTC))
    actividad_id: UUID
    usuario_id: UUID
    titulo: str


async def check_rabbitmq(rabbitmq_url: str) -> None:
    try:
        async with asyncio.timeout(3):
            async with await aio_pika.connect(rabbitmq_url):
                pass
    except (AMQPError, OSError) as error:
        raise EventsUnavailable(repr(error)) from error


async def publish(rabbitmq_url: str, event: str, bodies: list[bytes]) -> None:
    try:
        async with await aio_pika.connect(
            rabbitmq_url, timeout=3
        ) as connection:
            channel = await connection.channel()
            exchange = await channel.declare_exchange(
                EXCHANGE, aio_pika.ExchangeType.TOPIC, durable=True
            )
            for body in bodies:
                message = aio_pika.Message(
                    body,
                    content_type="application/json",
                    delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                )
                # These are only notices, so it's fine if nobody listens
                await exchange.publish(
                    message, routing_key=event, mandatory=False, timeout=3
                )
    except (AMQPError, OSError) as error:
        raise EventsUnavailable(repr(error)) from error


async def consume(rabbitmq_url: str, pool: AsyncConnectionPool) -> None:
    while True:
        try:
            await listen(rabbitmq_url, pool)
        except Exception as error:
            # Any error here would silently stop the events, so always retry
            logger.warning("Not receiving events, retrying: %r", error)
        await asyncio.sleep(2)


async def listen(rabbitmq_url: str, pool: AsyncConnectionPool) -> None:
    async def handle(message: AbstractIncomingMessage) -> None:
        await handle_event(message, pool)

    async with await aio_pika.connect(rabbitmq_url, timeout=5) as connection:
        closed = asyncio.Event()
        connection.close_callbacks.add(lambda *_: closed.set())

        channel = await connection.channel()
        # One at a time, so events are handled in the order they arrive
        await channel.set_qos(prefetch_count=1)
        exchange = await channel.declare_exchange(
            EXCHANGE, aio_pika.ExchangeType.TOPIC, durable=True
        )
        queue = await channel.declare_queue(QUEUE, durable=True)
        await queue.bind(exchange, "actividad.publicada")
        await queue.consume(handle)
        # connection.closed() never returns if RabbitMQ goes down
        await closed.wait()


async def handle_event(
    message: AbstractIncomingMessage, pool: AsyncConnectionPool
) -> None:
    try:
        event = ActivityPublished.model_validate_json(message.body)
        async with pool.connection() as connection:
            await create_quota(connection, event.model_dump())
    except ValidationError as error:
        # It would fail every time, so don't put it back in the queue
        logger.error("Discarded invalid event: %s", error)
        await message.reject(requeue=False)
    except psycopg.OperationalError as error:
        logger.warning("Event returned to the queue: %r", error)
        await asyncio.sleep(1)
        await message.reject(requeue=True)
    else:
        await message.ack()
