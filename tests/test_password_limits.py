"""Valores limite da senha no cadastro (dívida técnica #91, caso TC-AUT-03).

Regra vigente: mínimo de 12 caracteres e máximo de 72 bytes em UTF-8.
O mínimo conta caracteres; o máximo conta bytes, porque o bcrypt só usa os
72 primeiros bytes. Um caractere acentuado como "ç" ocupa 2 bytes em UTF-8.
"""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient


def register(client: TestClient, password: str):
    return client.post(
        "/api/auth/register",
        json={
            "nome": "Teste de senha",
            "email": f"senha.{uuid4().hex}@example.test",
            "senha": password,
            "tipo_usuario": "ORGANIZADOR",
        },
    )


ACCEPTED_PASSWORDS = [
    pytest.param("a" * 12, id="12-caracteres-minimo"),
    pytest.param("a" * 72, id="72-bytes-maximo-ascii"),
    pytest.param("a" * 70 + "ç", id="72-bytes-com-acento-71-caracteres"),
    pytest.param("ç" * 36, id="72-bytes-so-com-acento-36-caracteres"),
    pytest.param("ç" * 12, id="12-caracteres-acentuados-24-bytes"),
]

REJECTED_PASSWORDS = [
    pytest.param("a" * 11, id="11-caracteres-abaixo-do-minimo"),
    pytest.param("ç" * 11, id="11-caracteres-acentuados-22-bytes"),
    pytest.param("a" * 71 + "ç", id="73-bytes-com-72-caracteres"),
    pytest.param("ç" * 37, id="74-bytes-com-37-caracteres"),
    pytest.param("a" * 73, id="73-caracteres"),
]


@pytest.mark.parametrize("password", ACCEPTED_PASSWORDS)
def test_registration_accepts_passwords_inside_the_limits(
    client: TestClient, password: str
) -> None:
    response = register(client, password)

    assert response.status_code == 201
    assert "senha" not in response.json()
    assert "senha_hash" not in response.json()


@pytest.mark.parametrize("password", REJECTED_PASSWORDS)
def test_registration_rejects_passwords_outside_the_limits(
    client: TestClient, password: str
) -> None:
    response = register(client, password)

    assert response.status_code == 422
    assert password not in response.text


@pytest.mark.parametrize(
    "password",
    [
        pytest.param("a" * 70 + "ç", id="72-bytes-com-acento"),
        pytest.param("ç" * 36, id="72-bytes-so-com-acento"),
    ],
)
def test_password_at_the_byte_limit_authenticates(
    client: TestClient, password: str
) -> None:
    email = f"limite.{uuid4().hex}@example.test"
    created = client.post(
        "/api/auth/register",
        json={
            "nome": "Senha no limite",
            "email": email,
            "senha": password,
            "tipo_usuario": "ORGANIZADOR",
        },
    )
    assert created.status_code == 201

    login = client.post("/api/auth/login", json={"email": email, "senha": password})

    assert login.status_code == 200


def test_last_byte_of_a_72_byte_password_is_not_ignored(client: TestClient) -> None:
    email = f"ultimo.{uuid4().hex}@example.test"
    created = client.post(
        "/api/auth/register",
        json={
            "nome": "Ultimo byte",
            "email": email,
            "senha": "a" * 71 + "b",
            "tipo_usuario": "ORGANIZADOR",
        },
    )
    assert created.status_code == 201

    wrong_last_byte = client.post(
        "/api/auth/login", json={"email": email, "senha": "a" * 71 + "c"}
    )

    assert wrong_last_byte.status_code == 401
