import psycopg

from app.config import Settings

# Fixed ids, so they can be used in the X-Usuario-Id header
USERS = [
    (
        "00000000-0000-0000-0000-000000000001",
        "Administrador",
        "administrador@example.com",
        "ADMINISTRADOR",
    ),
    (
        "00000000-0000-0000-0000-000000000002",
        "Organizador 1",
        "organizador1@example.com",
        "ORGANIZADOR",
    ),
    (
        "00000000-0000-0000-0000-000000000003",
        "Organizador 2",
        "organizador2@example.com",
        "ORGANIZADOR",
    ),
    (
        "00000000-0000-0000-0000-000000000004",
        "Participante 1",
        "participante1@example.com",
        "PARTICIPANTE",
    ),
    (
        "00000000-0000-0000-0000-000000000005",
        "Participante 2",
        "participante2@example.com",
        "PARTICIPANTE",
    ),
]


def seed(database_url: str) -> None:
    with psycopg.connect(database_url) as connection:
        connection.cursor().executemany(
            """
            INSERT INTO usuarios (id, nombre, email, rol)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT DO NOTHING
            """,
            USERS,
        )


if __name__ == "__main__":
    seed(Settings().database_url)
