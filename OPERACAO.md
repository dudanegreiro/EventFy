# Manual de Operação e Implantação Repetível — EventFy

> **Issue relacionada:** [`#55` — EVT-35: Criar procedimento repetível de implantação](https://github.com/dudanegreiro/EventFy/issues/55)
>
> **Responsável:** Igor Anicezio Oliveira (`@IgorAnicezioOliveira`) · **Apoio:** Gustavo Leite Bringel (`@GustavoBringel`)
>
> **Referências:** [`render.yaml`](./render.yaml), [`.github/workflows/deploy.yml`](./.github/workflows/deploy.yml), [`scripts/deploy_preflight.py`](./scripts/deploy_preflight.py), [`scripts/db_setup.py`](./scripts/db_setup.py), [`ARQUITETURA.md`](./ARQUITETURA.md), [`docs/DATABASE.md`](./docs/DATABASE.md) e [`docs/API.md`](./docs/API.md).

---

## 1. Objetivo e Identificação do Artefato Implantado

Este documento descreve o procedimento **padronizado, automatizado e repetível** para implantar o **EventFy** em **homologação** e **produção** na plataforma **Render** (decisão registrada na `EVT-34`, `#54`), garantindo que qualquer integrante da equipe consiga executar uma publicação completa sem edição manual em servidor.

### 1.1 Regra de rastreabilidade do artefato

Toda implantação é identificada de forma exata por **commit SHA completo (40 caracteres) pertencente à branch `main`** e, em produção, por **tag SemVer anotada (`vX.Y.Z`)**:

| Ambiente | Identificador obrigatório | Origem permitida | Exemplo |
|---|---|---|---|
| **Homologação** | Commit SHA completo no `main` (ou tag pré-release/release no `main`) | Exclusivamente commits ancestrais de `origin/main` com `CI` verde | `36de77e5ceacf1dd4ff0f1129eee6e1f1fb7f4cf` |
| **Produção** | **Tag SemVer anotada `vX.Y.Z`** apontando para commit do `main` | Exclusivamente tag sobre commit já validado em homologação | `v1.0.0` |

- O workflow [`.github/workflows/deploy.yml`](./.github/workflows/deploy.yml) recusa qualquer commit que não pertença ao `main` (`git merge-base --is-ancestor`).
- Cada execução gera o artefato imutável **`deploy-manifest.json`** (retido por 30 dias no GitHub Actions) registrando `commit_sha`, `tag`, `ambiente`, `ultima_migracao` (`V1..Vn`) e `gerado_em_utc`.
- No ambiente de destino, a variável `VERSAO_APP` recebe a mesma tag ou commit SHA para confirmação em tempo de execução.

---

## 2. Pré-requisitos e Segredos (Sem Credenciais no Repositório)

Antes da primeira implantação de um ambiente, o operador deve confirmar:

1. **Acesso ao repositório GitHub** com permissão para disparar Actions e aprovar os *GitHub Environments* (`homologacao` e `producao`).
2. **Blueprint provisionado no Render** a partir de [`render.yaml`](./render.yaml) (PostgreSQL 17 `eventfy-db`, Web Service `eventfy-api` com `autoDeploy: false` e disco persistente montado em `/var/data/eventfy/uploads`).
3. **Variáveis de runtime configuradas exclusivamente no painel do Render** (isoladas por ambiente — nunca reutilizar segredos de desenvolvimento em homologação ou produção):

| Variável (Render) | Obrigatória | Valor esperado / Regra |
|---|:---:|---|
| `URL_DO_BANCO` | Sim | Injetada automaticamente via `fromDatabase` (rede privada interna do PostgreSQL 17) |
| `CHAVE_SECRETA_JWT` | Sim | Segredo aleatório exclusivo do ambiente com **>= 32 caracteres** (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) |
| `LOCAL_DOS_ARQUIVOS` | Sim | `/var/data/eventfy/uploads` (mesmo `mountPath` do Persistent Disk) |
| `AMBIENTE` | Sim | `homologacao` ou `producao` |
| `VERSAO_APP` | Sim | Tag exata (`v1.0.0`) em produção ou SHA/tag candidata em homologação |
| `DURACAO_TOKEN_MINUTOS` | Não | `30` (padrão) |
| `NIVEL_LOG` | Não | `INFO` (nunca registrar senhas, tokens ou dados pessoais) |
| `CORS_ORIGINS` | Sim | Origem HTTPS exata do frontend do ambiente |

4. **Segredos do GitHub Environment** (`Settings -> Environments -> homologacao / producao`):

| Secret (GitHub Actions) | Finalidade |
|---|---|
| `RENDER_DEPLOY_HOOK_URL` | URL do *Deploy Hook* do serviço Render daquele ambiente (nunca impressa em logs) |
| `APP_HEALTH_URL` | URL pública completa do health check (ex.: `https://eventfy-api.onrender.com/api/health`) |

> Nenhum segredo real deve ser gravado em `.env.example`, `render.yaml`, `OPERACAO.md` ou logs do pipeline.

---

## 3. Ordem Obrigatória de Implantação

Build, configuração, arquivos, migrações e verificação de saúde executam sempre na mesma ordem sequencial. Se qualquer etapa falhar, o processo é interrompido imediatamente.

```text
1. Build ──▶ 2. Configuração (fail-fast) ──▶ 3. Arquivos/Storage ──▶ 4. Migrações SQL ──▶ 5. Start & Health Check
```

| Ordem | Etapa | Comando / Mecanismo | Onde executa | Critério de avanço |
|:---:|---|---|---|---|
| **1** | **Build** | `python -m pip install --upgrade pip && pip install -r requirements.txt && python -m compileall -q api scripts` | GitHub Actions (`validar-artefato`) e Render (`buildCommand`) | Dependências instaladas e bytecode compilado sem erros |
| **2** | **Configuração (fail-fast)** | `python scripts/deploy_preflight.py --check-config --check-blueprint render.yaml` | GitHub Actions (pré-voo) e Render (`preDeployCommand`) | Todas as variáveis obrigatórias presentes, sem placeholders e `CHAVE_SECRETA_JWT >= 32` caracteres |
| **3** | **Arquivos e armazenamento** | `python scripts/deploy_preflight.py --ensure-storage` | Render (`preDeployCommand`) sobre o disco `/var/data/eventfy/uploads` | Diretório `LOCAL_DOS_ARQUIVOS` montado e validado com teste de escrita |
| **4** | **Migrações de banco** | `python scripts/db_setup.py` | GitHub Actions (teste idempotente x2 em Postgres 17 efêmero) e Render (`preDeployCommand`) | Migrações `V1..Vn` aplicadas em transações individuais com checksum SHA-256 conferido em `public.schema_migrations` |
| **5** | **Inicialização e Health Check** | `python -m uvicorn eventfy_api.main:app --app-dir api --host 0.0.0.0 --port $PORT` + probe `GET /api/health` | Render (`startCommand` + `healthCheckPath`) e GitHub Actions (`implantar`) | HTTP `200` com `{"status": "ok"}` antes e depois da troca de tráfego |

---

## 4. Passo a Passo Repetível (Executável por Outra Pessoa)

Qualquer integrante da equipe pode repetir o processo abaixo sem conhecimento tácito prévio.

### 4.1 Implantação em Homologação (via GitHub Actions)

1. Confirme que o commit desejado já está integrado na branch `main` com o check **`ci`** verde:
   ```sh
   git fetch origin
   git log -n 5 --oneline origin/main
   ```
2. Copie o **SHA completo (40 caracteres)** do commit alvo (`git rev-parse origin/main`).
3. No GitHub, acesse **Actions -> `Deploy Repetivel (EVT-35)` -> `Run workflow`**:
   - **`ambiente`:** `homologacao`
   - **`referencia`:** cole o SHA completo do passo 2
   - **`executar_deploy`:** marque `false` na primeira execução se desejar apenas validar build + migrações + testes + manifesto (*dry-run*), ou `true` para publicar em homologação.
4. Aguarde a conclusão dos jobs **`validar-artefato`** e **`implantar`**.
5. Baixe o artefato **`deploy-manifest-homologacao-<sha>`** anexado ao run e confira `GET <APP_HEALTH_URL>` retornando `200 {"status": "ok"}`.
6. Execute o roteiro rápido de fumaça em homologação (catálogo `GET /api/servicos`, login com conta de demonstração e criação/consulta de reserva sintética).

### 4.2 Promoção para Produção (via Tag SemVer Anotada)

Somente promova um commit já aprovado em homologação:

1. Garanta que seu `main` local está exatamente igual ao `origin/main`:
   ```sh
   git checkout main
   git pull --ff-only origin main
   ```
2. Crie uma **tag SemVer anotada** apontando para o commit aprovado e publique-a:
   ```sh
   git tag -a v1.0.0 -m "Release v1.0.0 - EventFy"
   git push origin v1.0.0
   ```
3. Antes de disparar (ou no painel do Render), atualize `VERSAO_APP=v1.0.0` no ambiente de produção do Render caso a variável não seja gerida pelo hook.
4. O push da tag `v*.*.*` dispara automaticamente o workflow **`Deploy Repetivel (EVT-35)`**:
   - valida que a tag aponta para um commit do `main`;
   - executa build, `deploy_preflight.py`, migrações idempotentes (2x) e suíte `pytest` em PostgreSQL 17 isolado;
   - gera o `deploy-manifest.json`;
   - aguarda aprovação do GitHub Environment `producao` (quando habilitada) e aciona o deploy no Render;
   - verifica `GET /api/health` até receber `200 {"status": "ok"}`.
5. Caso prefira disparo manual para reimplantar uma tag existente, execute **Actions -> `Deploy Repetivel (EVT-35)` -> `Run workflow`** com `ambiente: producao`, `referencia: v1.0.0` e `executar_deploy: true`.

### 4.3 Reprodução Manual / Local do Mesmo Procedimento (Sem GitHub Actions)

Para repetir exatamente a mesma sequência em máquina local (Linux, macOS ou Windows) ou durante ensaio supervisionado:

```sh
# 1. Fixar o artefato exato (commit ou tag no main)
git fetch origin --tags
git checkout --detach v1.0.0

# 2. Build e instalacao de dependencias
python -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m compileall -q api scripts

# 3. Validacao fail-fast de configuracao e diretorio de anexos
# (carregue as variaveis do ambiente alvo antes deste comando)
.venv/bin/python scripts/deploy_preflight.py \
  --check-config \
  --ensure-storage \
  --check-blueprint render.yaml

# 4. Migracoes transacionais com verificacao de checksum SHA-256
.venv/bin/python scripts/db_setup.py

# 5. Inicializacao e verificacao de saude
.venv/bin/python -m uvicorn eventfy_api.main:app --app-dir api --host 0.0.0.0 --port 8000
# Em outro terminal:
curl -fsS http://127.0.0.1:8000/api/health
```

> No Windows PowerShell, substitua `.venv/bin/python` por `.\.venv\Scripts\python.exe`.

---

## 5. Proteção Contra Configuração Parcial e Plano de Falha / Rollback

O procedimento foi estruturado para ser **atômico do ponto de vista de tráfego em produção** (*zero partial configuration*):

1. **Validação antes de tocar produção:** build, validação de configuração, migrações e testes rodam primeiro no GitHub Actions sobre PostgreSQL 17 efêmero. Se falhar, o webhook de produção nem é chamado.
2. **Fail-fast antes da troca de tráfego:** no Render, `preDeployCommand` valida todas as variáveis obrigatórias (`deploy_preflight.py --check-config`), o volume de anexos (`--ensure-storage`) e as migrações (`scripts/db_setup.py`) **antes** de subir a nova instância. Além disso, `api/eventfy_api/config.py` (`Settings`) recusa iniciar a aplicação se `URL_DO_BANCO` ou `CHAVE_SECRETA_JWT` estiverem ausentes ou inválidos.
3. **Migrações transacionais por arquivo:** `scripts/db_setup.py` executa cada arquivo `V<n>__*.sql` dentro de uma transação (`with connection.transaction():`) junto com o registro em `public.schema_migrations`. Se um comando SQL falhar, o PostgreSQL desfaz integralmente aquela migração e o Render aborta o release mantendo a versão anterior ativa.
4. **Health check obrigatório antes da virada de tráfego:** o Render só direciona requisições para a nova instância após `GET /api/health` responder `200 OK`.

### 5.1 Matriz de Falha e Recuperação

| Ponto da falha | Estado da produção | Ação imediata de recuperação |
|---|---|---|
| **Etapa 1 — Build ou testes (`validar-artefato`)** | **Intacta** (deploy nem é acionado) | Corrigir em nova branch via PR para o `main` e criar nova tag/commit. |
| **Etapa 2 — Variável ausente ou segredo inválido (`deploy_preflight.py`)** | **Intacta** (`preDeployCommand` falha antes do start) | Corrigir a variável no painel do Render (ou GitHub Environment) e reexecutar a mesma tag. |
| **Etapa 3 — Disco `/var/data/eventfy/uploads` sem montagem/escrita** | **Intacta** (`preDeployCommand` falha antes do start) | Conferir anexo do Persistent Disk no serviço Render e reexecutar o deploy. |
| **Etapa 4 — Falha ou checksum divergente em migração SQL** | **Intacta** (transação revertida; versão anterior continua recebendo tráfego) | Nunca editar migração já aplicada; corrigir em nova migração `V<n+1>__*.sql` (ou restaurar backup pré-deploy conforme `docs/DATABASE.md` / `EVT-36`). |
| **Etapa 5 — Falha no `/api/health` após start** | **Intacta** (Render cancela a troca de tráfego e mantém a instância anterior ativa) | Inspecionar logs estruturados do serviço; se houve alteração de código já promovida, executar rollback no Render selecionando o deploy da tag anterior estável (ex.: `v1.0.0`). |

### 5.2 Regra de compatibilidade para rollback seguro

- Todas as migrações de esquema devem seguir o padrão **expand-contract** (aditivas primeiro: adicionar colunas anuláveis ou novas tabelas antes de remover colunas antigas em uma release posterior), garantindo que a versão anterior da API continue operando corretamente caso seja necessário reverter o código.
- Antes de aplicar qualquer migração em produção, registrar um ponto de backup do banco conforme [`docs/DATABASE.md`](./docs/DATABASE.md) (e scripts de backup/restore da `EVT-36`).

---

## 6. Checklist de Registro de Implantação (Evidência Operacional)

Ao concluir uma implantação em homologação ou produção, o operador preenche e registra o resumo abaixo na issue ou release correspondente:

| Campo | Registro |
|---|---|
| Data e hora (UTC / BRT) | `YYYY-MM-DD HH:MM` |
| Operador responsável | `@usuario-github` |
| Ambiente alvo | `homologacao` \| `producao` |
| Tag / Commit SHA implantado | `vX.Y.Z` (`<sha-40-chars>`) |
| Última migração aplicada | `V<n>` (confirmada em `public.schema_migrations`) |
| Run do GitHub Actions | Link do run `Deploy Repetivel (EVT-35)` + artefato `deploy-manifest.json` |
| Resultado de `GET /api/health` | `HTTP 200 {"status": "ok"}` |
| Observações / incidente | Nenhum (ou link da issue aberta) |
