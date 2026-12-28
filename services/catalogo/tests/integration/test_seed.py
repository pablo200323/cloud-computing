import psycopg

from app.migrate import SQL_FOLDER, migrate
from app.seed import seed


def test_loading_the_users_twice_does_not_duplicate_them(empty_database):
    migrate(empty_database, SQL_FOLDER)

    seed(empty_database)
    seed(empty_database)

    with psycopg.connect(empty_database) as connection:
        rows = connection.execute(
            "SELECT rol, count(*) FROM usuarios GROUP BY rol"
        ).fetchall()
    assert dict(rows) == {
        "ADMINISTRADOR": 1,
        "ORGANIZADOR": 2,
        "PARTICIPANTE": 2,
    }
