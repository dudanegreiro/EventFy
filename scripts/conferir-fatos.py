"""Recalcula os fatos que a CONFERENCIA_CRUZADA.md afirma (EVT-48, #68).

Rode na raiz do repositorio, no ramo do PR da #68, DEPOIS de atualizar com o main:

    python scripts/conferir-fatos.py

Ele confere, contra o codigo, o que os documentos dizem: commit, migracoes, rotas
da API contra a tabela do docs/API.md, variaveis do .env.example contra o Settings
e os links dos dois documentos novos. Termina com codigo 1 se algo nao bater.
Se ele apontar diferenca, atualize o numero em docs/CONFERENCIA_CRUZADA.md e em
docs/README_ENTREGA.md antes de abrir o PR. A contagem de testes voce obtem com
`pytest -q` (banco descartavel em TEST_DATABASE_URL).
"""

import os
import re
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("URL_DO_BANCO", "postgresql://u:x@127.0.0.1:1/x")
os.environ.setdefault("CHAVE_SECRETA_JWT", "k" * 40)
sys.path.insert(0, "api")

problemas = []


def git(*args):
    return subprocess.run(
        ["git", *args], capture_output=True, text=True, encoding="utf-8"
    ).stdout.strip()


commit = git("rev-parse", "--short", "origin/main")
print(f"main (origin/main): {commit}")
for doc in ("docs/CONFERENCIA_CRUZADA.md", "docs/README_ENTREGA.md"):
    texto = Path(doc).read_text(encoding="utf-8")
    citados = set(re.findall(r"commit `([0-9a-f]{7})`", texto))
    if citados and commit not in citados:
        print(
            f"AVISO {doc}: cita o commit {sorted(citados)}, mas o main esta em {commit}."
        )

migracoes = sorted(
    int(re.match(r"V(\d+)__", path.name).group(1))
    for path in Path("db/migrations").glob("V*__*.sql")
)
print(f"migracoes: V{migracoes[0]} a V{migracoes[-1]} ({len(migracoes)} arquivos)")
if len(migracoes) != len(set(migracoes)):
    problemas.append("ha migracoes com o mesmo numero")

from eventfy_api.main import app  # noqa: E402


def normaliza(caminho):
    return re.sub(r"\{[^}]+\}", "{x}", caminho)


no_codigo = {
    (metodo, normaliza(r.path))
    for r in app.routes
    for metodo in (getattr(r, "methods", None) or [])
    if metodo not in ("HEAD", "OPTIONS") and r.path.startswith("/api")
}
api_md = Path("docs/API.md").read_text(encoding="utf-8")
no_doc = {
    (metodo, normaliza(caminho))
    for metodo, caminho in re.findall(
        r"\|\s*`(GET|POST|PUT|PATCH|DELETE)`\s*\|\s*`([^`]+)`", api_md
    )
}
print(f"rotas: {len(no_codigo)} no codigo, {len(no_doc)} nos docs/API.md")
if no_codigo != no_doc:
    problemas.append(
        f"rotas diferentes: so no codigo {sorted(no_codigo - no_doc)}; "
        f"so no API.md {sorted(no_doc - no_codigo)}"
    )
for doc in ("docs/CONFERENCIA_CRUZADA.md",):
    citadas = set(re.findall(r"(\d+) rotas", Path(doc).read_text(encoding="utf-8")))
    if citadas and str(len(no_codigo)) not in citadas:
        print(
            f"AVISO {doc}: cita {sorted(citadas)} rotas, "
            f"mas o codigo tem {len(no_codigo)}."
        )

campos = {
    c.upper()
    for c in re.findall(
        r"^\s+([a-z_]+):",
        Path("api/eventfy_api/config.py").read_text(encoding="utf-8"),
        re.M,
    )
}
modelo = set(
    re.findall(r"^([A-Z_]+)=", Path(".env.example").read_text(encoding="utf-8"), re.M)
)
print(f".env.example: {len(modelo)} variaveis")
if not modelo <= campos:
    problemas.append(
        f"variaveis do .env.example sem campo no Settings: {sorted(modelo - campos)}"
    )

for doc in ("docs/README_ENTREGA.md", "docs/CONFERENCIA_CRUZADA.md"):
    texto = Path(doc).read_text(encoding="utf-8")
    alvos = sorted(set(re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", texto)))
    for alvo in alvos:
        if alvo.startswith("http"):
            continue
        caminho = (Path(doc).parent / alvo).resolve()
        if not caminho.exists():
            if alvo.endswith("RELEASE.md"):
                print(
                    "AVISO: docs/RELEASE.md ainda nao existe; ele entra com o PR da versao (#64)."
                )
            elif alvo.endswith("PEDIDO-MUDANCA-ADAPTATIVA-EVT-40.md"):
                print(
                    "AVISO: o documento da EVT-40 ainda nao esta no main; ele entra com o #125. Integre o #125 antes deste PR."
                )
            else:
                problemas.append(f"link quebrado em {doc}: {alvo}")

if problemas:
    print("\nPROBLEMAS:")
    for problema in problemas:
        print(" -", problema)
    sys.exit(1)
print("\nFatos conferidos.")
