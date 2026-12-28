import pytest

ADMIN = {"X-Usuario-Id": "00000000-0000-0000-0000-000000000001"}
ORGANIZER = {"X-Usuario-Id": "00000000-0000-0000-0000-000000000002"}
PARTICIPANT_ID = "00000000-0000-0000-0000-000000000004"
UNKNOWN_ID = "00000000-0000-0000-0000-000000000009"


def change_role(client, user_id, role, headers=ADMIN):
    return client.patch(
        f"/api/v1/usuarios/{user_id}/rol", json={"rol": role}, headers=headers
    )


def test_logging_in_returns_the_user_and_their_role(client):
    response = client.post(
        "/api/v1/sesiones", json={"email": " participante1@example.com "}
    )

    assert response.status_code == 200
    assert response.json() == {
        "id": PARTICIPANT_ID,
        "nombre": "Participante 1",
        "email": "participante1@example.com",
        "rol": "PARTICIPANTE",
    }


def test_an_unknown_email_can_not_log_in(client):
    response = client.post(
        "/api/v1/sesiones", json={"email": "nadie@example.com"}
    )

    assert response.status_code == 401
    assert response.json()["error"]["codigo"] == "USUARIO_NO_IDENTIFICADO"


def test_an_admin_sees_every_user(client):
    response = client.get("/api/v1/usuarios", headers=ADMIN)

    assert response.status_code == 200
    assert [(item["nombre"], item["rol"]) for item in response.json()] == [
        ("Administrador", "ADMINISTRADOR"),
        ("Organizador 1", "ORGANIZADOR"),
        ("Organizador 2", "ORGANIZADOR"),
        ("Participante 1", "PARTICIPANTE"),
        ("Participante 2", "PARTICIPANTE"),
    ]


def test_a_new_organizer_can_manage_activities(client):
    response = change_role(client, PARTICIPANT_ID, "ORGANIZADOR")
    activities = client.get(
        "/api/v1/mis-actividades", headers={"X-Usuario-Id": PARTICIPANT_ID}
    )

    assert response.status_code == 200
    assert response.json()["rol"] == "ORGANIZADOR"
    assert activities.status_code == 200


def test_only_an_admin_can_manage_users(client):
    listing = client.get("/api/v1/usuarios", headers=ORGANIZER)
    change = change_role(client, PARTICIPANT_ID, "ORGANIZADOR", ORGANIZER)

    assert listing.status_code == 403
    assert change.status_code == 403


@pytest.mark.parametrize(
    "user_id, role, status, code",
    [
        (UNKNOWN_ID, "ORGANIZADOR", 404, "USUARIO_NO_ENCONTRADO"),
        (ADMIN["X-Usuario-Id"], "PARTICIPANTE", 409, "ROL_NO_MODIFICABLE"),
        (PARTICIPANT_ID, "ADMINISTRADOR", 422, "DATOS_NO_VALIDOS"),
    ],
)
def test_role_changes_that_are_rejected(client, user_id, role, status, code):
    response = change_role(client, user_id, role)

    assert response.status_code == status
    assert response.json()["error"]["codigo"] == code
