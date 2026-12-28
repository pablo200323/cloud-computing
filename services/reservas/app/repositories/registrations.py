from uuid import UUID

from psycopg import AsyncConnection
from psycopg.rows import dict_row


async def is_registered(
    connection: AsyncConnection, activity_id: UUID, user_id: UUID
) -> bool:
    cursor = await connection.execute(
        """
        SELECT 1 FROM inscripciones
        WHERE actividad_id = %s AND usuario_id = %s
            AND estado = 'CONFIRMADA'
        """,
        [activity_id, user_id],
    )
    return await cursor.fetchone() is not None


async def create_registration(
    connection: AsyncConnection, activity_id: UUID, user_id: UUID
) -> dict:
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute(
        """
        INSERT INTO inscripciones (actividad_id, usuario_id, origen)
        VALUES (%s, %s, 'DIRECTA')
        RETURNING id, actividad_id, estado, origen, confirmada_en
        """,
        [activity_id, user_id],
    )
    return await cursor.fetchone()


async def list_confirmed(
    connection: AsyncConnection, user_id: UUID
) -> list[dict]:
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute(
        """
        SELECT id, actividad_id, titulo, inicio, estado, confirmada_en
        FROM inscripciones JOIN cupos USING (actividad_id)
        WHERE usuario_id = %s AND estado = 'CONFIRMADA'
        ORDER BY inicio, id
        """,
        [user_id],
    )
    return await cursor.fetchall()
