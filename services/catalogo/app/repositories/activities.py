from uuid import UUID

from psycopg import AsyncConnection
from psycopg.rows import dict_row


async def create_activity(
    connection: AsyncConnection, organizer_id: UUID, activity: dict
) -> dict:
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute(
        """
        INSERT INTO actividades (
            organizador_id, titulo, descripcion, categoria, lugar, inicio,
            fin, aforo, apertura_inscripcion, cierre_inscripcion
        ) VALUES (
            %(organizador_id)s, %(titulo)s, %(descripcion)s, %(categoria)s,
            %(lugar)s, %(inicio)s, %(fin)s, %(aforo)s,
            %(apertura_inscripcion)s, %(cierre_inscripcion)s
        )
        RETURNING *
        """,
        activity | {"organizador_id": organizer_id},
    )
    return await cursor.fetchone()


async def lock_activity(
    connection: AsyncConnection, activity_id: UUID
) -> dict | None:
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute(
        "SELECT * FROM actividades WHERE id = %s FOR UPDATE", [activity_id]
    )
    return await cursor.fetchone()


async def mark_as_published(
    connection: AsyncConnection, activity_id: UUID
) -> dict:
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute(
        "UPDATE actividades SET estado = 'PUBLICADA' WHERE id = %s"
        " RETURNING *",
        [activity_id],
    )
    return await cursor.fetchone()
