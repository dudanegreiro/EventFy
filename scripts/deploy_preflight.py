"""Validacao pre-implantacao (fail-fast) e manifesto de release do EventFy.

Verifica variaveis obrigatorias, diretorio de anexos e blueprint declarativo
antes de executar migracoes ou iniciar o servidor, impedindo que a producao
fique com configuracao parcial em caso de erro.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path

ALLOWED_ENVIRONMENTS = ("desenvolvimento", "homologacao", "producao")
SEMVER_TAG_PATTERN = re.compile(r"^v[0-9]+\.[0-9]+\.[0-9]+$")
COMMIT_SHA_PATTERN = re.compile(r"^[0-9a-f]{7,40}$")
MIGRATION_PATTERN = re.compile(r"^V(?P<version>[0-9]+)__(?P<desc>[A-Za-z0-9_-]+)\.sql$")
PLACEHOLDER_TOKENS = ("SUBSTITUA", "GERAR_", "ALTERE", "EXEMPLO", "TROQUE")


def validate_config(env: Mapping[str, str]) -> list[str]:
    """Retorna lista de erros de configuracao sem expor valores sensiveis."""
    errors: list[str] = []

    db_url = env.get("URL_DO_BANCO", "").strip()
    if not db_url:
        errors.append("URL_DO_BANCO ausente.")
    elif not (db_url.startswith("postgresql://") or db_url.startswith("postgres://")):
        errors.append("URL_DO_BANCO deve usar esquema postgresql:// ou postgres://.")
    elif any(token in db_url.upper() for token in PLACEHOLDER_TOKENS):
        errors.append("URL_DO_BANCO contem placeholder nao substituido.")

    jwt_secret = env.get("CHAVE_SECRETA_JWT", "").strip()
    if len(jwt_secret) < 32:
        errors.append("CHAVE_SECRETA_JWT deve ter pelo menos 32 caracteres.")
    elif any(token in jwt_secret.upper() for token in PLACEHOLDER_TOKENS):
        errors.append("CHAVE_SECRETA_JWT contem placeholder nao substituido.")

    storage_dir = env.get("LOCAL_DOS_ARQUIVOS", "").strip()
    if not storage_dir:
        errors.append("LOCAL_DOS_ARQUIVOS ausente.")

    ambiente = env.get("AMBIENTE", "desenvolvimento").strip().lower()
    if ambiente not in ALLOWED_ENVIRONMENTS:
        allowed = ", ".join(ALLOWED_ENVIRONMENTS)
        errors.append(f"AMBIENTE invalido; valores aceitos: {allowed}.")

    if ambiente in ("homologacao", "producao"):
        versao = env.get("VERSAO_APP", "").strip()
        if not versao:
            errors.append("VERSAO_APP obrigatoria em homologacao e producao.")

    duracao_raw = env.get("DURACAO_TOKEN_MINUTOS", "30").strip()
    if not duracao_raw.isdigit() or int(duracao_raw) <= 0:
        errors.append("DURACAO_TOKEN_MINUTOS deve ser inteiro positivo.")

    return errors


def ensure_storage_directory(path: Path) -> Path:
    """Garante existencia e permissao de escrita no diretorio de anexos."""
    path.mkdir(parents=True, exist_ok=True)
    if not path.is_dir():
        raise RuntimeError(f"LOCAL_DOS_ARQUIVOS nao e um diretorio: {path}")

    with tempfile.NamedTemporaryFile(dir=path, prefix=".preflight_") as fh:
        fh.write(b"ok")
        fh.flush()
    return path


def validate_blueprint(blueprint_path: Path) -> list[str]:
    """Confere diretivas essenciais de atomicidade e ordem em render.yaml."""
    if not blueprint_path.is_file():
        return [f"Blueprint nao encontrado: {blueprint_path}"]

    content = blueprint_path.read_text(encoding="utf-8")
    required_snippets = (
        "autoDeploy: false",
        "buildCommand:",
        "preDeployCommand:",
        "scripts/db_setup.py",
        "startCommand:",
        "healthCheckPath: /api/health",
        "mountPath: /var/data/eventfy/uploads",
        "CHAVE_SECRETA_JWT",
    )
    errors = [
        f"Diretiva obrigatoria ausente no blueprint: {snippet}"
        for snippet in required_snippets
        if snippet not in content
    ]
    return errors


def latest_migration_version(migrations_dir: Path) -> int:
    """Identifica o maior numero de migracao V<n>__*.sql presente no artefato."""
    versions: list[int] = []
    for path in migrations_dir.glob("V*__*.sql"):
        match = MIGRATION_PATTERN.match(path.name)
        if match:
            versions.append(int(match.group("version")))
    if not versions:
        raise RuntimeError(f"Nenhuma migracao encontrada em {migrations_dir}.")
    return max(versions)


def build_manifest(
    ambiente: str,
    commit_sha: str,
    tag: str,
    migrations_dir: Path,
) -> dict[str, object]:
    """Gera manifesto estruturado identificando exatamente o artefato implantado."""
    if ambiente not in ALLOWED_ENVIRONMENTS:
        raise ValueError(f"Ambiente invalido: {ambiente}")
    if not COMMIT_SHA_PATTERN.match(commit_sha):
        raise ValueError("Commit SHA invalido; informe hash hexadecimal.")
    if tag and not SEMVER_TAG_PATTERN.match(tag):
        raise ValueError("Tag invalida; use formato SemVer vX.Y.Z.")
    if ambiente == "producao" and not tag:
        raise ValueError("Implantacao em producao exige tag SemVer (ex.: v1.0.0).")

    return {
        "aplicacao": "EventFy",
        "ambiente": ambiente,
        "commit_sha": commit_sha,
        "tag": tag or None,
        "ultima_migracao": f"V{latest_migration_version(migrations_dir)}",
        "ordem_execucao": [
            "1. build",
            "2. configuracao_fail_fast",
            "3. armazenamento_arquivos",
            "4. migracoes_banco",
            "5. inicializacao_e_health_check",
        ],
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(),
    }


def verify_health_payload(payload_text: str, expected_version: str) -> None:
    """Confere JSON de /api/health para status ok, banco ok e versao exata."""
    try:
        data = json.loads(payload_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Resposta /api/health nao e JSON valido: {exc}") from exc

    if data.get("status") != "ok" or data.get("database") != "ok":
        raise ValueError(
            f"Health check degradado: status={data.get('status')} "
            f"database={data.get('database')}"
        )

    actual_version = data.get("version")
    if actual_version != expected_version:
        raise ValueError(
            f"Versao divergente em /api/health: esperado={expected_version} "
            f"obtido={actual_version}"
        )


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validacao pre-implantacao e geracao de manifesto do EventFy."
    )
    parser.add_argument(
        "--check-config",
        action="store_true",
        help="Valida variaveis obrigatorias de ambiente sem imprimir segredos.",
    )
    parser.add_argument(
        "--ensure-storage",
        action="store_true",
        help="Garante existencia e escrita em LOCAL_DOS_ARQUIVOS.",
    )
    parser.add_argument(
        "--check-blueprint",
        type=Path,
        default=None,
        help="Valida diretivas essenciais no arquivo render.yaml.",
    )
    parser.add_argument(
        "--generate-manifest",
        type=Path,
        default=None,
        help="Caminho de saida para o manifesto JSON do artefato implantado.",
    )
    parser.add_argument(
        "--verify-health-payload",
        default=None,
        help="Payload JSON retornado por /api/health para validacao pos-deploy.",
    )
    parser.add_argument(
        "--expected-version",
        default="",
        help="Tag ou commit SHA exato esperado no campo version do /api/health.",
    )
    parser.add_argument("--ambiente", default=os.getenv("AMBIENTE", "homologacao"))
    parser.add_argument("--commit", default="")
    parser.add_argument("--tag", default="")
    parser.add_argument(
        "--migrations-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "db" / "migrations",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)

    if args.check_config:
        errors = validate_config(os.environ)
        if errors:
            for err in errors:
                print(f"Erro de configuracao: {err}", file=sys.stderr)
            return 1
        print("Configuracao obrigatoria validada com sucesso (sem segredos expostos).")

    if args.ensure_storage:
        storage_path = Path(os.getenv("LOCAL_DOS_ARQUIVOS", "./uploads"))
        ensure_storage_directory(storage_path)
        print(f"Diretorio de anexos verificado com escrita ativa: {storage_path}")

    if args.check_blueprint is not None:
        bp_errors = validate_blueprint(args.check_blueprint)
        if bp_errors:
            for err in bp_errors:
                print(f"Erro no blueprint: {err}", file=sys.stderr)
            return 1
        print(f"Blueprint validado com sucesso: {args.check_blueprint}")

    if args.generate_manifest is not None:
        manifest = build_manifest(
            ambiente=args.ambiente,
            commit_sha=args.commit,
            tag=args.tag,
            migrations_dir=args.migrations_dir,
        )
        args.generate_manifest.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"Manifesto gerado em {args.generate_manifest}")

    if args.verify_health_payload is not None:
        if not args.expected_version:
            print(
                "Erro: informe --expected-version junto de --verify-health-payload.",
                file=sys.stderr,
            )
            return 1
        try:
            verify_health_payload(args.verify_health_payload, args.expected_version)
        except ValueError as exc:
            print(f"Erro no health check: {exc}", file=sys.stderr)
            return 1
        print(f"Health check e versao confirmados: {args.expected_version}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
