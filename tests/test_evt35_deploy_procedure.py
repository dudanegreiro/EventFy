import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]


def _load_preflight_module():
    script_path = ROOT / "scripts" / "deploy_preflight.py"
    spec = importlib.util.spec_from_file_location("deploy_preflight", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestEvt35DeployProcedure(unittest.TestCase):
    def test_operacao_md_covers_issue_55_acceptance_criteria(self) -> None:
        document = (ROOT / "OPERACAO.md").read_text(encoding="utf-8")

        required_sections = (
            "## 1. Objetivo e Identificação do Artefato Implantado",
            "## 2. Pré-requisitos e Segredos (Sem Credenciais no Repositório)",
            "## 3. Ordem Obrigatória de Implantação",
            "## 4. Passo a Passo Repetível (Executável por Outra Pessoa)",
            "## 5. Proteção Contra Configuração Parcial e Plano de Falha / Rollback",
            "## 6. Checklist de Registro de Implantação (Evidência Operacional)",
        )
        for section in required_sections:
            self.assertIn(section, document)

        required_terms = (
            "commit SHA",
            "vX.Y.Z",
            "render.yaml",
            ".github/workflows/deploy.yml",
            "scripts/deploy_preflight.py",
            "scripts/db_setup.py",
            "LOCAL_DOS_ARQUIVOS",
            "/api/health",
            "rollback",
            "configuração parcial",
        )
        lowered = document.lower()
        for term in required_terms:
            self.assertIn(term.lower(), lowered)

    def test_render_blueprint_enforces_order_and_no_secrets(self) -> None:
        preflight = _load_preflight_module()
        blueprint_path = ROOT / "render.yaml"
        errors = preflight.validate_blueprint(blueprint_path)
        self.assertEqual(errors, [])

        content = blueprint_path.read_text(encoding="utf-8")
        self.assertIn("sync: false", content)
        self.assertNotIn("SUBSTITUA_LOCALMENTE", content)

    def test_deploy_workflow_enforces_main_tag_order_and_health(self) -> None:
        workflow = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(
            encoding="utf-8"
        )

        expected_fragments = (
            "git merge-base --is-ancestor",
            "deploy_preflight.py",
            "python scripts/db_setup.py",
            "PYTHONPATH=api pytest -q",
            "RENDER_DEPLOY_HOOK_URL",
            "APP_HEALTH_URL",
            "/api/health",
            "deploy-manifest.json",
        )
        for fragment in expected_fragments:
            self.assertIn(fragment, workflow)

    def test_preflight_rejects_partial_or_placeholder_config(self) -> None:
        preflight = _load_preflight_module()

        missing_errors = preflight.validate_config({"AMBIENTE": "producao"})
        self.assertTrue(any("URL_DO_BANCO" in err for err in missing_errors))
        self.assertTrue(any("CHAVE_SECRETA_JWT" in err for err in missing_errors))
        self.assertTrue(any("LOCAL_DOS_ARQUIVOS" in err for err in missing_errors))
        self.assertTrue(any("VERSAO_APP" in err for err in missing_errors))

        placeholder_env = {
            "URL_DO_BANCO": "postgresql://u:SUBSTITUA_LOCALMENTE@127.0.0.1:5432/db",
            "CHAVE_SECRETA_JWT": "GERAR_UM_SEGREDO_LOCAL_COM_32_CARACTERES",
            "LOCAL_DOS_ARQUIVOS": "./uploads",
            "AMBIENTE": "producao",
            "VERSAO_APP": "v1.0.0",
        }
        placeholder_errors = preflight.validate_config(placeholder_env)
        self.assertEqual(len(placeholder_errors), 2)

    def test_preflight_accepts_valid_config_storage_and_manifest(self) -> None:
        preflight = _load_preflight_module()

        with tempfile.TemporaryDirectory() as tmp_dir:
            storage_dir = Path(tmp_dir) / "uploads"
            valid_env = {
                "URL_DO_BANCO": "postgresql://app:pass@db.internal:5432/eventfy",
                "CHAVE_SECRETA_JWT": "s" * 48,
                "LOCAL_DOS_ARQUIVOS": str(storage_dir),
                "AMBIENTE": "producao",
                "VERSAO_APP": "v1.0.0",
                "DURACAO_TOKEN_MINUTOS": "30",
            }
            self.assertEqual(preflight.validate_config(valid_env), [])

            verified_dir = preflight.ensure_storage_directory(storage_dir)
            self.assertTrue(verified_dir.is_dir())

            manifest = preflight.build_manifest(
                ambiente="producao",
                commit_sha="36de77e5ceacf1dd4ff0f1129eee6e1f1fb7f4cf",
                tag="v1.0.0",
                migrations_dir=ROOT / "db" / "migrations",
            )
            serialized = json.dumps(manifest)
            self.assertIn("36de77e5ceacf1dd4ff0f1129eee6e1f1fb7f4cf", serialized)
            self.assertEqual(manifest["tag"], "v1.0.0")
            self.assertEqual(manifest["ambiente"], "producao")
            self.assertTrue(str(manifest["ultima_migracao"]).startswith("V"))

    def test_manifest_blocks_production_without_semver_tag(self) -> None:
        preflight = _load_preflight_module()
        with self.assertRaises(ValueError):
            preflight.build_manifest(
                ambiente="producao",
                commit_sha="36de77e5ceacf1dd4ff0f1129eee6e1f1fb7f4cf",
                tag="",
                migrations_dir=ROOT / "db" / "migrations",
            )


if __name__ == "__main__":
    unittest.main()
