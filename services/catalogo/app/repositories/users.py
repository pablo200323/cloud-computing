from uuid import UUID

from psycopg import AsyncConnection


async def get_role(connection: AsyncConnection, user_id: UUID) -> str | None:
    cursor = await connection.execute(
        "SELECT rol FROM usuarios WHERE id = %s", [user_id]
    )
    row = await cursor.fetchone()
    return row[0] if row else None
