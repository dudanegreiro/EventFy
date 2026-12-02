"""Fila e detalhe das solicitações do prestador (EVT-15, issue #35, RF11)."""

from datetime import UTC, datetime
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from conftest import ORGANIZER_EMAIL, PROVIDER_EMAIL, access_token, create_event
from eventfy_api.config import Settings
from eventfy_api.main import app

PASSWORD = "SecureTestPassword123!"


@pytest.fixture(autouse=True)
def isolate_case(test_settings: Settings) -> None:
    """Recria o banco descartável antes de cada caso."""
    from conftest import reset_test_database

    reset_test_database(test_settings.url_do_banco)


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def register_provider(client: TestClient) -> str:
    email = f"prestador.{uuid4().hex}@example.test"
    created = client.post(
        "/api/auth/register",
        json={
            "nome": "Outro Prestador",
            "email": email,
            "senha": PASSWORD,
            "tipo_usuario": "PRESTADOR",
        },
    )
    assert created.status_code == 201, created.text
    login = client.post("/api/auth/login", json={"email": email, "senha": PASSWORD})
    assert login.status_code == 200, login.text
    return login.json()["access_token"]


def create_open_service(client: TestClient, token: str) -> int:
    service = client.post(
        "/api/servicos",
        headers=auth(token),
        json={
            "nome": "Som e Luz",
            "categoria": "Som",
            "descricao": "Serviço de outro prestador.",
            "preco": "800.00",
            "localizacao": "Palmas - TO",
        },
    )
    assert service.status_code == 201, service.text
    service_id = service.json()["id_servico"]
    period = client.post(
        f"/api/servicos/{service_id}/disponibilidades",
        headers=auth(token),
        json={
            "data_inicio": "2030-01-01T00:00:00Z",
            "data_fim": "2031-01-01T00:00:00Z",
            "tipo": "DISPONIVEL",
        },
    )
    assert period.status_code == 201, period.text
    return service_id


