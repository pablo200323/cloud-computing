from datetime import datetime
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


async def get_registration_period(
    connection: AsyncConnection, activity_id: UUID
) -> tuple[datetime, datetime] | None:
    cursor = await connection.execute(
        """
        SELECT apertura_inscripcion, cierre_inscripcion
        FROM cupos WHERE actividad_id = %s
        """,
        [activity_id],
    )
    return await cursor.fetchone()


async def take_place(
    connection: AsyncConnection, activity_id: UUID
) -> int | None:
    # Check and subtract together, so two people can't get the last place
    cursor = await connection.execute(
        """
        UPDATE cupos SET plazas_libres = plazas_libres - 1
        WHERE actividad_id = %s AND plazas_libres > 0
        RETURNING plazas_libres
        """,
        [activity_id],
    )
    row = await cursor.fetchone()
    return row[0] if row else None


async def count_confirmed(
    connection: AsyncConnection, activity_id: UUID
) -> str:
    # The database rejects this if it would go over the capacity
    cursor = await connection.execute(
        """
        UPDATE cupos SET confirmadas = confirmadas + 1
        WHERE actividad_id = %s
        RETURNING titulo
        """,
        [activity_id],
    )
    return (await cursor.fetchone())[0]
