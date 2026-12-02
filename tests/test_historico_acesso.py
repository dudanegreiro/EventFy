"""Acesso e imutabilidade do histórico da reserva (issues #29 e #37).

Casos de TESTES.md: TC-AUZ-04 (histórico de reserva alheia devolve 403) e
TC-AUD-02 (UPDATE no histórico é rejeitado pelo banco). Também confere a
ordem cronológica e os campos de cada registro (RF16, RF18, RN07, RNF-05).

A reserva 1001 do seed pertence ao organizador de demonstração e a um
serviço do prestador de demonstração.
"""

from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from conftest import (
    ADMIN_EMAIL,
    ORGANIZER_EMAIL,
    PROVIDER_EMAIL,
    access_token,
    reset_test_database,
)
from eventfy_api.config import Settings

RESERVATION_ID = 1001
HISTORY_URL = f"/api/reservas/{RESERVATION_ID}/historico"
PASSWORD = "SecureTestPassword123!"


@pytest.fixture(autouse=True)
def isolate_case(test_settings: Settings) -> None:
    """Recria o banco descartável antes de cada caso, porque um deles grava."""
    reset_test_database(test_settings.url_do_banco)


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def new_user_token(client: TestClient, role: str) -> str:
    email = f"{role.lower()}.{uuid4().hex}@example.test"
    created = client.post(
        "/api/auth/register",
        json={
            "nome": f"Outro {role.title()}",
            "email": email,
            "senha": PASSWORD,
            "tipo_usuario": role,
        },
    )
    assert created.status_code == 201, created.text
    login = client.post("/api/auth/login", json={"email": email, "senha": PASSWORD})
    assert login.status_code == 200, login.text
    return login.json()["access_token"]


@pytest.mark.parametrize("role", ["ORGANIZADOR", "PRESTADOR"])
def test_history_of_someone_elses_reservation_is_forbidden(
    client: TestClient, role: str
) -> None:
    response = client.get(HISTORY_URL, headers=auth(new_user_token(client, role)))

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert "status_novo" not in response.text


def test_admin_cannot_read_the_history_of_other_users_reservation(
    client: TestClient,
) -> None:
    response = client.get(HISTORY_URL, headers=auth(access_token(client, ADMIN_EMAIL)))

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.parametrize("email", [ORGANIZER_EMAIL, PROVIDER_EMAIL])
def test_owner_and_provider_read_history_in_chronological_order(
    client: TestClient, test_settings: Settings, email: str
) -> None:
    # Registro com id maior e horário anterior: a ordem tem de seguir o horário.
    with psycopg.connect(test_settings.url_do_banco) as connection:
        connection.execute(
            """
            INSERT INTO public.historico_reserva (
                id_reserva, id_usuario, status_anterior, status_novo,
                data_hora, observacao
            ) VALUES (%s, 1001, NULL, 'SOLICITADA',
                      '2027-06-01 09:30:00-03', 'Registro fora de ordem.')
            """,
            (RESERVATION_ID,),
        )

    response = client.get(HISTORY_URL, headers=auth(access_token(client, email)))

    assert response.status_code == 200
    entries = response.json()
    times = [entry["data_hora"] for entry in entries]
    assert times == sorted(times)
    assert entries[0]["observacao"] == "Registro fora de ordem."
    for entry in entries:
        assert entry["status_novo"]
        assert entry["data_hora"]
        assert entry["autor_nome"]
    assert [entry["status_novo"] for entry in entries[1:]] == [
        "SOLICITADA",
        "EM_ANALISE",
        "APROVADA",
    ]


def test_history_cannot_be_updated_in_the_database(test_settings: Settings) -> None:
    with pytest.raises(psycopg.errors.IntegrityConstraintViolation):
        with psycopg.connect(test_settings.url_do_banco) as connection:
            connection.execute(
                "UPDATE public.historico_reserva SET status_novo = 'CONFIRMADA' "
                "WHERE id_reserva = %s",
                (RESERVATION_ID,),
            )

    with psycopg.connect(test_settings.url_do_banco) as connection:
        statuses = connection.execute(
            "SELECT status_novo FROM public.historico_reserva "
            "WHERE id_reserva = %s ORDER BY data_hora, id_historico",
            (RESERVATION_ID,),
        ).fetchall()
    assert [row[0] for row in statuses] == ["SOLICITADA", "EM_ANALISE", "APROVADA"]


@pytest.mark.parametrize("method", ["put", "patch", "delete"])
def test_api_has_no_route_to_change_or_remove_history(
    client: TestClient, method: str
) -> None:
    token = access_token(client, ORGANIZER_EMAIL)

    response = getattr(client, method)(HISTORY_URL, headers=auth(token))

    assert response.status_code == 405