def request_reservation(
    client: TestClient, token: str, event_id: int, service_id: int, day: int
) -> dict:
    response = client.post(
        "/api/reservas",
        headers=auth(token),
        json={
            "id_evento": event_id,
            "id_servico": service_id,
            "data_inicio": f"2030-06-{day:02d}T18:00:00Z",
            "data_fim": f"2030-06-{day:02d}T21:00:00Z",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def organizer_name(settings: Settings) -> str:
    with psycopg.connect(settings.url_do_banco) as connection:
        return connection.execute(
            "SELECT nome FROM public.usuario WHERE email = %s", (ORGANIZER_EMAIL,)
        ).fetchone()[0]


def test_provider_queue_lists_only_requests_for_own_services(
    client: TestClient, service_availability: None
) -> None:
    organizer = access_token(client, ORGANIZER_EMAIL)
    provider = access_token(client, PROVIDER_EMAIL)
    other_provider = register_provider(client)
    other_service = create_open_service(client, other_provider)

    own = request_reservation(
        client,
        organizer,
        create_event(client, organizer, "Festa", day=11)["id_evento"],
        1001,
        11,
    )
    foreign = request_reservation(
        client,
        organizer,
        create_event(client, organizer, "Feira", day=12)["id_evento"],
        other_service,
        12,
    )

    provider_queue = client.get("/api/reservas", headers=auth(provider))
    other_queue = client.get("/api/reservas", headers=auth(other_provider))

    # O prestador demo já tem reservas do seed no serviço 1001.
    assert provider_queue.status_code == 200
    provider_ids = {item["id_reserva"] for item in provider_queue.json()}
    assert own["id_reserva"] in provider_ids
    assert foreign["id_reserva"] not in provider_ids
    assert all(item["id_servico"] == 1001 for item in provider_queue.json())
    assert [item["id_reserva"] for item in other_queue.json()] == [
        foreign["id_reserva"]
    ]


def test_provider_queue_filters_by_status(
    client: TestClient, service_availability: None
) -> None:
    organizer = access_token(client, ORGANIZER_EMAIL)
    provider = access_token(client, PROVIDER_EMAIL)
    waiting = request_reservation(
        client,
        organizer,
        create_event(client, organizer, "Aniversário", day=13)["id_evento"],
        1001,
        13,
    )
    analysed = request_reservation(
        client,
        organizer,
        create_event(client, organizer, "Casamento", day=14)["id_evento"],
        1001,
        14,
    )
    started = client.post(
        f"/api/reservas/{analysed['id_reserva']}/analise", headers=auth(provider)
    )
    assert started.status_code == 200, started.text

    created = {waiting["id_reserva"], analysed["id_reserva"]}

    def ids(status: str) -> set[int]:
        response = client.get(
            "/api/reservas", headers=auth(provider), params={"status": status}
        )
        assert response.status_code == 200, response.text
        assert all(item["status"] == status for item in response.json())
        return {item["id_reserva"] for item in response.json()} & created

    assert ids("SOLICITADA") == {waiting["id_reserva"]}
    assert ids("EM_ANALISE") == {analysed["id_reserva"]}
    assert ids("CONFIRMADA") == set()
    everything = {
        item["id_reserva"]
        for item in client.get("/api/reservas", headers=auth(provider)).json()
    }
    assert created <= everything
    assert (
        client.get(
            "/api/reservas", headers=auth(provider), params={"status": "PENDENTE"}
        ).status_code
        == 422
    )


def test_provider_detail_shows_event_period_status_and_requester(
    client: TestClient, service_availability: None, test_settings: Settings
) -> None:
    organizer = access_token(client, ORGANIZER_EMAIL)
    provider = access_token(client, PROVIDER_EMAIL)
    reservation = request_reservation(
        client,
        organizer,
        create_event(client, organizer, "Formatura", day=15)["id_evento"],
        1001,
        15,
    )

    detail = client.get(
        f"/api/reservas/{reservation['id_reserva']}", headers=auth(provider)
    )

    assert detail.status_code == 200, detail.text
    body = detail.json()
    assert body["nome_evento"] == "Formatura"
    assert datetime.fromisoformat(body["data_inicio"]) == datetime(
        2030, 6, 15, 18, tzinfo=UTC
    )
    assert datetime.fromisoformat(body["data_fim"]) == datetime(
        2030, 6, 15, 21, tzinfo=UTC
    )
    assert body["status"] == "SOLICITADA"
    assert body["nome_solicitante"] == organizer_name(test_settings)
    assert "email" not in body
    queue_item = next(
        item
        for item in client.get("/api/reservas", headers=auth(provider)).json()
        if item["id_reserva"] == reservation["id_reserva"]
    )
    assert queue_item["nome_evento"] == "Formatura"
    assert queue_item["nome_solicitante"] == body["nome_solicitante"]


def test_other_provider_cannot_open_detail_or_history(
    client: TestClient, service_availability: None
) -> None:
    organizer = access_token(client, ORGANIZER_EMAIL)
    other_provider = register_provider(client)
    reservation = request_reservation(
        client,
        organizer,
        create_event(client, organizer, "Congresso", day=16)["id_evento"],
        1001,
        16,
    )

    for path in (
        f"/api/reservas/{reservation['id_reserva']}",
        f"/api/reservas/{reservation['id_reserva']}/historico",
    ):
        denied = client.get(path, headers=auth(other_provider))
        assert denied.status_code == 403, path
        assert denied.json()["error"]["code"] == "FORBIDDEN"
    assert (
        client.post(
            f"/api/reservas/{reservation['id_reserva']}/analise",
            headers=auth(other_provider),
        ).status_code
        == 403
    )


def test_provider_queue_persists_after_reload(
    client: TestClient, service_availability: None, test_settings: Settings
) -> None:
    organizer = access_token(client, ORGANIZER_EMAIL)
    provider = access_token(client, PROVIDER_EMAIL)
    reservation = request_reservation(
        client,
        organizer,
        create_event(client, organizer, "Show", day=17)["id_evento"],
        1001,
        17,
    )
    client.post(
        f"/api/reservas/{reservation['id_reserva']}/analise", headers=auth(provider)
    )

    # Recarregar: nova conexão HTTP e nova sessão, lendo de novo do banco.
    with TestClient(app) as reloaded:
        new_token = access_token(reloaded, PROVIDER_EMAIL)
        queue = reloaded.get("/api/reservas", headers=auth(new_token)).json()

    assert (reservation["id_reserva"], "EM_ANALISE") in [
        (item["id_reserva"], item["status"]) for item in queue
    ]
