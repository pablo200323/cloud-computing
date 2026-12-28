import asyncio

from psycopg_pool import AsyncConnectionPool


def create_pool(database_url: str) -> AsyncConnectionPool:
    return AsyncConnectionPool(
        database_url,
        open=False,
        # Answer before the gateway gives up, which is after 10 seconds
        timeout=5,
        # Long retry waits would keep us offline after the database is back
        reconnect_timeout=5,
    )


async def check_database(pool: AsyncConnectionPool) -> None:
    async with asyncio.timeout(2):
        async with pool.connection() as connection:
            await connection.execute("SELECT 1")
