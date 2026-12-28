import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.main import app, settings

ORGANIZER_ID = "00000000-0000-0000-0000-000000000002"
OTHER_ORGANIZER_ID = "00000000-0000-0000-0000-000000000003"
PARTICIPANT_ID = "00000000-0000-0000-0000-000000000004"
UNKNOWN_ID = "00000000-0000-0000-0000-000000000009"
URL = "/api/v1/actividades"


def new_activity(**changes):
    # Relative to today, because the start has to be in the future
    start = datetime.now(UTC) + timedelta(days=30)
    activity = {
        "titulo": "Taller de escalada",
        "descripcion": "Iniciación en rocódromo",
        "categoria": "deporte",
        "lugar": "Pabellón deportivo",
        "inicio": start.isoformat(),
        "fin": (start + timedelta(hours=2)).isoformat(),
        "aforo": 30,
        "apertura_inscripcion": (start - timedelta(days=10)).isoformat(),
        "cierre_inscripcion": (start - timedelta(days=1)).isoformat(),
    }
    return activity | changes


def saved_activities(database_url):
    with psycopg.connect(database_url) as connection:
        return connection.execute(
            "SELECT id::text, organizador_id::text, titulo, estado"
            " FROM actividades"
        ).fetchall()


def test_an_organizer_creates_a_draft(client, catalog_database):
    response = client.post(
        URL, json=new_activity(), headers={"X-Usuario-Id": ORGANIZER_ID}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["estado"] == "BORRADOR"
    assert body["organizador_id"] == ORGANIZER_ID
    assert body["aforo"] == 30
    assert saved_activities(catalog_database) == [
        (body["id"], ORGANIZER_ID, "Taller de escalada", "BORRADOR")
    ]


@pytest.mark.parametrize(
    "headers, status, code",
    [
        ({}, 401, "USUARIO_NO_IDENTIFICADO"),
        ({"X-Usuario-Id": "ana"}, 401, "USUARIO_NO_IDENTIFICADO"),
        ({"X-Usuario-Id": UNKNOWN_ID}, 401, "USUARIO_NO_IDENTIFICADO"),
        ({"X-Usuario-Id": PARTICIPANT_ID}, 403, "SIN_PERMISO"),
    ],
)
def test_only_organizers_can_create(
    client, catalog_database, headers, status, code
):
    response = client.post(URL, json=new_activity(), headers=headers)

    assert response.status_code == status
    assert response.json()["error"]["codigo"] == code
    assert saved_activities(catalog_database) == []


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"titulo": "   "}, "titulo: no puede estar vacío"),
        ({"titulo": "Taller\x00"}, "titulo: no es válido"),
        ({"aforo": 0}, "aforo: debe ser mayor que 0"),
        (
            {"aforo": 2_147_483_648},
            "aforo: no puede ser mayor que 2147483647",
        ),
        (
            {"inicio": "2100-02-10T18:00:00"},
            "inicio: debe incluir la zona horaria",
        ),
        (
            {"inicio": "2020-02-10T18:00:00+01:00"},
            "inicio: debe estar en el futuro",
        ),
    ],
)
def test_explains_what_is_wrong(client, catalog_database, changes, message):
    response = client.post(
        URL,
        json=new_activity(**changes),
        headers={"X-Usuario-Id": ORGANIZER_ID},
    )

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["codigo"] == "DATOS_NO_VALIDOS"
    assert message in error["mensaje"]
    assert saved_activities(catalog_database) == []


def test_is_503_when_there_is_no_database(monkeypatch):
    # Nothing listens on port 1, so the connection is refused
    monkeypatch.setattr(
        settings, "database_url", "postgresql://user:pass@localhost:1/catalogo"
    )

    with TestClient(app) as client:
        response = client.post(
            URL, json=new_activity(), headers={"X-Usuario-Id": ORGANIZER_ID}
        )

    assert response.status_code == 503
    assert response.json()["error"]["codigo"] == "BD_NO_DISPONIBLE"


