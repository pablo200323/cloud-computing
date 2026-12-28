import json
import time

import psycopg
from fastapi.testclient import TestClient

from app.main import app

FIRST_ID = "00000000-0000-0000-0000-000000000101"
SECOND_ID = "00000000-0000-0000-0000-000000000102"


def activity_published(activity_id):
    return json.dumps(
        {
            "id": activity_id,
            "organizador_id": "00000000-0000-0000-0000-000000000002",
            "titulo": "Taller de escalada",
            "aforo": 30,
            "inicio": "2027-02-10T17:00:00Z",
            "apertura_inscripcion": "2027-02-01T09:00:00Z",
            "cierre_inscripcion": "2027-02-09T22:59:00Z",
        }
    )


def free_places(database_url, activity_id):
    with psycopg.connect(database_url) as connection:
        row = connection.execute(
            "SELECT plazas_libres FROM cupos WHERE actividad_id = %s",
            [activity_id],
        ).fetchone()
    return row and row[0]


def wait_for_quota(database_url, activity_id):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        places = free_places(database_url, activity_id)
        if places is not None:
            return places
        time.sleep(0.05)
    raise AssertionError("The quota was not created")


def test_an_event_sent_while_it_was_stopped_creates_the_quota(
    bookings_database, send_event
):
    send_event(activity_published(FIRST_ID))

    with TestClient(app):
        assert wait_for_quota(bookings_database, FIRST_ID) == 30


def test_a_repeated_event_does_not_reset_the_places(
    bookings_database, send_event
):
    with TestClient(app):
        send_event(activity_published(FIRST_ID))
        wait_for_quota(bookings_database, FIRST_ID)
        with psycopg.connect(bookings_database) as connection:
            connection.execute("UPDATE cupos SET plazas_libres = 12")

        send_event(activity_published(FIRST_ID))
        # Events are handled in order, so this one marks the end
        send_event(activity_published(SECOND_ID))
        wait_for_quota(bookings_database, SECOND_ID)

    assert free_places(bookings_database, FIRST_ID) == 12


def test_an_invalid_event_does_not_block_the_next_one(
    bookings_database, send_event
):
    with TestClient(app):
        send_event('{"id": "not a uuid"}')
        send_event(activity_published(FIRST_ID))

        assert wait_for_quota(bookings_database, FIRST_ID) == 30
