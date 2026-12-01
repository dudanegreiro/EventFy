"""Concorrência na agenda do serviço (caso TC-AGD-04 de TESTES.md, issue #29).

Regra verificada (RNF-02, RN08): duas solicitações simultâneas ao mesmo serviço, no
mesmo período livre, criam exatamente uma reserva; a outra recebe HTTP 409.
"""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import psycopg
from fastapi.testclient import TestClient

from conftest import ORGANIZER_EMAIL, access_token, create_event
from eventfy_api.config import Settings

SERVICE_ID = 1001
ACTIVE_STATUSES = ("SOLICITADA", "EM_ANALISE", "APROVADA", "CONFIRMADA")


def request_reservation(
    client: TestClient,
    token: str,
    event_id: int,
    start: str,
    end: str,
):
    return client.post(
        "/api/reservas",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "id_evento": event_id,
            "id_servico": SERVICE_ID,
            "data_inicio": start,
            "data_fim": end,
        },
    )


def request_at_the_same_time(
    client: TestClient,
    token: str,
    requests: list[tuple[int, str, str]],
):
    """Dispara todas as solicitações juntas, liberadas por uma barreira."""
    barrier = Barrier(len(requests))

    def send(item: tuple[int, str, str]):
        barrier.wait()
        return request_reservation(client, token, *item)

    with ThreadPoolExecutor(max_workers=len(requests)) as executor:
        return list(executor.map(send, requests))


def count_active_reservations(settings: Settings, start: str) -> int:
    with psycopg.connect(settings.url_do_banco) as connection:
        return connection.execute(
            """
            SELECT count(*)
            FROM public.reserva
            WHERE id_servico = %s
              AND ativo
              AND status = ANY(%s)
              AND data_inicio = %s::timestamptz
            """,
            (SERVICE_ID, list(ACTIVE_STATUSES), start),
        ).fetchone()[0]


def test_two_simultaneous_requests_for_the_same_free_period_create_one_reservation(
    client: TestClient,
    service_availability: None,
    test_settings: Settings,
) -> None:
    # Preparar: dois eventos do mesmo organizador, no mesmo dia, pedindo o mesmo período.
    token = access_token(client, ORGANIZER_EMAIL)
    first = create_event(client, token, "Concorrência A", day=27)
    second = create_event(client, token, "Concorrência B", day=27)
    start, end = "2030-06-27T18:00:00Z", "2030-06-27T21:00:00Z"

    # Agir: as duas solicitações chegam ao mesmo tempo.
    responses = request_at_the_same_time(
        client,
        token,
        [(first["id_evento"], start, end), (second["id_evento"], start, end)],
    )

    # Conferir: uma criada, uma recusada por conflito, nenhum erro do servidor.
    statuses = sorted(response.status_code for response in responses)
    assert statuses == [201, 409], [response.text for response in responses]
    refused = next(response for response in responses if response.status_code == 409)
    assert refused.json()["error"]["code"] == "SCHEDULE_CONFLICT"
    assert count_active_reservations(test_settings, start) == 1


def test_six_simultaneous_requests_for_the_same_free_period_create_one_reservation(
    client: TestClient,
    service_availability: None,
    test_settings: Settings,
) -> None:
    token = access_token(client, ORGANIZER_EMAIL)
    events = [create_event(client, token, f"Disputa {n}", day=28) for n in range(6)]
    start, end = "2030-06-28T18:00:00Z", "2030-06-28T21:00:00Z"

    responses = request_at_the_same_time(
        client,
        token,
        [(event["id_evento"], start, end) for event in events],
    )

    statuses = [response.status_code for response in responses]
    assert statuses.count(201) == 1, [response.text for response in responses]
    assert statuses.count(409) == 5
    assert all(
        response.json()["error"]["code"] == "SCHEDULE_CONFLICT"
        for response in responses
        if response.status_code == 409
    )
    assert count_active_reservations(test_settings, start) == 1


def test_simultaneous_requests_for_adjacent_periods_are_both_created(
    client: TestClient,
    service_availability: None,
    test_settings: Settings,
) -> None:
    # O intervalo é semiaberto: um período que começa quando o outro termina não conflita.
    token = access_token(client, ORGANIZER_EMAIL)
    first = create_event(client, token, "Período 1", day=29)
    second = create_event(client, token, "Período 2", day=29)

    responses = request_at_the_same_time(
        client,
        token,
        [
            (first["id_evento"], "2030-06-29T17:00:00Z", "2030-06-29T19:00:00Z"),
            (second["id_evento"], "2030-06-29T19:00:00Z", "2030-06-29T21:00:00Z"),
        ],
    )

    assert [response.status_code for response in responses] == [201, 201], [
        response.text for response in responses
    ]
    assert count_active_reservations(test_settings, "2030-06-29T17:00:00Z") == 1
    assert count_active_reservations(test_settings, "2030-06-29T19:00:00Z") == 1
