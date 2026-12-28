import asyncio
from contextlib import asynccontextmanager

import aio_pika
from aio_pika.exceptions import AMQPError

EXCHANGE = "eventos"


class EventsUnavailable(Exception):
    pass


@asynccontextmanager
async def open_channel(rabbitmq_url: str):
    try:
        async with asyncio.timeout(3):
            async with await aio_pika.connect(rabbitmq_url) as connection:
                # Fail if no queue is there to receive the message
                yield await connection.channel(on_return_raises=True)
    except (AMQPError, OSError) as error:
        raise EventsUnavailable(repr(error)) from error


async def check_rabbitmq(rabbitmq_url: str) -> None:
    async with open_channel(rabbitmq_url):
        pass


async def publish(rabbitmq_url: str, event: str, body: bytes) -> None:
    async with open_channel(rabbitmq_url) as channel:
        exchange = await channel.declare_exchange(
            EXCHANGE, aio_pika.ExchangeType.TOPIC, durable=True
        )
        message = aio_pika.Message(
            body,
            content_type="application/json",
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )
        # Returns once RabbitMQ confirms that it has the message
        await exchange.publish(message, routing_key=event)
