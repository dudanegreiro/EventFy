"""Acesso e escopo da moderação administrativa (issues #29 e #40).

Casos de TESTES.md: TC-AUZ-05 (quem não é administrador recebe 403) e, para a
RN13, a moderação que só retira a oferta das buscas, sem tocar nas reservas
existentes. Cobre também as listagens administrativas, a ocultação e a
restauração de publicações, as recusas da API e o histórico de moderação
(RF20, RN13, RNF-07).

O banco de demonstração tem as contas do administrador, do prestador e do
organizador, o serviço 1001 e a reserva 1001 do organizador, em `APROVADA`.
"""

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.rows import dict_row

from conftest import (
    ADMIN_EMAIL,
    ORGANIZER_EMAIL,
    PROVIDER_EMAIL,
    access_token,
    reset_test_database,
)
from eventfy_api.config import Settings

SERVICE_ID = 1001
RESERVATION_ID = 1001
REASON = "Publicacao ocultada para revisao."


@pytest.fixture(autouse=True)
def isolate_case(test_settings: Settings) -> None:
    """Recria o banco descartável antes de cada caso, porque vários gravam."""
    reset_test_database(test_settings.url_do_banco)


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def user_id(settings: Settings, email: str) -> int:
    with psycopg.connect(settings.url_do_banco, row_factory=dict_row) as connection:
        return connection.execute(
            "SELECT id_usuario FROM public.usuario WHERE email = %s", (email,)
        ).fetchone()["id_usuario"]


def moderation_rows(settings: Settings) -> int:
    with psycopg.connect(settings.url_do_banco) as connection:
        return connection.execute(
            "SELECT count(*) FROM public.historico_moderacao"
        ).fetchone()[0]


def hide(client: TestClient, admin: str, visible: bool, reason: str = REASON):
    return client.patch(
        f"/api/admin/servicos/{SERVICE_ID}/visibilidade",
        headers=auth(admin),
        json={"visivel_catalogo": visible, "motivo": reason},
    )


def admin_routes(provider_id: int) -> list[tuple[str, str, dict | None]]:
    return [
        ("get", "/api/admin/usuarios", None),
        (
            "patch",
            f"/api/admin/usuarios/{provider_id}/status",
            {"ativo": False, "motivo": "Tentativa sem permissao."},
        ),
        ("get", "/api/admin/servicos", None),
        (
            "patch",
            f"/api/admin/servicos/{SERVICE_ID}/visibilidade",
            {"visivel_catalogo": False, "motivo": "Tentativa sem permissao."},
        ),
        ("get", "/api/admin/moderacoes", None),
    ]


@pytest.mark.parametrize("email", [ORGANIZER_EMAIL, PROVIDER_EMAIL])
def test_non_administrators_get_403_on_every_admin_route(
    client: TestClient, test_settings: Settings, email: str
) -> None:
    token = access_token(client, email)
    provider_id = user_id(test_settings, PROVIDER_EMAIL)

    for method, url, body in admin_routes(provider_id):
        response = client.request(method, url, headers=auth(token), json=body)
        assert response.status_code == 403, (method, url, response.text)
        assert response.json()["error"]["code"] == "FORBIDDEN"

    # Nada foi alterado: conta ativa, publicação visível e histórico vazio.
    assert moderation_rows(test_settings) == 0
    assert client.get(f"/api/servicos/{SERVICE_ID}").status_code == 200
    assert access_token(client, PROVIDER_EMAIL)


def test_admin_routes_require_a_login(
    client: TestClient, test_settings: Settings
) -> None:
    provider_id = user_id(test_settings, PROVIDER_EMAIL)

    for method, url, body in admin_routes(provider_id):
        response = client.request(method, url, json=body)
        assert response.status_code == 401, (method, url, response.text)

    assert moderation_rows(test_settings) == 0


def test_administrator_lists_accounts_services_and_history_with_paging(
    client: TestClient,
) -> None:
    admin = access_token(client, ADMIN_EMAIL)

    users = client.get("/api/admin/usuarios", headers=auth(admin))
    services = client.get("/api/admin/servicos", headers=auth(admin))
    history = client.get("/api/admin/moderacoes", headers=auth(admin))
    first_user = client.get("/api/admin/usuarios?limit=1", headers=auth(admin))
    second_user = client.get(
        "/api/admin/usuarios?limit=1&offset=1", headers=auth(admin)
    )

    assert users.status_code == services.status_code == history.status_code == 200
    assert {user["email"] for user in users.json()} >= {
        ORGANIZER_EMAIL,
        PROVIDER_EMAIL,
        ADMIN_EMAIL,
    }
    assert all(user["ativo"] is True for user in users.json())
    seeded = next(item for item in services.json() if item["id_servico"] == SERVICE_ID)
    assert seeded["visivel_catalogo"] is True
    assert seeded["nome_prestador"]
    assert history.json() == []
    assert len(first_user.json()) == len(second_user.json()) == 1
    assert first_user.json()[0]["id_usuario"] != second_user.json()[0]["id_usuario"]


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1"])
def test_admin_listings_reject_invalid_paging(client: TestClient, query: str) -> None:
    admin = access_token(client, ADMIN_EMAIL)

    for url in ("usuarios", "servicos", "moderacoes"):
        response = client.get(f"/api/admin/{url}?{query}", headers=auth(admin))
        assert response.status_code == 422, (url, response.text)


