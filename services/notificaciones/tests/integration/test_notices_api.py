import psycopg
from fastapi.testclient import TestClient

from app.main import app

URL = "/api/v1/notificaciones"
ANA = "00000000-0000-0000-0000-000000000004"
LUIS = "00000000-0000-0000-0000-000000000005"


def add_notice(database_url, user_id, message, date):
    with psycopg.connect(database_url) as connection:
        connection.execute(
            """
            INSERT INTO avisos VALUES (
                gen_random_uuid(), %s, gen_random_uuid(),
                'inscripcion.confirmada', %s, %s
            )
            """,
            [user_id, message, date],
        )


def test_shows_only_my_notices_with_the_newest_first(notices_database):
    add_notice(notices_database, ANA, "Antiguo", "2027-02-01T09:00Z")
    add_notice(notices_database, ANA, "Reciente", "2027-02-02T09:00Z")
    add_notice(notices_database, LUIS, "De Luis", "2027-02-03T09:00Z")

    with TestClient(app) as client:
        response = client.get(URL, headers={"X-Usuario-Id": ANA})

    assert response.status_code == 200
    notices = response.json()
    assert [item["mensaje"] for item in notices] == ["Reciente", "Antiguo"]
    assert notices[0]["fecha"] == "2027-02-02T09:00:00Z"


def test_my_notices_need_a_user(notices_database):
    with TestClient(app) as client:
        response = client.get(URL)

    assert response.status_code == 401
