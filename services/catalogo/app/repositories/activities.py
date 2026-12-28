from datetime import datetime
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


async def list_published(
    connection: AsyncConnection,
    category: str | None,
    starts_from: datetime | None,
    starts_until: datetime | None,
) -> list[dict]:
    cursor = connection.cursor(row_factory=dict_row)
    # A filter without a value lets every activity through
    await cursor.execute(
        """
        SELECT * FROM actividades
        WHERE estado = 'PUBLICADA'
            AND (%(category)s::text IS NULL OR categoria = %(category)s)
            AND (%(from)s::timestamptz IS NULL OR inicio >= %(from)s)
            AND (%(until)s::timestamptz IS NULL OR inicio <= %(until)s)
        ORDER BY inicio, id
        """,
        {"category": category, "from": starts_from, "until": starts_until},
    )
    return await cursor.fetchall()


async def get_published(
    connection: AsyncConnection, activity_id: UUID
) -> dict | None:
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute(
        "SELECT * FROM actividades WHERE id = %s AND estado = 'PUBLICADA'",
        [activity_id],
    )
    return await cursor.fetchone()


async def list_by_organizer(
    connection: AsyncConnection, organizer_id: UUID
) -> list[dict]:
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute(
        """
        SELECT * FROM actividades WHERE organizador_id = %s
        ORDER BY inicio, id
        """,
        [organizer_id],
    )
    return await cursor.fetchall()
