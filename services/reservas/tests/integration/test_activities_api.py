import psycopg
from fastapi.testclient import TestClient

from app.main import app

ACTIVITY_ID = "00000000-0000-0000-0000-000000000101"
URL = f"/api/v1/actividades/{ACTIVITY_ID}/disponibilidad"


def test_shows_the_places_left_right_now(bookings_database):
    with psycopg.connect(bookings_database, autocommit=True) as connection:
        connection.execute(
            """
            INSERT INTO cupos VALUES (
                %s, gen_random_uuid(), 'Taller', 30, 30,
                '2030-03-01', '2030-01-01', '2030-02-01'
            )
            """,
            [ACTIVITY_ID],
        )
        with TestClient(app) as client:
            before = client.get(URL)
            connection.execute("UPDATE cupos SET plazas_libres = 0")
            after = client.get(URL)

    assert before.status_code == 200
    assert before.json() == {"plazas_libres": 30}
    assert after.json() == {"plazas_libres": 0}


def test_an_activity_without_quota_is_404(bookings_database):
    with TestClient(app) as client:
        response = client.get(URL)

    assert response.status_code == 404
    assert response.json()["error"]["codigo"] == "ACTIVIDAD_NO_ENCONTRADA"