def test_an_unknown_route_uses_the_common_error_format(client):
    response = client.get("/api/v1/actividades/7/otra")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "codigo": "RUTA_NO_ENCONTRADA",
            "mensaje": "La ruta no existe",
        }
    }


def create_draft(client):
    response = client.post(
        URL, json=new_activity(), headers={"X-Usuario-Id": ORGANIZER_ID}
    )
    return response.json()


def publish(client, activity_id, user_id=ORGANIZER_ID):
    return client.post(
        f"{URL}/{activity_id}/publicar", headers={"X-Usuario-Id": user_id}
    )


def status_of(database_url, activity_id):
    with psycopg.connect(database_url) as connection:
        return connection.execute(
            "SELECT estado FROM actividades WHERE id = %s", [activity_id]
        ).fetchone()[0]


def test_publishing_sends_the_event(client, catalog_database, event_queue):
    draft = create_draft(client)

    response = publish(client, draft["id"])

    assert response.status_code == 200
    assert response.json() == draft | {"estado": "PUBLICADA"}
    assert status_of(catalog_database, draft["id"]) == "PUBLICADA"
    [event] = event_queue()
    assert json.loads(event) == {
        "id": draft["id"],
        "organizador_id": ORGANIZER_ID,
        "titulo": "Taller de escalada",
        "aforo": 30,
        "inicio": draft["inicio"],
        "apertura_inscripcion": draft["apertura_inscripcion"],
        "cierre_inscripcion": draft["cierre_inscripcion"],
    }


def test_only_its_organizer_can_publish(client, catalog_database, event_queue):
    draft = create_draft(client)

    response = publish(client, draft["id"], user_id=OTHER_ORGANIZER_ID)

    assert response.status_code == 403
    assert status_of(catalog_database, draft["id"]) == "BORRADOR"
    assert event_queue() == []


def test_an_unknown_activity_is_404(client):
    response = publish(client, UNKNOWN_ID)

    assert response.status_code == 404
    assert response.json()["error"]["codigo"] == "ACTIVIDAD_NO_ENCONTRADA"


def test_two_requests_at_once_publish_only_once(client, event_queue):
    draft = create_draft(client)

    with ThreadPoolExecutor() as executor:
        responses = executor.map(
            lambda _: publish(client, draft["id"]), range(2)
        )

    assert sorted(r.status_code for r in responses) == [200, 409]
    assert len(event_queue()) == 1


def test_stays_a_draft_when_nobody_can_receive_the_event(
    client, catalog_database, no_queues
):
    draft = create_draft(client)

    response = publish(client, draft["id"])

    assert response.status_code == 503
    assert response.json()["error"]["codigo"] == "EVENTOS_NO_DISPONIBLES"
    assert status_of(catalog_database, draft["id"]) == "BORRADOR"


def test_stays_a_draft_when_rabbitmq_is_down(client, catalog_database):
    draft = create_draft(client)
    # Nothing listens on port 1, so the connection is refused
    app.state.rabbitmq_url = "amqp://user:pass@localhost:1/"

    response = publish(client, draft["id"])

    assert response.status_code == 503
    assert status_of(catalog_database, draft["id"]) == "BORRADOR"


def save_activity(database_url, title, start, category="deporte", **changes):
    activity = new_activity(titulo=title, categoria=category)
    activity |= {
        "organizador_id": ORGANIZER_ID,
        "inicio": start,
        "fin": "2030-12-31T00:00:00Z",
        "apertura_inscripcion": "2029-01-01T00:00:00Z",
        "cierre_inscripcion": "2029-02-01T00:00:00Z",
        "estado": "PUBLICADA",
    }
    activity |= changes
    columns = ", ".join(activity)
    values = ", ".join(f"%({column})s" for column in activity)
    with psycopg.connect(database_url) as connection:
        return connection.execute(
            f"INSERT INTO actividades ({columns}) VALUES ({values})"
            " RETURNING id::text",
            activity,
        ).fetchone()[0]


