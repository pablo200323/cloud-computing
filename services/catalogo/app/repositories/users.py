from uuid import UUID

from psycopg import AsyncConnection
from psycopg.rows import dict_row


async def get_user(connection: AsyncConnection, user_id: UUID) -> dict | None:
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute("SELECT * FROM usuarios WHERE id = %s", [user_id])
    return await cursor.fetchone()


async def find_by_email(
    connection: AsyncConnection, email: str
) -> dict | None:
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute("SELECT * FROM usuarios WHERE email = %s", [email])
    return await cursor.fetchone()


async def list_users(connection: AsyncConnection) -> list[dict]:
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute("SELECT * FROM usuarios ORDER BY nombre, id")
    return await cursor.fetchall()


async def change_role(
    connection: AsyncConnection, user_id: UUID, role: str
) -> dict | None:
    # Administrators keep their role, so there is always at least one
    cursor = connection.cursor(row_factory=dict_row)
    await cursor.execute(
        """
        UPDATE usuarios SET rol = %s
        WHERE id = %s AND rol <> 'ADMINISTRADOR'
        RETURNING *
        """,
        [role, user_id],
    )
    return await cursor.fetchone()
