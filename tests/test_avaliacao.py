"""Avaliação única após a finalização (EVT-18, issue #38, RF17, RN12, DP05)."""

from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from conftest import (
    ADMIN_EMAIL,
    ORGANIZER_EMAIL,
    PROVIDER_EMAIL,
    access_token,
    create_event,
)
from eventfy_api.config import Settings

PASSWORD = "SecureTestPassword123!"


@pytest.fixture(autouse=True)
def isolate_case(test_settings: Settings) -> None:
    """Recria o banco descartável antes de cada caso."""
    from conftest import reset_test_database

    reset_test_database(test_settings.url_do_banco)


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def reservation_in_status(
    client: TestClient, settings: Settings, token: str, day: int, status: str
) -> int:
    """Cria uma reserva pela API e a leva direto ao estado pedido.

    A finalização automática ainda não existe no main (PR #117); o teste
    coloca a reserva em FINALIZADA pelo banco para exercitar a avaliação.
    """
    event = create_event(client, token, f"Evento {day}", day=day)
    created = client.post(
        "/api/reservas",
        headers=auth(token),
        json={
            "id_evento": event["id_evento"],
            "id_servico": 1001,
            "data_inicio": f"2030-06-{day:02d}T18:00:00Z",
            "data_fim": f"2030-06-{day:02d}T21:00:00Z",
        },
    )
    assert created.status_code == 201, created.text
    reservation_id = created.json()["id_reserva"]
    with psycopg.connect(settings.url_do_banco) as connection:
        connection.execute(
            "UPDATE public.reserva SET status = %s WHERE id_reserva = %s",
            (status, reservation_id),
        )
    return reservation_id


def ratings_of(settings: Settings, reservation_id: int) -> list[int]:
    with psycopg.connect(settings.url_do_banco) as connection:
        rows = connection.execute(
            "SELECT nota FROM public.avaliacao WHERE id_reserva = %s",
            (reservation_id,),
        ).fetchall()
    return [row[0] for row in rows]


def rate(client: TestClient, token: str, reservation_id: int, body: dict):
    return client.post(
        f"/api/reservas/{reservation_id}/avaliacao", headers=auth(token), json=body
    )


def test_owner_rates_a_finalized_reservation_only_once(
    client: TestClient, service_availability: None, test_settings: Settings
) -> None:
    organizer = access_token(client, ORGANIZER_EMAIL)
    provider = access_token(client, PROVIDER_EMAIL)
    reservation_id = reservation_in_status(
        client, test_settings, organizer, 11, "FINALIZADA"
    )
    assert (
        client.get(
            f"/api/reservas/{reservation_id}/avaliacao", headers=auth(organizer)
        ).status_code
        == 404
    )

    first = rate(client, organizer, reservation_id, {"nota": 5})
    second = rate(client, organizer, reservation_id, {"nota": 2})

    assert first.status_code == 201, first.text
    assert first.json()["nota"] == 5
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "RESERVATION_ALREADY_RATED"
    assert ratings_of(test_settings, reservation_id) == [5]
    # As duas partes da reserva podem consultar a nota registrada.
    for token in (organizer, provider):
        shown = client.get(
            f"/api/reservas/{reservation_id}/avaliacao", headers=auth(token)
        )
        assert shown.status_code == 200
        assert shown.json()["nota"] == 5


@pytest.mark.parametrize("nota", [1, 5])
def test_rating_accepts_the_limits_of_the_scale(
    client: TestClient, service_availability: None, test_settings: Settings, nota: int
) -> None:
    organizer = access_token(client, ORGANIZER_EMAIL)
    reservation_id = reservation_in_status(
        client, test_settings, organizer, 12, "FINALIZADA"
    )

    response = rate(client, organizer, reservation_id, {"nota": nota})

    assert response.status_code == 201, response.text
    assert ratings_of(test_settings, reservation_id) == [nota]


@pytest.mark.parametrize(
    "body",
    [
        {"nota": 0},
        {"nota": 6},
        {"nota": -1},
        {"nota": 4.5},
        {"nota": 4.0},
        {"nota": "5"},
        {"nota": True},
        {"nota": None},
        {},
        {"nota": 4, "comentario": "Ótimo serviço."},
    ],
    ids=[
        "zero",
        "seis",
        "negativa",
        "fracao",
        "decimal",
        "texto",
        "booleano",
        "nula",
        "ausente",
        "comentario",
    ],
)
def test_invalid_rating_is_rejected_and_not_saved(
    client: TestClient, service_availability: None, test_settings: Settings, body: dict
) -> None:
    organizer = access_token(client, ORGANIZER_EMAIL)
    reservation_id = reservation_in_status(
        client, test_settings, organizer, 13, "FINALIZADA"
    )

    response = rate(client, organizer, reservation_id, body)

    assert response.status_code == 422, response.text
    assert ratings_of(test_settings, reservation_id) == []


@pytest.mark.parametrize(
    "status", ["SOLICITADA", "APROVADA", "CONFIRMADA", "CANCELADA"]
)
def test_only_finalized_reservations_can_be_rated(
    client: TestClient, service_availability: None, test_settings: Settings, status: str
) -> None:
    organizer = access_token(client, ORGANIZER_EMAIL)
    reservation_id = reservation_in_status(client, test_settings, organizer, 14, status)

    response = rate(client, organizer, reservation_id, {"nota": 4})

    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "RESERVATION_NOT_FINALIZED"
    assert ratings_of(test_settings, reservation_id) == []


def test_only_the_owner_organizer_can_rate(
    client: TestClient, service_availability: None, test_settings: Settings
) -> None:
    organizer = access_token(client, ORGANIZER_EMAIL)
    reservation_id = reservation_in_status(
        client, test_settings, organizer, 15, "FINALIZADA"
    )
    email = f"organizador.{uuid4().hex}@example.test"
    registered = client.post(
        "/api/auth/register",
        json={
            "nome": "Outro Organizador",
            "email": email,
            "senha": PASSWORD,
            "tipo_usuario": "ORGANIZADOR",
        },
    )
    assert registered.status_code == 201, registered.text
    other_organizer = client.post(
        "/api/auth/login", json={"email": email, "senha": PASSWORD}
    ).json()["access_token"]

    for token in (
        access_token(client, PROVIDER_EMAIL),
        access_token(client, ADMIN_EMAIL),
        other_organizer,
    ):
        denied = rate(client, token, reservation_id, {"nota": 1})
        assert denied.status_code == 403, denied.text
    assert (
        client.post(
            f"/api/reservas/{reservation_id}/avaliacao", json={"nota": 1}
        ).status_code
        == 401
    )
    assert ratings_of(test_settings, reservation_id) == []
    assert (
        client.get(
            f"/api/reservas/{reservation_id}/avaliacao", headers=auth(other_organizer)
        ).status_code
        == 403
    )
