# Pacote de entrega e encerramento — EventFy

Esta documentação descreve como obter, instalar, operar, evoluir e desativar a baseline de `main` no commit `66cc586` (03/12/2026). Ela não declara uma release ou implantação em nuvem concluída.

## Estado da baseline

A baseline contém a API FastAPI, autenticação com bloqueio de login, moderação administrativa, as migrações versionadas de `db/migrations/`, PostgreSQL 17 e o protótipo ligado à API. O contrato está em [`API.md`](./API.md).

A tag remota `v1.0.0` ainda aponta para o commit antigo `9ce40a8`. A preparação da versão e a substituição dessa tag estão pendentes no [PR #149](https://github.com/dudanegreiro/EventFy/pull/149); por isso, a tag não identifica a baseline descrita aqui.

## Pacote de documentos

| Para | Documento |
|---|---|
| Visão geral, instalação e comandos | [`README.md`](../README.md) |
| Arquitetura, decisões e isolamento | [`ARQUITETURA.md`](../ARQUITETURA.md) e [`PROJETO.md`](./PROJETO.md) |
| Requisitos e situação da entrega | [`REQUISITOS.md`](./REQUISITOS.md) e [`MATRIZ-ESCOPO.md`](./MATRIZ-ESCOPO.md) |
| Contrato da API | [`API.md`](./API.md) |
| Banco, migrações, backup e restauração | [`DATABASE.md`](./DATABASE.md) |
| Início, verificação, incidentes e encerramento | [`OPERACAO.md`](./OPERACAO.md) |
| Validação do manual por uma pessoa de fora | [`VALIDACAO-OPERACAO-EXTERNA.md`](./VALIDACAO-OPERACAO-EXTERNA.md) |
| Ambientes e escolha da plataforma | [`AMBIENTES.md`](./AMBIENTES.md) e [`PLATAFORMA-IMPLANTACAO.md`](./PLATAFORMA-IMPLANTACAO.md) |
| Estratégia de testes | [`TESTES.md`](../TESTES.md) |
| Dados pessoais e retenção | [`DADOS-PESSOAIS.md`](../DADOS-PESSOAIS.md) |
| Processo e contribuição | [`PROCESSO.md`](../PROCESSO.md), [`ITERACOES.md`](../ITERACOES.md) e [`CONTRIBUTING.md`](../CONTRIBUTING.md) |
| Histórico e conferência | [`CHANGELOG.md`](../CHANGELOG.md) e [`CONFERENCIA_CRUZADA.md`](./CONFERENCIA_CRUZADA.md) |

## Implantar localmente

Pré-requisitos: Git 2.x, Python 3.14, PostgreSQL 17, `psql` e `createdb` no `PATH`. O manual completo, com resultados esperados, está nas seções 3 a 6 de [`OPERACAO.md`](./OPERACAO.md). Na raiz do repositório, em PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Configure localmente `URL_DO_BANCO` e `CHAVE_SECRETA_JWT` no `.env`; não versione credenciais nem dados pessoais. Com PostgreSQL em execução, crie o banco e aplique as migrações:

```powershell
createuser -h 127.0.0.1 -U postgres --pwprompt eventfy_dev
createdb -h 127.0.0.1 -U postgres --owner=eventfy_dev eventfy
.\scripts\db-setup.ps1 -Username eventfy_dev
```

No banco vazio, o script aplica todas as migrações de `db/migrations/`, em ordem. Inicie e confira a API:

```powershell
.\.venv\Scripts\python.exe -m uvicorn eventfy_api.main:app --app-dir api --env-file .env --reload
```

O health check fica em `http://127.0.0.1:8000/api/health`; a documentação interativa, em `http://127.0.0.1:8000/docs`. O health check consulta o banco: `200` indica conectividade; `503` indica indisponibilidade.

## Testar

Use um banco PostgreSQL descartável em `TEST_DATABASE_URL`: a suíte recria o schema. Instale as dependências de desenvolvimento e execute:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Todos os testes devem passar. A contagem muda a cada alteração; a baseline conferida registrou `167 passed` no CI do PR #148. A suíte e os checks de qualidade são executados novamente nos PRs.

Para repetir a conferência de fatos de forma local, execute `python scripts/conferir-fatos.py` a partir da raiz do repositório. O script compara commit, migrações, rotas, variáveis de ambiente e links documentais; atualize os documentos se ele apontar divergências.

## Operar e evoluir

As rotinas de início, verificação em três níveis, parada, logs, backup, restauração e incidentes estão em [`OPERACAO.md`](./OPERACAO.md). Antes de atualizações e restaurações, gere e valide um backup; mantenha-o fora do repositório e com acesso restrito.

Para evoluir o sistema, abra uma issue com critérios verificáveis, atualize os requisitos afetados, siga o [`CONTRIBUTING.md`](../CONTRIBUTING.md), crie migrações versionadas sem editar as aplicadas e execute os testes. Registre alterações no `CHANGELOG.md`. O helper `scripts/conferir-fatos.py` auxilia a conferir documentos após mudanças de contrato, esquema ou configuração.

## Desativar

Siga a sequência da seção 11 de [`OPERACAO.md`](./OPERACAO.md): comunique o encerramento, faça o backup final e decida sua retenção, pare a interface e a API, elimine somente os dados que não precisam ser guardados, revogue credenciais, pare o PostgreSQL por último e registre o resultado. A retenção deve respeitar [`DADOS-PESSOAIS.md`](../DADOS-PESSOAIS.md); a periodicidade e o prazo final ainda dependem de decisão da equipe e validação jurídica.

## Limites e dependências pendentes

- O procedimento repetível de implantação no Render foi integrado pelo [PR #126](https://github.com/dudanegreiro/EventFy/pull/126) e está em [`OPERACAO.md`](./OPERACAO.md), seção 8.3 (`render.yaml` e `.github/workflows/deploy.yml`). A publicação em nuvem depende de criar o serviço e os segredos no Render e no GitHub; até isso ser feito, os passos acima são locais.
- A rotina de expiração e finalização (`scheduled_jobs`, EVT-38, #58) está no `main`. No ambiente implantado, ela ainda precisa ser agendada no provedor.
- A release `v1.0.0` depende do [PR #149](https://github.com/dudanegreiro/EventFy/pull/149); a tag existente continua apontando para `9ce40a8`.
- A conferência por uma pessoa de fora do projeto ainda deve ser registrada na seção 12.2 de `OPERACAO.md`.
