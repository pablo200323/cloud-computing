import psycopg
import pytest

from app.migrate import SQL_FOLDER, migrate

ORGANIZER_ID = "00000000-0000-0000-0000-000000000002"
ACTIVITY = {
    "organizador_id": ORGANIZER_ID,
    "titulo": "Taller de escalada",
    "descripcion": "Iniciación en rocódromo",
    "categoria": "deporte",
    "lugar": "Pabellón deportivo",
    "inicio": "2027-02-10T18:00:00+01:00",
    "fin": "2027-02-10T20:00:00+01:00",
    "aforo": 30,
    "apertura_inscripcion": "2027-02-01T10:00:00+01:00",
    "cierre_inscripcion": "2027-02-09T23:59:00+01:00",
}


@pytest.fixture
def connection(empty_database):
    migrate(empty_database, SQL_FOLDER)
    with psycopg.connect(empty_database, autocommit=True) as connection:
        insert_user(connection, ORGANIZER_ID, "ana@example.com", "ORGANIZADOR")
        yield connection


def insert_user(connection, user_id, email, role):
    connection.execute(
        "INSERT INTO usuarios (id, nombre, email, rol)"
        " VALUES (%s, 'Ana', %s, %s)",
        [user_id, email, role],
    )


def insert_activity(connection, **changes):
    connection.execute(
        """
        INSERT INTO actividades (
            organizador_id, titulo, descripcion, categoria, lugar, inicio,
            fin, aforo, apertura_inscripcion, cierre_inscripcion
        ) VALUES (
            %(organizador_id)s, %(titulo)s, %(descripcion)s, %(categoria)s,
            %(lugar)s, %(inicio)s, %(fin)s, %(aforo)s,
            %(apertura_inscripcion)s, %(cierre_inscripcion)s
        )
        """,
        ACTIVITY | changes,
    )


def test_registration_can_close_when_the_activity_starts(connection):
    insert_activity(connection, cierre_inscripcion=ACTIVITY["inicio"])

    rows = connection.execute("SELECT estado FROM actividades").fetchall()
    assert rows == [("BORRADOR",)]


@pytest.mark.parametrize(
    "changes, constraint",
    [
        ({"aforo": 0}, "actividades_aforo_check"),
        ({"fin": ACTIVITY["inicio"]}, "fin_tras_inicio"),
        (
            {"cierre_inscripcion": ACTIVITY["apertura_inscripcion"]},
            "cierre_tras_apertura",
        ),
        ({"cierre_inscripcion": ACTIVITY["fin"]}, "cierre_antes_de_inicio"),
    ],
)
def test_rejects_inconsistent_activities(connection, changes, constraint):
    with pytest.raises(psycopg.errors.CheckViolation) as error:
        insert_activity(connection, **changes)

    assert error.value.diag.constraint_name == constraint


def test_rejects_an_organizer_that_does_not_exist(connection):
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        insert_activity(
            connection,
            organizador_id="00000000-0000-0000-0000-000000000009",
        )


def test_rejects_a_repeated_email(connection):
    with pytest.raises(psycopg.errors.UniqueViolation):
        insert_user(
            connection,
            "00000000-0000-0000-0000-000000000009",
            "ana@example.com",
            "PARTICIPANTE",
        )
