import json
import time

import psycopg
from fastapi.testclient import TestClient

from app.main import app

FIRST_ID = "00000000-0000-0000-0000-000000000201"
SECOND_ID = "00000000-0000-0000-0000-000000000202"
CONFIRMED = "inscripcion.confirmada"
EXPIRED = "retencion.caducada"


def event(event_id):
    return json.dumps(
        {
            "id": event_id,
            "fecha": "2027-02-01T09:05:31Z",
            "actividad_id": "00000000-0000-0000-0000-000000000101",
            "usuario_id": "00000000-0000-0000-0000-000000000004",
            "titulo": "Vela",
        }
    )


def saved_types(database_url):
    with psycopg.connect(database_url) as connection:
        rows = connection.execute("SELECT id, tipo FROM avisos")
        return {str(event_id): event_type for event_id, event_type in rows}


def wait_for_notice(database_url, event_id):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if event_id in saved_types(database_url):
            return
        time.sleep(0.05)
    raise AssertionError("The notice was not saved")


def test_events_sent_while_it_was_stopped_are_saved(
    notices_database, send_event
):
    send_event(CONFIRMED, event(FIRST_ID))
    send_event(EXPIRED, event(SECOND_ID))

    with TestClient(app):
        wait_for_notice(notices_database, SECOND_ID)

    assert saved_types(notices_database) == {
        FIRST_ID: CONFIRMED,
        SECOND_ID: EXPIRED,
    }


def test_a_repeated_event_does_not_block_the_next_one(
    notices_database, send_event
):
    with TestClient(app):
        send_event(CONFIRMED, event(FIRST_ID))
        send_event(CONFIRMED, event(FIRST_ID))
        send_event(CONFIRMED, event(SECOND_ID))
        wait_for_notice(notices_database, SECOND_ID)

    assert len(saved_types(notices_database)) == 2


def test_an_invalid_event_does_not_block_the_next_one(
    notices_database, send_event
):
    with TestClient(app):
        send_event(CONFIRMED, '{"id": "not a uuid"}')
        send_event(CONFIRMED, event(FIRST_ID))
        wait_for_notice(notices_database, FIRST_ID)
