# Manual de Operação e Implantação Repetível — EventFy

> **Manual único consolidado:** o manual completo de operação do projeto está em [`docs/OPERACAO.md`](./docs/OPERACAO.md) (`EVT-39`, `#59`), e todo o procedimento repetível de implantação em nuvem (`EVT-35`, [`#55`](https://github.com/dudanegreiro/EventFy/issues/55)) foi integrado diretamente na **[Seção 8.3 — Procedimento repetível de implantação em nuvem](./docs/OPERACAO.md#83-procedimento-repetível-de-implantação-em-nuvem-evt-35--55)** para evitar duplicação documental.

## Resumo rápido de implantação (EVT-35)

1. **Identificação exata:** toda publicação parte exclusivamente de commit SHA pertencente ao `main` (homologação) ou tag SemVer anotada `vX.Y.Z` (produção), com deploy explícito por `commitId` e verificação de `version` no `/api/health`.
2. **Ordem obrigatória (zero configuração parcial):**
   `1. Build` → `2. Configuração fail-fast` (`scripts/deploy_preflight.py`) → `3. Storage` (`LOCAL_DOS_ARQUIVOS`) → `4. Migrações SQL` (`scripts/db_setup.py`) → `5. Start & Health/Versão` (`/api/health`).
3. **Artefatos de automação:**
   - Blueprint declarativo: [`render.yaml`](./render.yaml)
   - Workflow automatizado (tags `v*.*.*` e `workflow_dispatch`): [`.github/workflows/deploy.yml`](./.github/workflows/deploy.yml)
   - Validador pré-implantação e manifesto JSON: [`scripts/deploy_preflight.py`](./scripts/deploy_preflight.py)
   - Ambientes e plataforma: [`docs/AMBIENTES.md`](./docs/AMBIENTES.md) · [`docs/PLATAFORMA-IMPLANTACAO.md`](./docs/PLATAFORMA-IMPLANTACAO.md)

Consulte [`docs/OPERACAO.md`](./docs/OPERACAO.md#83-procedimento-repetível-de-implantação-em-nuvem-evt-35--55) para o passo a passo completo, pré-requisitos de segredos, matriz de falha/rollback e checklist de registro operacional.
