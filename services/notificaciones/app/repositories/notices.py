from uuid import UUID

from psycopg import AsyncConnection
from psycopg.rows import dict_row


async def save_notice(connection: AsyncConnection, notice: dict) -> None:
    await connection.execute(
        """
        INSERT INTO avisos (
            id, usuario_id, actividad_id, tipo, mensaje, fecha
        ) VALUES (
            %(id)s, %(usuario_id)s, %(actividad_id)s, %(tipo)s, %(mensaje)s,
            %(fecha)s
        )
        ON CONFLICT (id) DO NOTHING
        """,
        notice,
    )


async def list_notices(
    connection: AsyncConnection, user_id: UUID
) -> list[dict]:
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute(
        """
        SELECT id, actividad_id, tipo, mensaje, fecha
        FROM avisos WHERE usuario_id = %s
        ORDER BY fecha DESC, id
        """,
        [user_id],
    )
    return await cursor.fetchall()
