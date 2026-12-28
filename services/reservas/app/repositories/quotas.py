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
