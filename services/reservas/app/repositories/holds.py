from datetime import timedelta
from uuid import UUID

from psycopg import AsyncConnection
from psycopg.rows import dict_row


async def save_hold(
    connection: AsyncConnection,
    activity_id: UUID,
    user_id: UUID,
    duration: timedelta,
) -> dict | None:
    # An expired hold still has its place until the clock removes it,
    # so it can be renewed without taking another one
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute(
        """
        INSERT INTO retenciones (actividad_id, usuario_id, expira_en)
        VALUES (%s, %s, now() + %s)
        ON CONFLICT (actividad_id, usuario_id) DO UPDATE
            SET expira_en = EXCLUDED.expira_en
            WHERE retenciones.expira_en <= now()
        RETURNING expira_en, old.expira_en IS NOT NULL AS renovada
        """,
        [activity_id, user_id, duration],
    )
    return await cursor.fetchone()


async def use_hold(
    connection: AsyncConnection, activity_id: UUID, user_id: UUID
) -> bool:
    cursor = await connection.execute(
        """
        DELETE FROM retenciones
        WHERE actividad_id = %s AND usuario_id = %s AND expira_en > now()
        """,
        [activity_id, user_id],
    )
    return cursor.rowcount == 1


async def release_expired(connection: AsyncConnection) -> list[dict]:
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute(
        """
        WITH caducadas AS (
            DELETE FROM retenciones WHERE expira_en <= now()
            RETURNING actividad_id, usuario_id
        ), por_actividad AS (
            SELECT actividad_id, count(*) AS total
            FROM caducadas GROUP BY actividad_id
        ), liberadas AS (
            UPDATE cupos SET plazas_libres = plazas_libres + total
            FROM por_actividad
            WHERE cupos.actividad_id = por_actividad.actividad_id
        )
        SELECT actividad_id, usuario_id, titulo
        FROM caducadas JOIN cupos USING (actividad_id)
        """
    )
    return await cursor.fetchall()


async def list_active(
    connection: AsyncConnection, user_id: UUID
) -> list[dict]:
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute(
        """
        SELECT actividad_id, titulo, inicio, expira_en
        FROM retenciones JOIN cupos USING (actividad_id)
        WHERE usuario_id = %s AND expira_en > now()
        ORDER BY expira_en
        """,
        [user_id],
    )
    return await cursor.fetchall()
