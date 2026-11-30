from pathlib import Path


ROOT = Path(__file__).parents[1]


def test_evt32_data_inventory_covers_acceptance_criteria() -> None:
    document = (ROOT / "DADOS-PESSOAIS.md").read_text(encoding="utf-8")

    required_sections = (
        "## 2. Classificação e inventário",
        "## 4. Homologação e dados fictícios",
        "## 5. Exportação, remoção e solicitações de titulares",
        "## 7. Checklist de revisão",
    )
    for section in required_sections:
        assert section in document

    for field in (
        "usuario.nome",
        "usuario.email",
        "usuario.senha_hash",
        "evento.local",
        "servico.localizacao",
        "arquivo.url",
        "reserva.observacao",
        "historico_reserva.id_usuario",
        "avaliacao.id_avaliador",
        "sessao_autenticacao.token_id",
        "IDs técnicos",
    ):
        assert field in document

    for criterion in (
        "Finalidade",
        "Base legal operacional",
        "Acesso",
        "Retenção e exclusão",
        "não expor dados de terceiros",
        "princípio da necessidade",
        "exclusivamente fictícia",
    ):
        assert criterion.lower() in document.lower()
