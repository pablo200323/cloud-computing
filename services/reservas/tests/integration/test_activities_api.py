from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.main import app

ACTIVITY_ID = "00000000-0000-0000-0000-000000000101"
URL = f"/api/v1/actividades/{ACTIVITY_ID}/disponibilidad"
HOLDS_URL = f"/api/v1/actividades/{ACTIVITY_ID}/retenciones"
USER = {"X-Usuario-Id": "00000000-0000-0000-0000-000000000004"}
OTHER_USER = {"X-Usuario-Id": "00000000-0000-0000-0000-000000000005"}


def error_code(response):
    return response.json()["error"]["codigo"]


def free_places(database_url):
    with psycopg.connect(database_url) as connection:
        return connection.execute(
            "SELECT plazas_libres FROM cupos"
        ).fetchone()[0]


def count_holds(database_url):
    with psycopg.connect(database_url) as connection:
        return connection.execute(
            "SELECT count(*) FROM retenciones"
        ).fetchone()[0]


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


def test_a_hold_takes_a_place_for_ten_minutes(bookings_database, add_quota):
    add_quota(ACTIVITY_ID, places=8)

    with TestClient(app) as client:
        response = client.post(HOLDS_URL, headers=USER)

    assert response.status_code == 201
    body = response.json()
    assert body["actividad_id"] == ACTIVITY_ID
    assert body["plazas_restantes"] == 7
    time_left = datetime.fromisoformat(body["expira_en"]) - datetime.now(UTC)
    assert timedelta(minutes=9, seconds=30) < time_left
    assert time_left <= timedelta(minutes=10)
    assert free_places(bookings_database) == 7


@pytest.mark.parametrize("headers", [{}, {"X-Usuario-Id": "ana"}])
def test_a_hold_needs_a_user(bookings_database, add_quota, headers):
    add_quota(ACTIVITY_ID, places=8)

    with TestClient(app) as client:
        response = client.post(HOLDS_URL, headers=headers)

    assert response.status_code == 401
    assert error_code(response) == "USUARIO_NO_IDENTIFICADO"
    assert free_places(bookings_database) == 8


def test_a_hold_in_an_unknown_activity_is_404(bookings_database):
    with TestClient(app) as client:
        response = client.post(HOLDS_URL, headers=USER)

    assert response.status_code == 404
    assert error_code(response) == "ACTIVIDAD_NO_ENCONTRADA"


@pytest.mark.parametrize(
    "opens, closes", [("1 hour", "1 day"), ("-2 days", "-1 hour")]
)
def test_no_holds_outside_the_registration_period(
    bookings_database, add_quota, opens, closes
):
    add_quota(ACTIVITY_ID, places=8, opens=opens, closes=closes)

    with TestClient(app) as client:
        response = client.post(HOLDS_URL, headers=USER)

    assert response.status_code == 409
    assert error_code(response) == "INSCRIPCION_CERRADA"
    assert free_places(bookings_database) == 8


def test_a_full_activity_does_not_keep_the_hold(bookings_database, add_quota):
    add_quota(ACTIVITY_ID, places=1)

    with TestClient(app) as client:
        client.post(HOLDS_URL, headers=USER)
        response = client.post(HOLDS_URL, headers=OTHER_USER)

    assert response.status_code == 409
    assert error_code(response) == "SIN_PLAZAS"
    assert count_holds(bookings_database) == 1


def test_only_one_person_gets_the_last_place(bookings_database, add_quota):
    add_quota(ACTIVITY_ID, places=1)

    with TestClient(app) as client, ThreadPoolExecutor(10) as threads:
        responses = list(
            threads.map(
                lambda user: client.post(
                    HOLDS_URL, headers={"X-Usuario-Id": user}
                ),
                [str(uuid4()) for _ in range(10)],
            )
        )

    codes = sorted(response.status_code for response in responses)
    assert codes == [201] + [409] * 9
    assert free_places(bookings_database) == 0
    assert count_holds(bookings_database) == 1


def test_one_person_asking_many_times_takes_one_place(
    bookings_database, add_quota
):
    add_quota(ACTIVITY_ID, places=8)

    with TestClient(app) as client, ThreadPoolExecutor(10) as threads:
        responses = list(
            threads.map(
                lambda _: client.post(HOLDS_URL, headers=USER), range(10)
            )
        )

    rejected = [item for item in responses if item.status_code != 201]
    assert len(rejected) == 9
    assert {error_code(item) for item in rejected} == {"YA_TIENE_PLAZA"}
    assert free_places(bookings_database) == 7


def test_renewing_an_expired_hold_keeps_the_same_place(
    bookings_database, add_quota
):
    add_quota(ACTIVITY_ID, places=1)

    with TestClient(app) as client:
        client.post(HOLDS_URL, headers=USER)
        with psycopg.connect(bookings_database) as connection:
            connection.execute("UPDATE retenciones SET expira_en = now()")
        response = client.post(HOLDS_URL, headers=USER)
        repeated = client.post(HOLDS_URL, headers=USER)

    assert response.status_code == 201
    assert response.json()["plazas_restantes"] == 0
    assert error_code(repeated) == "YA_TIENE_PLAZA"
