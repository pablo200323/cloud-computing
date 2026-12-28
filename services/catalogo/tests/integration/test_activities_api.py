from datetime import UTC, datetime, timedelta

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.main import app, settings

ORGANIZER_ID = "00000000-0000-0000-0000-000000000002"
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