def titles(response):
    assert response.status_code == 200
    return [activity["titulo"] for activity in response.json()]


def test_lists_only_published_activities_by_date(client, catalog_database):
    save_activity(catalog_database, "Segunda", "2030-03-02T10:00:00Z")
    save_activity(catalog_database, "Primera", "2030-03-01T10:00:00Z")
    for status in ("BORRADOR", "CANCELADA"):
        save_activity(
            catalog_database, status, "2030-03-01T10:00:00Z", estado=status
        )

    assert titles(client.get(URL)) == ["Primera", "Segunda"]


@pytest.mark.parametrize(
    "filters, expected",
    [
        ({"categoria": "cultura"}, ["B"]),
        ({"desde": "2030-03-02T10:00:00Z"}, ["B", "C"]),
        ({"hasta": "2030-03-02T10:00:00Z"}, ["A", "B"]),
        (
            {
                "categoria": "deporte",
                "desde": "2030-03-02T00:00:00Z",
                "hasta": "2030-03-04T00:00:00Z",
            },
            ["C"],
        ),
        ({"categoria": "otra"}, []),
    ],
)
def test_filters_the_list(client, catalog_database, filters, expected):
    save_activity(catalog_database, "A", "2030-03-01T10:00:00Z")
    save_activity(catalog_database, "B", "2030-03-02T10:00:00Z", "cultura")
    save_activity(catalog_database, "C", "2030-03-03T10:00:00Z")

    assert titles(client.get(URL, params=filters)) == expected


def test_a_wrong_date_filter_names_the_field(client):
    response = client.get(URL, params={"desde": "ayer"})

    assert response.status_code == 422
    assert response.json()["error"]["mensaje"] == "desde: no es válido"


def test_shows_a_published_activity(client, catalog_database):
    activity_id = save_activity(
        catalog_database, "Taller", "2030-03-01T10:00:00Z"
    )

    response = client.get(f"{URL}/{activity_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == activity_id
    assert body["descripcion"] == "Iniciación en rocódromo"
    assert body["apertura_inscripcion"] == "2029-01-01T00:00:00Z"
    assert body["cierre_inscripcion"] == "2029-02-01T00:00:00Z"


@pytest.mark.parametrize("status", ["BORRADOR", "CANCELADA"])
def test_hides_activities_that_are_not_published(
    client, catalog_database, status
):
    activity_id = save_activity(
        catalog_database, "Oculta", "2030-03-01T10:00:00Z", estado=status
    )

    response = client.get(f"{URL}/{activity_id}")

    assert response.status_code == 404
    assert response.json()["error"]["codigo"] == "ACTIVIDAD_NO_ENCONTRADA"


def test_an_organizer_sees_only_their_activities_with_drafts(
    client, catalog_database
):
    for organizer, title in [
        (ORGANIZER_ID, "Borrador"),
        (ORGANIZER_ID, "Publicada"),
        (OTHER_ORGANIZER_ID, "Ajena"),
    ]:
        client.post(
            URL,
            json=new_activity(titulo=title),
            headers={"X-Usuario-Id": organizer},
        )
    with psycopg.connect(catalog_database) as connection:
        connection.execute(
            "UPDATE actividades SET estado = 'PUBLICADA'"
            " WHERE titulo = 'Publicada'"
        )

    response = client.get(
        "/api/v1/mis-actividades", headers={"X-Usuario-Id": ORGANIZER_ID}
    )

    assert response.status_code == 200
    assert [(item["titulo"], item["estado"]) for item in response.json()] == [
        ("Borrador", "BORRADOR"),
        ("Publicada", "PUBLICADA"),
    ]


def test_a_participant_has_no_activities_of_their_own(client):
    response = client.get(
        "/api/v1/mis-actividades", headers={"X-Usuario-Id": PARTICIPANT_ID}
    )

    assert response.status_code == 403
