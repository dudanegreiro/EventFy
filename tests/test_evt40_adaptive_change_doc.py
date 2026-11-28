from pathlib import Path


ROOT = Path(__file__).parents[1]


def test_evt40_adaptive_change_document_covers_issue_criteria() -> None:
    document = (
        ROOT / "docs" / "PEDIDO-MUDANCA-ADAPTATIVA-EVT-40.md"
    ).read_text(encoding="utf-8")

    required_sections = (
        "## 1. Registro da necessidade",
        "## 3. Análise de impacto",
        "## 4. Regra de transição",
        "## 5. Migração e compatibilidade",
        "## 6. Decisão final da equipe",
        "## 7. Rastreabilidade dos critérios da issue",
    )
    for section in required_sections:
        assert section in document

    required_terms = (
        "45 dias",
        "60 dias",
        "19/11/2026",
        "Gustavo Bringel",
        "Eduarda Negreiro",
        "Igor Anicezio Oliveira",
        "Impacto nos requisitos",
        "Impacto no modelo de dados",
        "Impacto nos testes",
        "Impacto no código",
        "Impacto na documentação",
        "Impacto em processos existentes",
        "Contratos iniciados antes da mudança",
        "Contratos iniciados após a mudança",
        "Estratégia de migração",
        "Retrocompatibilidade",
        "Riscos identificados",
        "Estimativa",
        "SLA de 48 horas",
    )
    for term in required_terms:
        assert term.lower() in document.lower()

    assert "Closes #60" not in document
