import asyncio
import logging
from uuid import UUID

import aio_pika
import psycopg
from aio_pika.abc import AbstractIncomingMessage
from aio_pika.exceptions import AMQPError
from psycopg_pool import AsyncConnectionPool
from pydantic import AwareDatetime, BaseModel, ValidationError

from app.logic.notices import MESSAGES, write_message
from app.repositories.notices import save_notice

EXCHANGE = "eventos"
QUEUE = "notificaciones"

logger = logging.getLogger(__name__)


class EventsUnavailable(Exception):
    pass


class UserEvent(BaseModel):
    id: UUID
    fecha: AwareDatetime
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
        for event_type in MESSAGES:
            await queue.bind(exchange, event_type)
        await queue.consume(handle)
        # connection.closed() never returns if RabbitMQ goes down
        await closed.wait()


async def handle_event(
    message: AbstractIncomingMessage, pool: AsyncConnectionPool
) -> None:
    try:
        event = UserEvent.model_validate_json(message.body)
        notice = event.model_dump(exclude={"titulo"}) | {
            "tipo": message.routing_key,
            "mensaje": write_message(message.routing_key, event.titulo),
        }
        async with pool.connection() as connection:
            await save_notice(connection, notice)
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
