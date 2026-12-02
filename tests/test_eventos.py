"""Gerenciamento de eventos: periodo, titularidade e evento desativado (EVT-14, #34)."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from conftest import ORGANIZER_EMAIL, access_token, create_event
from eventfy_api.config import Settings

PASSWORD = "SecureTestPassword123!"


@pytest.fixture(autouse=True)
def isolate_case(test_settings: Settings) -> None:
    """Recria o banco descartavel antes de cada caso."""
    from conftest import reset_test_database

    reset_test_database(test_settings.url_do_banco)


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def other_organizer(client: TestClient) -> str:
    email = f"organizador.{uuid4().hex}@example.test"
    created = client.post(
        "/api/auth/register",
        json={
            "nome": "Outro Organizador",
            "email": email,
            "senha": PASSWORD,
            "tipo_usuario": "ORGANIZADOR",
        },
    )
    assert created.status_code == 201, created.text
    login = client.post("/api/auth/login", json={"email": email, "senha": PASSWORD})
    return login.json()["access_token"]


def test_event_cannot_end_before_it_starts(client: TestClient) -> None:
    token = access_token(client, ORGANIZER_EMAIL)

    created = client.post(
        "/api/eventos",
        headers=auth(token),
        json={
            "nome": "Periodo invertido",
            "data_inicio": "2032-02-10T20:00:00Z",
            "data_fim": "2032-02-10T19:59:00Z",
            "local": "Palmas - TO",
        },
    )
    event = create_event(client, token, "Evento valido", day=20)
    edited = client.patch(
        f"/api/eventos/{event['id_evento']}",
        headers=auth(token),
        json={"data_fim": "2030-06-20T16:00:00Z"},
    )

    assert created.status_code == 422, created.text
    assert edited.status_code == 422, edited.text
    assert edited.json()["error"]["code"] == "INVALID_EVENT_PERIOD"


def test_only_the_owner_can_edit_or_deactivate_an_event(client: TestClient) -> None:
    owner = access_token(client, ORGANIZER_EMAIL)
    event = create_event(client, owner, "Evento do titular", day=21)
    intruder = other_organizer(client)

    edited = client.patch(
        f"/api/eventos/{event['id_evento']}",
        headers=auth(intruder),
        json={"nome": "Nome trocado"},
    )
    removed = client.delete(
        f"/api/eventos/{event['id_evento']}", headers=auth(intruder)
    )

    assert edited.status_code == 403
    assert removed.status_code == 403
    still_there = client.get("/api/eventos", headers=auth(owner)).json()
    assert any(
        item["id_evento"] == event["id_evento"] and item["nome"] == "Evento do titular"
        for item in still_there
    )


def test_deactivated_event_cannot_be_edited_or_receive_reservations(
    client: TestClient, service_availability: None
) -> None:
    token = access_token(client, ORGANIZER_EMAIL)
    event = create_event(client, token, "Evento a desativar", day=22)

    removed = client.delete(f"/api/eventos/{event['id_evento']}", headers=auth(token))
    edited = client.patch(
        f"/api/eventos/{event['id_evento']}",
        headers=auth(token),
        json={"nome": "Depois de desativado"},
    )
    reserved = client.post(
        "/api/reservas",
        headers=auth(token),
        json={
            "id_evento": event["id_evento"],
            "id_servico": 1001,
            "data_inicio": "2030-06-22T18:00:00Z",
            "data_fim": "2030-06-22T20:00:00Z",
        },
    )

    assert removed.status_code == 204, removed.text
    assert edited.status_code == 409
    assert edited.json()["error"]["code"] == "EVENT_INACTIVE"
    assert reserved.status_code == 404
