import asyncio

from psycopg_pool import AsyncConnectionPool


def create_pool(database_url: str) -> AsyncConnectionPool:
    # Long retry waits would keep us offline after the database is back
    return AsyncConnectionPool(database_url, open=False, reconnect_timeout=5)


async def check_database(pool: AsyncConnectionPool) -> None:
    async with asyncio.timeout(2):
        async with pool.connection() as connection:
            await connection.execute("SELECT 1")
