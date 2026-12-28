import psycopg
from fastapi.testclient import TestClient

from app.main import app

URL = "/api/v1/inscripciones"
ANA = "00000000-0000-0000-0000-000000000004"
LUIS = "00000000-0000-0000-0000-000000000005"


def add_registration(database_url, user_id, title, start, status="CONFIRMADA"):
    with psycopg.connect(database_url) as connection:
        connection.execute(
            """
            WITH actividad AS (
                INSERT INTO cupos VALUES (
                    gen_random_uuid(), gen_random_uuid(), %s, 5, 4,
                    %s, '2027-01-01', '2027-02-01'
                )
                RETURNING actividad_id
            )
            INSERT INTO inscripciones (
                actividad_id, usuario_id, estado, origen
            )
            SELECT actividad_id, %s, %s, 'DIRECTA' FROM actividad
            """,
            [title, start, user_id, status],
        )


def test_shows_only_my_confirmed_registrations_in_order(bookings_database):
    add_registration(bookings_database, ANA, "Vela", "2027-03-02T10:00Z")
    add_registration(bookings_database, ANA, "Escalada", "2027-03-01T10:00Z")
    add_registration(bookings_database, LUIS, "Yoga", "2027-03-01T10:00Z")
    add_registration(
        bookings_database, ANA, "Surf", "2027-03-01T10:00Z", "CANCELADA"
    )

    with TestClient(app) as client:
        response = client.get(URL, headers={"X-Usuario-Id": ANA})

    assert response.status_code == 200
    registrations = response.json()["inscripciones"]
    assert [item["titulo"] for item in registrations] == ["Escalada", "Vela"]
    assert registrations[0]["inicio"] == "2027-03-01T10:00:00Z"


def test_my_registrations_need_a_user(bookings_database):
    with TestClient(app) as client:
        response = client.get(URL)

    assert response.status_code == 401