def test_hiding_a_service_leaves_search_but_keeps_existing_reservations(
    client: TestClient,
) -> None:
    admin = access_token(client, ADMIN_EMAIL)
    organizer = access_token(client, ORGANIZER_EMAIL)
    before = client.get(f"/api/reservas/{RESERVATION_ID}", headers=auth(organizer))
    assert before.status_code == 200
    assert before.json()["status"] == "APROVADA"

    hidden = hide(client, admin, False)

    assert hidden.status_code == 200, hidden.text
    assert hidden.json()["acao"] == "SERVICO_OCULTADO"
    assert hidden.json()["id_servico_alvo"] == SERVICE_ID
    assert client.get(f"/api/servicos/{SERVICE_ID}").status_code == 404
    listed = client.get("/api/servicos").json()
    assert all(item["id_servico"] != SERVICE_ID for item in listed)
    after = client.get(f"/api/reservas/{RESERVATION_ID}", headers=auth(organizer))
    assert after.status_code == 200
    assert after.json() == before.json()

    restored = hide(client, admin, True, "Publicacao revisada e liberada.")

    assert restored.status_code == 200, restored.text
    assert restored.json()["acao"] == "SERVICO_RESTAURADO"
    assert client.get(f"/api/servicos/{SERVICE_ID}").status_code == 200
    assert any(
        item["id_servico"] == SERVICE_ID for item in client.get("/api/servicos").json()
    )


def test_administrator_cannot_operate_reservations_for_the_parties(
    client: TestClient,
) -> None:
    admin = access_token(client, ADMIN_EMAIL)

    for action in ("analise", "decisao", "confirmacao", "cancelamento"):
        response = client.post(
            f"/api/reservas/{RESERVATION_ID}/{action}",
            headers=auth(admin),
            json={"aprovada": True, "motivo": "Tentativa do administrador."},
        )
        assert response.status_code == 403, (action, response.text)


def test_visibility_route_refuses_invalid_requests_without_writing(
    client: TestClient, test_settings: Settings
) -> None:
    admin = access_token(client, ADMIN_EMAIL)

    unchanged = hide(client, admin, True)
    unknown = client.patch(
        "/api/admin/servicos/999999/visibilidade",
        headers=auth(admin),
        json={"visivel_catalogo": False, "motivo": REASON},
    )
    wrong_field = client.patch(
        f"/api/admin/servicos/{SERVICE_ID}/visibilidade",
        headers=auth(admin),
        json={"ativo": False, "motivo": REASON},
    )
    short_reason = hide(client, admin, False, "curto")

    assert unchanged.status_code == 409
    assert unchanged.json()["error"]["code"] == "SERVICE_VISIBILITY_UNCHANGED"
    assert unknown.status_code == 404
    assert unknown.json()["error"]["code"] == "SERVICE_NOT_FOUND"
    assert wrong_field.status_code == 422
    assert short_reason.status_code == 422
    assert moderation_rows(test_settings) == 0
    assert client.get(f"/api/servicos/{SERVICE_ID}").status_code == 200


def test_moderation_history_lists_each_action_most_recent_first(
    client: TestClient, test_settings: Settings
) -> None:
    admin = access_token(client, ADMIN_EMAIL)
    provider_id = user_id(test_settings, PROVIDER_EMAIL)

    hidden = hide(client, admin, False)
    restored = hide(client, admin, True, "Publicacao revisada e liberada.")
    off = client.patch(
        f"/api/admin/usuarios/{provider_id}/status",
        headers=auth(admin),
        json={"ativo": False, "motivo": "Conta suspensa para revisao."},
    )
    on = client.patch(
        f"/api/admin/usuarios/{provider_id}/status",
        headers=auth(admin),
        json={"ativo": True, "motivo": "Revisao concluida sem problemas."},
    )

    assert hidden.status_code == restored.status_code == 200
    assert off.status_code == on.status_code == 200
    history = client.get("/api/admin/moderacoes", headers=auth(admin)).json()
    assert [entry["acao"] for entry in history] == [
        "CONTA_REATIVADA",
        "CONTA_DESATIVADA",
        "SERVICO_RESTAURADO",
        "SERVICO_OCULTADO",
    ]
    assert all(entry["nome_administrador"] for entry in history)
    assert history[0]["id_usuario_alvo"] == provider_id
    assert history[1]["motivo"] == "Conta suspensa para revisao."
    assert history[3]["id_servico_alvo"] == SERVICE_ID
    assert history[3]["motivo"] == REASON

    with pytest.raises(psycopg.errors.IntegrityConstraintViolation):
        with psycopg.connect(test_settings.url_do_banco) as connection:
            connection.execute(
                "UPDATE public.historico_moderacao SET motivo = 'alterado'"
            )
    assert moderation_rows(test_settings) == 4
