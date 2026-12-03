"""Fecha a versao 1.0.0 do EventFy (EVT-44, issue #64).

Rode na raiz do repositorio, num ramo criado a partir do main atualizado,
DEPOIS do ultimo merge do dia da entrega:

    python scripts/fechar-versao.py

O script:
1. transforma a secao [Unreleased] do CHANGELOG.md em [1.0.0] - 2026-12-03,
   com as secoes Adicionado, Alterado, Corrigido, Removido e Depreciado, e
   deixa uma secao [Unreleased] nova e vazia no topo;
2. troca a versao padrao 0.2.0 por 1.0.0 nos arquivos que a definem;
3. lista qualquer outra ocorrencia de 0.2.0 que precise de olho humano.

Se ele disser "Pare", nao force: avise a Thalita.
"""

import re
import subprocess
import sys
from pathlib import Path

DATA = "2026-12-03"
VERSAO = "1.0.0"

# Linhas que hoje estao em Adicionado/Alterado e descrevem correcoes.
CORRECOES = (
    "- EVT-89 (#89)",
    "- EVT-90 (#90)",
    "- Cabeçalho do protótipo organizado",
    "- A restauração dos dados de demonstração",
)

REMOVIDO = [
    "- Telas simuladas de histórico e cancelamento (`prototipo/js/script.js`), substituídas pelas telas ligadas à API (EVT-07, #27, PR #136).",
    "- Gerenciamento de perfil (RF03), entregue no PR #87 e revertido no PR #111. A justificativa está em `docs/MATRIZ-ESCOPO.md`.",
]

DEPRECIADO = [
    "- Nenhum recurso foi marcado como depreciado nesta versão.",
]

TROCAS_DE_VERSAO = {
    "api/eventfy_api/config.py": (
        'versao_app: str = "0.2.0"',
        f'versao_app: str = "{VERSAO}"',
    ),
    "api/eventfy_api/main.py": (
        'os.getenv("VERSAO_APP", "0.2.0")',
        f'os.getenv("VERSAO_APP", "{VERSAO}")',
    ),
    "pyproject.toml": ('version = "0.2.0"', f'version = "{VERSAO}"'),
    ".env.example": ("VERSAO_APP=0.2.0", f"VERSAO_APP={VERSAO}"),
}


# Documentos que citam a versao padrao; so mudam se o trecho existir.
TROCAS_OPCIONAIS = {
    "docs/OPERACAO.md": [
        ("| `VERSAO_APP` | Não | `0.2.0` |", f"| `VERSAO_APP` | Não | `{VERSAO}` |"),
        ("o `/docs` mostra `0.2.0`", f"o `/docs` mostra `{VERSAO}`"),
    ],
    "docs/AMBIENTES.md": [
        ("Não (padrão `0.2.0`)", f"Não (padrão `{VERSAO}`)"),
    ],
}


def pare(motivo: str) -> None:
    print("Pare: " + motivo)
    sys.exit(1)


def ler(caminho: str) -> tuple[str, str]:
    texto = Path(caminho).read_text(encoding="utf-8")
    bruto = Path(caminho).read_bytes()
    return texto, ("\r\n" if b"\r\n" in bruto else "\n")


def gravar(caminho: str, texto: str, nl: str) -> None:
    Path(caminho).write_bytes(texto.replace("\n", nl).encode("utf-8"))


def fechar_changelog() -> None:
    texto, nl = ler("CHANGELOG.md")
    texto = texto.replace("\r\n", "\n")
    if f"## [{VERSAO}]" in texto:
        pare(f"o CHANGELOG ja tem a secao [{VERSAO}].")
    m = re.search(r"## \[Unreleased\]\n(.*?)\n---\n", texto, re.S)
    if not m:
        pare("nao achei a secao [Unreleased] seguida de '---'.")
    corpo = m.group(1)

    secoes: dict[str, list[str]] = {}
    atual = None
    for linha in corpo.split("\n"):
        cab = re.match(r"### (.+)", linha)
        if cab:
            atual = cab.group(1).strip()
            secoes.setdefault(atual, [])
        elif atual and linha.startswith("- "):
            secoes[atual].append(linha)
    for nome in ("Adicionado", "Alterado"):
        if nome not in secoes:
            pare(f"a secao '{nome}' sumiu do [Unreleased].")
    desconhecidas = set(secoes) - {
        "Adicionado",
        "Alterado",
        "Corrigido",
        "Preparação da versão",
        "Review parcial e operação da baseline",
    }
    if desconhecidas:
        pare(f"secoes inesperadas no [Unreleased]: {sorted(desconhecidas)}.")

    corrigido = list(secoes.get("Corrigido", []))
    for nome in ("Adicionado", "Alterado"):
        ficam = []
        for linha in secoes[nome]:
            (corrigido if linha.startswith(CORRECOES) else ficam).append(linha)
        secoes[nome] = ficam

    partes = [
        "## [Unreleased]",
        "",
        "---",
        "",
        f"## [{VERSAO}] - {DATA}",
        "",
        "Versão da entrega final da disciplina. Tag anotada `v1.0.0` no `main`; o procedimento está em `docs/RELEASE.md`.",
    ]
    for nome, linhas in (
        ("Adicionado", secoes["Adicionado"]),
        ("Alterado", secoes["Alterado"]),
        ("Corrigido", corrigido),
        ("Removido", REMOVIDO),
        ("Depreciado", DEPRECIADO),
    ):
        partes += ["", f"### {nome}"] + linhas
    if "Review parcial e operação da baseline" in secoes:
        partes += [
            "",
            "### Review parcial e operação da baseline",
            *secoes["Review parcial e operação da baseline"],
        ]
    novo = "\n".join(partes) + "\n"
    texto = texto[: m.start()] + novo + "\n---\n" + texto[m.end() :]
    gravar("CHANGELOG.md", texto, nl)
    print(
        f"CHANGELOG: [{VERSAO}] com {len(secoes['Adicionado'])} adicionados, "
        f"{len(secoes['Alterado'])} alterados e {len(corrigido)} corrigidos."
    )


def trocar_versao() -> None:
    for caminho, (velho, novo) in TROCAS_DE_VERSAO.items():
        texto, nl = ler(caminho)
        texto = texto.replace("\r\n", "\n")
        if texto.count(velho) != 1:
            pare(f"nao achei exatamente uma vez '{velho}' em {caminho}.")
        gravar(caminho, texto.replace(velho, novo), nl)
        print(f"{caminho}: {VERSAO}")
    for caminho, trocas in TROCAS_OPCIONAIS.items():
        if not Path(caminho).is_file():
            continue
        texto, nl = ler(caminho)
        texto = texto.replace("\r\n", "\n")
        mudou = False
        for velho, novo in trocas:
            if velho in texto:
                texto = texto.replace(velho, novo)
                mudou = True
        if mudou:
            gravar(caminho, texto, nl)
            print(f"{caminho}: versao padrao citada passou para {VERSAO}")


def conferir_sobras() -> None:
    saida = subprocess.run(
        ["git", "grep", "-n", "0\\.2\\.0", "--", ".", ":!CHANGELOG.md"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout.strip()
    if saida:
        print("\nConfira estas mencoes a 0.2.0 (podem ser exemplos validos):")
        print(saida)


if __name__ == "__main__":
    if not Path("CHANGELOG.md").is_file():
        pare("rode na raiz do repositorio.")
    fechar_changelog()
    trocar_versao()
    conferir_sobras()
    print("\nVersao 1.0.0 preparada. Rode os testes e siga docs/RELEASE.md.")
