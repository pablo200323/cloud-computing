from uuid import UUID

from psycopg import AsyncConnection


async def create_quota(connection: AsyncConnection, activity: dict) -> None:
    # The same event can arrive twice, and the second one must change nothing
    await connection.execute(
        """
        INSERT INTO cupos (
            actividad_id, organizador_id, titulo, aforo, plazas_libres,
            inicio, apertura_inscripcion, cierre_inscripcion
        ) VALUES (
            %(id)s, %(organizador_id)s, %(titulo)s, %(aforo)s, %(aforo)s,
            %(inicio)s, %(apertura_inscripcion)s, %(cierre_inscripcion)s
        )
        ON CONFLICT (actividad_id) DO NOTHING
        """,
        activity,
    )


async def get_free_places(
    connection: AsyncConnection, activity_id: UUID
) -> int | None:
    cursor = await connection.execute(
        "SELECT plazas_libres FROM cupos WHERE actividad_id = %s",
        [activity_id],
    )
    row = await cursor.fetchone()
    return row[0] if row else None
