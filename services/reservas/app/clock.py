import asyncio
import logging
import signal
from contextlib import suppress
from uuid import UUID

from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel

from app.config import Settings
from app.database import create_pool
from app.events import publish
from app.repositories.holds import release_expired

SECONDS_BETWEEN_ROUNDS = 5

logger = logging.getLogger(__name__)


class HoldExpired(BaseModel):
    actividad_id: UUID
    usuario_id: UUID
    titulo: str


async def release_and_notify(
    pool: AsyncConnectionPool, rabbitmq_url: str
) -> None:
    async with pool.connection() as connection:
        expired = await release_expired(connection)
    # After the commit: losing a notice is better than blocking a place
    if expired:
        bodies = [
            HoldExpired(**hold).model_dump_json().encode() for hold in expired
        ]
        await publish(rabbitmq_url, "retencion.caducada", bodies)


async def main() -> None:
    settings = Settings()
    stop = asyncio.Event()
    asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, stop.set)

    async with create_pool(settings.database_url) as pool:
        while not stop.is_set():
            try:
                await release_and_notify(pool, settings.rabbitmq_url)
            except Exception as error:
                # Any error here would stop the clock, so try the next round
                logger.warning("Round not completed: %r", error)
            with suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), SECONDS_BETWEEN_ROUNDS)


if __name__ == "__main__":
    asyncio.run(main())
