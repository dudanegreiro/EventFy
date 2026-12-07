# Manual de operação do EventFy

Este manual orienta quem precisa operar o EventFy sem conhecer o código: instalar, iniciar, verificar, parar, fazer backup, restaurar, atualizar a versão, tratar um incidente e encerrar o sistema com segurança. Origem: EVT-39 (#59), conforme o capítulo 14.

**Situação descrita:** operação local em Windows com PowerShell e Python 3.14 (ensaio completo em 01/12 e repetido em 02/12 no commit `0432bea`, seção 12.1) e procedimento repetível de implantação em nuvem no Render ([seção 8.3](#83-procedimento-repetível-de-implantação-em-nuvem-evt-35--55)). O que depende de trabalho em andamento está marcado como **Pendente** e reunido na seção 12.

Documentos relacionados: [`README.md`](../README.md) (visão geral), [`DATABASE.md`](./DATABASE.md) (banco), [`API.md`](./API.md) (rotas e códigos de erro), [`AMBIENTES.md`](./AMBIENTES.md) (ambientes dev/homolog/prod), [`PLATAFORMA-IMPLANTACAO.md`](./PLATAFORMA-IMPLANTACAO.md) (`ADR-05` / Render), [`ARQUITETURA.md`](../ARQUITETURA.md) (decisões) e [`DADOS-PESSOAIS.md`](./../DADOS-PESSOAIS.md) (tratamento de dados).

## 1. Como usar este manual

- Os comandos são de **PowerShell** e devem ser executados **na raiz do repositório**, salvo indicação contrária.
- Valores entre `<` e `>` devem ser substituídos pelos do ambiente. Nunca digite uma senha ou chave real em um arquivo versionado.
- Cada passo traz um **Resultado esperado**. Se o resultado for diferente, não prossiga: procure o sintoma na seção 9.

## 2. Componentes, serviços e portas

| Componente | O que é | Porta | Como saber que está no ar |
|---|---|---|---|
| **PostgreSQL 17** | Banco de dados relacional, com as extensões `btree_gist` e `pgcrypto` | 5432 | `psql -h 127.0.0.1 -U <usuário> -d <banco> -c "SELECT 1"` retorna uma linha |
| **API EventFy** | FastAPI executada pelo Uvicorn | 8000 | `GET /api/health` responde `200` com `"status": "ok"`, `"database": "ok"`, `"version"` e `"environment"` (`503` se o banco cair) |
| **Interface** | Arquivos estáticos da pasta `prototipo/`, servidos por `python -m http.server` | 5500 | A página inicial abre em `http://127.0.0.1:5500/` |
| **Anexos** | Arquivos enviados pelos prestadores, gravados em disco | — | A pasta `LOCAL_DOS_ARQUIVOS` existe e é gravável |

**O que o `GET /api/health` informa.** Desde a `EVT-37` (`#57`), ele consulta o banco a cada chamada e devolve a situação, a versão (`VERSAO_APP`) e o ambiente (`AMBIENTE`), além do cabeçalho `X-Request-ID`:

| Resposta | Significado |
|---|---|
| `200` com `"status": "ok"` e `"database": "ok"` | A API está no ar e consegue falar com o banco |
| `503` com `"status": "degraded"` e `"database": "unavailable"` | A API está no ar, mas não alcança o banco: banco parado, endereço errado ou senha errada no `URL_DO_BANCO` |
| `500` com `"code": "INTERNAL_ERROR"` | A configuração é inválida, por exemplo `CHAVE_SECRETA_JWT` curta ou ausente |

O health check não prova que o login funciona. A verificação completa continua sendo a de três níveis da seção 6.2.

**Origens aceitas pela API (CORS).** A API lê a variável `CORS_ORIGINS` (lista separada por vírgula). O padrão local aceita `http://localhost` e `http://127.0.0.1` nas portas **5500** e **5173**; abrir `index.html` diretamente (`file://`) não funciona. Para demonstração contra ambiente público mantendo a interface local (`#65`), inclua a origem local em `CORS_ORIGINS` ou configure `window.EVENTFY_API_URL` apontando para a URL pública da API.

**Expiração automática de reservas.** Não há processo agendado integrado ao `main` (Pendente, seção 12). Hoje o prazo de 48 horas é verificado quando a reserva é consultada ou alterada, e um administrador pode acionar uma varredura com `POST /api/jobs/reservas/expiracoes`.

## 3. Requisitos e dependências

| Item | Versão | Observação |
|---|---|---|
| Sistema | Windows com PowerShell 5.1 ou superior | Os scripts `.ps1` são de PowerShell. Em Linux ou macOS, use os comandos equivalentes do `README.md` |
| Python | 3.14 | Conferir com `py -3.14 --version` |
| PostgreSQL | 17, com `psql`, `createdb`, `pg_dump` e `pg_restore` no `PATH` | No Windows: `$env:Path += ';C:\Program Files\PostgreSQL\17\bin'` |
| Git | Qualquer versão recente | Para obter o código e trocar de versão |
| Navegador | Qualquer versão atual | Para usar a interface |

**Bibliotecas Python.** `requirements.txt` lista as dependências de execução: `fastapi`, `python-multipart`, `psycopg[binary]`, `pydantic-settings`, `PyJWT` e `uvicorn[standard]`. No ensaio desta versão, a instalação deixou 26 pacotes. `requirements-dev.txt` acrescenta `httpx`, `pytest`, `pytest-cov` e `ruff`, necessários só para testes e verificação de qualidade e desnecessários em operação.

## 4. Variáveis de ambiente

As variáveis ficam no arquivo `.env`, na raiz. O arquivo **nunca** vai para o Git (já está no `.gitignore`); o modelo é `.env.example`.

| Variável | Obrigatória | Padrão | Descrição |
|---|---|---|---|
| `URL_DO_BANCO` | Sim | — | `postgresql://<usuário>:<senha>@<servidor>:5432/<banco>`. Caracteres reservados da senha devem ser codificados (`@` vira `%40`) |
| `CHAVE_SECRETA_JWT` | Sim | — | Segredo que assina os tokens de sessão. Mínimo de 32 caracteres e não pode começar com `GERAR_` |
| `DURACAO_TOKEN_MINUTOS` | Não | `30` | Validade de cada sessão, em minutos |
| `LOCAL_DOS_ARQUIVOS` | Não | `./uploads` | Pasta dos anexos |
| `AMBIENTE` | Não | `desenvolvimento` | Nome do ambiente mostrado pelo health check (`desenvolvimento`, `homologacao` ou `producao`, conforme [`AMBIENTES.md`](./AMBIENTES.md)) |
| `VERSAO_APP` | Não | `1.0.0` | Versão mostrada pelo health check e pela documentação interativa (`/docs`) |
| `NIVEL_LOG` | Não | `INFO` | Nível mínimo dos logs: `DEBUG`, `INFO`, `WARNING`, `ERROR` ou `CRITICAL` |

`VERSAO_APP` e `NIVEL_LOG` só valem quando a API é iniciada com `--env-file .env`, como na seção 6.1, ou quando estão definidas no ambiente do sistema. Sem isso, o log fica em `INFO` e o `/docs` mostra `1.0.0`, mesmo que o `.env` diga outra coisa.

**Gerar a chave:**

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Resultado esperado: uma linha de 64 caracteres. Copie-a para `CHAVE_SECRETA_JWT` sem aspas.

**Variáveis dos scripts do banco** (opcionais): `PGHOST`, `PGPORT`, `PGUSER` e `PGPASSWORD`. Use `PGPASSWORD` na sessão do terminal ou um arquivo `pgpass`; **não** passe a senha como argumento de comando.

**Variável só de teste:** `TEST_DATABASE_URL`. A suíte de testes **apaga e recria o schema inteiro** do banco indicado. Nunca aponte para um banco com dados reais.

## 5. Instalação inicial

1. **Obter o código:**

   ```powershell
   git clone https://github.com/dudanegreiro/EventFy.git
   cd EventFy
   ```

2. **Criar o ambiente virtual e instalar as dependências de execução:**

   ```powershell
   py -3.14 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

   Resultado esperado: instalação sem erro, em cerca de meio minuto.

3. **Criar o usuário e o banco** (uma vez; o administrador do PostgreSQL costuma se chamar `postgres`):

   ```powershell
   createuser -h 127.0.0.1 -U postgres --pwprompt eventfy_dev
   createdb -h 127.0.0.1 -U postgres --owner=eventfy_dev eventfy
   ```

   O proprietário do banco precisa poder criar as extensões `btree_gist` e `pgcrypto` (ambas são extensões confiáveis a partir do PostgreSQL 13).

4. **Criar o `.env`:** copie `.env.example` para `.env` e preencha `URL_DO_BANCO` e `CHAVE_SECRETA_JWT` (seção 4).

5. **Aplicar as migrações:**

   ```powershell
   $env:PGPASSWORD = '<senha do usuário eventfy_dev>'
   .\scripts\db-setup.ps1 -Username eventfy_dev
   ```

   Resultado esperado, em um banco vazio: uma linha `Migracao V<n> aplicada` para cada arquivo de `db/migrations/` e, no fim, `Banco 'eventfy' pronto.` Na versão `v1.0.0`, as migrações são V1 a V9; o banco fica com 3 usuários, 1 serviço e 3 reservas de demonstração. O comando pode ser repetido: versões já aplicadas aparecem como `ja aplicada`.

6. **Iniciar e verificar** conforme as seções 6.1 e 6.2.

## 6. Operação diária

### 6.1 Iniciar

Em um terminal, para a **API**:

```powershell
.\.venv\Scripts\python.exe -m uvicorn eventfy_api.main:app --app-dir api --env-file .env
```

Não use `--reload` em operação; ele serve ao desenvolvimento. Resultado esperado: a linha `Uvicorn running on http://127.0.0.1:8000`.

Em outro terminal, para a **interface**:

```powershell
.\.venv\Scripts\python.exe -m http.server 5500 --bind 127.0.0.1 --directory prototipo
```

### 6.2 Verificar (três níveis)

```powershell
# 1. A API responde e alcança o banco
Invoke-RestMethod http://127.0.0.1:8000/api/health

# 2. A API consegue ler o banco
Invoke-RestMethod http://127.0.0.1:8000/api/servicos

# 3. Autenticação funciona (em banco de demonstração; ver DATABASE.md)
$corpo = @{ email = 'organizador.demo@eventfy.local'; senha = '<senha de demonstração>' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/auth/login -ContentType 'application/json' -Body $corpo
```

Resultado esperado: o nível 1 devolve `status: ok`, `database: ok`, a versão e o ambiente; o nível 2 devolve a lista de serviços (um serviço no banco de demonstração); o nível 3 devolve um `access_token`. Se o nível 1 der `503` ou `500`, veja o que cada resposta significa na seção 2 e o sintoma na seção 9. A documentação interativa fica em `http://127.0.0.1:8000/docs`.

### 6.3 Parar

No terminal da API, pressione `Ctrl+C`. Se o processo estiver em segundo plano, localize e encerre:

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen | Select-Object OwningProcess
Stop-Process -Id <número do processo>
```

Para conferir, repita o primeiro comando: ele não deve listar nada. A interface (porta 5500) é parada da mesma forma.

### 6.4 Reiniciar

Pare (6.3) e inicie (6.1). A troca da `CHAVE_SECRETA_JWT` **invalida todas as sessões abertas**: quem estava autenticado recebe `401` e precisa entrar de novo.

### 6.5 Logs

A API escreve uma linha JSON por evento na saída de erro do processo, junto com as mensagens do próprio Uvicorn. Para guardá-las em arquivo:

```powershell
.\.venv\Scripts\python.exe -m uvicorn eventfy_api.main:app --app-dir api --env-file .env 2>&1 | Tee-Object -FilePath eventfy-api.log
```

Cada linha JSON tem `timestamp`, `component`, `level`, `request_id` e `message`, e as requisições trazem também `method`, `path`, `status_code` e `duration_ms`. E-mails, senhas, tokens e a senha do `URL_DO_BANCO` são mascarados antes de serem gravados.

- **Seguir um erro:** toda resposta da API leva o cabeçalho `X-Request-ID`. Anote esse valor e procure no log: `Select-String -Path eventfy-api.log -Pattern '<X-Request-ID>'`.
- **Achar os alertas:** os erros críticos (banco inacessível no health check e erro interno não tratado) saem com nível `CRITICAL` e `"alert": true`: `Select-String -Path eventfy-api.log -Pattern '"alert": true'`.
- **Nível de detalhe:** controlado por `NIVEL_LOG` (seção 4).

Os erros `500` também trazem o rastreamento completo, que pode conter dados de requisições. Não publique esse arquivo.

## 7. Banco de dados: migrações, backup e restauração

### 7.1 Migrações

O script `scripts\db-setup.ps1` aplica, em ordem, as migrações pendentes de `db/migrations/`, cada uma em sua própria transação, e registra o resultado e uma soma de verificação em `schema_migrations`. Regras:

- **Não edite uma migração já aplicada:** a soma de verificação acusa a alteração.
- **Duas migrações não podem ter o mesmo número.** O script recusa com `Ha versoes de migracao duplicadas`. Quem integrar por último deve renumerar a sua para o próximo número livre.
- Para conferir o que foi aplicado: `psql -d eventfy -c "SELECT version, applied_at FROM schema_migrations ORDER BY version;"`

### 7.2 Backup

Antes de **toda** atualização de versão e de toda restauração, e com a periodicidade que o responsável definir para o ambiente com dados reais (Pendente, seção 12):

```powershell
$env:PGPASSWORD = '<senha>'
pg_dump -h 127.0.0.1 -U eventfy_dev -d eventfy --format=custom --no-owner --no-privileges --file "<pasta>\eventfy-AAAAMMDD-HHMM.dump"
pg_restore --list "<pasta>\eventfy-AAAAMMDD-HHMM.dump" | Select-String "TABLE DATA"
```

Resultado esperado: o primeiro comando termina sem mensagem, e o segundo lista as tabelas com dados (`usuario`, `evento`, `servico`, `reserva` e as demais).

**Cuidados.** O arquivo contém e-mails e hashes de senha, que são dados pessoais: guarde-o **fora do repositório**, em pasta com acesso restrito, e não o envie por canais abertos. O `.gitignore` bloqueia a pasta `backups/` e os arquivos `*.dump`. O script `scripts\backup-db.ps1` faz o mesmo backup; o exemplo de [`DATABASE.md`](./DATABASE.md) grava em `backups/`.

### 7.3 Restauração segura

Use este procedimento para voltar o banco ao estado de um backup. **Ele apaga tudo o que está no banco atual.**

1. Pare a API (6.3).
2. Faça um backup do estado atual (7.2), mesmo que esteja com defeito: ele é a única forma de desfazer.
3. Zere o schema e restaure **sem** a opção `--clean`:

   ```powershell
   psql -h 127.0.0.1 -U eventfy_dev -d eventfy -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
   pg_restore -h 127.0.0.1 -U eventfy_dev -d eventfy --no-owner --no-privileges --exit-on-error "<pasta>\eventfy-AAAAMMDD-HHMM.dump"
   ```

4. Inicie a API e execute a verificação em três níveis (6.2).

Resultado esperado: o segundo comando termina com código `0`, sem mensagem. No ensaio, o banco restaurado ficou com os mesmos dados do backup, tabela por tabela, e sem nenhuma tabela criada depois dele.

**Não use `pg_restore --clean`** sobre um banco que passou por uma migração mais nova. Se a versão nova criou uma tabela ligada a uma tabela antiga por chave estrangeira, a restauração falha com `não é possível remover restrição ... porque outros objetos dependem dele` e o banco fica na versão nova.

### 7.4 Dados de demonstração

O banco `eventfy_demo` pode ser reposto com `.\scripts\restore-demo-data.ps1 -Confirm`, que só aceita bancos com esse nome. As contas de demonstração e a senha pública estão em [`DATABASE.md`](./DATABASE.md) e **não devem existir em um ambiente com dados reais**.

## 8. Atualização de versão e retorno

### 8.1 Atualizar

1. Avise quem usa o sistema e escolha um horário de pouco uso.
2. Faça o backup (7.2) e anote o nome do arquivo.
3. Pare a API (6.3).
4. Troque o código para a versão desejada:

   ```powershell
   git fetch --tags
   git checkout <tag ou commit>
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

5. Aplique as migrações: `.\scripts\db-setup.ps1 -Username eventfy_dev`.
6. Inicie a API (6.1) e verifique em três níveis (6.2).
7. Registre a versão implantada, a data e o responsável.

### 8.2 Retornar à versão anterior (rollback)

1. Pare a API (6.3).
2. Volte o código: `git checkout <tag ou commit anterior>` e reinstale as dependências com `pip install -r requirements.txt`.
3. Se a versão nova aplicou migrações, restaure o backup feito em 8.1 pelo procedimento da seção 7.3. **Os dados criados depois do backup serão perdidos**; avalie isso antes de decidir.
4. Inicie a API e verifique (6.2).

### 8.3 Procedimento repetível de implantação em nuvem (EVT-35 / #55)

Este procedimento automatiza e padroniza a publicação do EventFy em **homologação** e **produção** no **Render** ([`PLATAFORMA-IMPLANTACAO.md`](./PLATAFORMA-IMPLANTACAO.md), `ADR-05`), usando [`render.yaml`](../render.yaml), [`.github/workflows/deploy.yml`](../.github/workflows/deploy.yml), [`scripts/deploy_preflight.py`](../scripts/deploy_preflight.py) e [`scripts/db_setup.py`](../scripts/db_setup.py). O arquivo [`OPERACAO.md`](../OPERACAO.md) na raiz redireciona diretamente para esta seção para manter um único manual operacional.

#### Identificação exata do artefato implantado

| Ambiente | Identificador obrigatório | Origem permitida | Conferência automática |
|---|---|---|---|
| **Homologação** | Commit SHA completo (40 caracteres) no `main` | Exclusivamente commits ancestrais de `origin/main` | `git merge-base --is-ancestor`, manifesto `deploy-manifest.json` e `version` em `/api/health` |
| **Produção** | **Tag SemVer anotada `vX.Y.Z`** no `main` | Tag sobre commit validado em homologação | API Render com `"commitId": COMMIT_SHA` + verificação estrita `payload.version == EXPECTED_VERSION` em `/api/health` |

> **Atenção à tag `v1.0.0` (#64 / #65):** caso já exista uma tag `v1.0.0` antiga no remoto apontando para commit anterior ao corte final, recrie/mova a tag somente no fechamento da release (`#64`) para garantir que o gatilho `v*.*.*` publique exatamente o artefato final.

#### Pré-requisitos e segredos (sem credenciais no repositório)

1. **Blueprint no Render (`render.yaml`):** PostgreSQL 17 (`eventfy-db`), Web Service (`eventfy-api`, `autoDeploy: false`) e disco persistente em `/var/data/eventfy/uploads`. Em homologação, use `plan: starter` sempre que validar persistência de anexos (`LOCAL_DOS_ARQUIVOS`) ou camada gratuita para ensaios sem disco persistente.
2. **Variáveis no cofre do Render (nunca versionadas):** `URL_DO_BANCO` (`fromDatabase`), `CHAVE_SECRETA_JWT` (>= 32 caracteres aleatórios exclusivos do ambiente), `LOCAL_DOS_ARQUIVOS=/var/data/eventfy/uploads`, `AMBIENTE` (`homologacao` \| `producao`), `VERSAO_APP` (exatamente a tag `vX.Y.Z` ou SHA alvo), `DURACAO_TOKEN_MINUTOS=30`, `NIVEL_LOG=INFO` e `CORS_ORIGINS` (origens HTTPS/locais separadas por vírgula).
3. **Secrets do GitHub Environment (`homologacao` e `producao`):**
   - `RENDER_API_KEY` e `RENDER_SERVICE_ID` (preferencial: dispara o deploy exatamente para `commitId = COMMIT_SHA`), ou `RENDER_DEPLOY_HOOK_URL` (fallback validado pela verificação estrita de `version` na Etapa 5);
   - `APP_HEALTH_URL` (URL pública do `/api/health`, ex.: `https://eventfy-api.onrender.com/api/health`).
4. **Frontend na demonstração (`#65`):** como `render.yaml` publica a API e os arquivos estáticos em `prototipo/` são servidos localmente ou em host estático separado, configure `window.EVENTFY_API_URL` apontando para a URL pública da API e inclua a origem da interface em `CORS_ORIGINS`.

#### Ordem obrigatória de implantação (zero configuração parcial)

```text
1. Build ──▶ 2. Configuração (fail-fast) ──▶ 3. Arquivos/Storage ──▶ 4. Migrações SQL ──▶ 5. Start & Health/Versão
```

1. **Build:** `python -m pip install --upgrade pip && pip install -r requirements.txt && python -m compileall -q api scripts`.
2. **Configuração fail-fast:** `python scripts/deploy_preflight.py --check-config --check-blueprint render.yaml` valida variáveis obrigatórias, rejeita placeholders e bloqueia `CHAVE_SECRETA_JWT < 32` caracteres antes de qualquer alteração.
3. **Arquivos e armazenamento:** `python scripts/deploy_preflight.py --ensure-storage` confirma montagem e permissão de escrita em `LOCAL_DOS_ARQUIVOS` (`/var/data/eventfy/uploads`).
4. **Migrações SQL transacionais:** `python scripts/db_setup.py` aplica `V1..Vn` em transações individuais com checksum SHA-256 em `public.schema_migrations` (no CI pré-deploy roda **duas vezes** em PostgreSQL 17 efêmero para provar idempotência).
5. **Inicialização, deploy por commit e verificação:** o Render só troca o tráfego após `healthCheckPath: /api/health` responder `200`, e o workflow `.github/workflows/deploy.yml` confere `status == "ok"`, `database == "ok"` **e** `version == EXPECTED_VERSION` (pegando tanto deploy do commit errado quanto esquecimento de `VERSAO_APP`).

Se qualquer etapa de 1 a 4 falhar, o processo aborta antes de tocar o tráfego de produção (produção permanece intacta na versão anterior, sem configuração parcial). Se a Etapa 5 falhar, a troca de tráfego é rejeitada ou o rollback segue a seção 8.2 e o padrão **expand-contract** das migrações.

#### Passo a passo repetível (executável por outra pessoa)

1. Confirme o commit desejado no `main` (`git fetch origin && git rev-parse origin/main`) com `CI` verde.
2. **Homologação (Actions):** abra **Actions -> `Deploy Repetivel (EVT-35)` -> `Run workflow`**, escolha `ambiente: homologacao`, cole o `commit SHA` em `referencia` e execute primeiro com `executar_deploy: false` (*dry-run*, gera `deploy-manifest.json`) ou `true` para publicar e validar `/api/health`.
3. **Produção (Tag SemVer após homologação aprovada):** ajuste `VERSAO_APP` no Render para `vX.Y.Z` (ex.: `v1.0.0`), crie e envie a tag anotada sobre o commit do `main`:
   ```sh
   git tag -a v1.0.0 -m "Release v1.0.0 - EventFy"
   git push origin v1.0.0
   ```
4. **Reprodução local equivalente (mesma ordem):**
   ```sh
   python scripts/deploy_preflight.py --check-config --ensure-storage --check-blueprint render.yaml
   python scripts/db_setup.py
   python -m uvicorn eventfy_api.main:app --app-dir api --host 0.0.0.0 --port 8000
   ```

#### Registro de evidência operacional

Ao concluir uma publicação, registre: data/hora UTC, operador (`@github`), ambiente (`homologacao` \| `producao`), tag/commit SHA exato, última migração aplicada (`V<n>`), link do run `Deploy Repetivel (EVT-35)` + artefato `deploy-manifest.json` e resposta completa de `GET /api/health`.

### 8.4 Implantação de demonstração no plano gratuito do Render (03/12/2026)

Para a review final, a aplicação foi publicada no plano gratuito do Render, sem o `render.yaml`. O blueprint usa planos pagos, disco persistente e comando de pré-deploy, que o plano gratuito não oferece. Os serviços foram criados pela API do Render, com a mesma configuração que se faria pelo painel:

| Serviço | Tipo e plano | Configuração |
|---|---|---|
| `eventfy-db` | PostgreSQL 17, gratuito, região Ohio | Banco `eventfy`, usuário `eventfy_app` |
| `eventfy-api` | Web Service Python, gratuito, região Ohio | Build: `pip install -r requirements.txt`. Start: `python scripts/db_setup.py && python -m uvicorn eventfy_api.main:app --app-dir api --host 0.0.0.0 --port $PORT`. Health check: `/api/health` |
| `eventfy` | Static Site | Build: `sed -i "s#http://127.0.0.1:8000#<URL da API>#" prototipo/js/api.js`. Diretório publicado: `prototipo` |

Variáveis da API, definidas só no Render: `URL_DO_BANCO` (conexão interna do `eventfy-db`), `CHAVE_SECRETA_JWT` (gerada com `secrets.token_urlsafe(48)` e nunca exibida), `AMBIENTE=producao`, `VERSAO_APP=v1.0.0` (igual ao nome da tag, que a Etapa 5 da seção 8.3 confere), `LOCAL_DOS_ARQUIVOS=/tmp/uploads`, `NIVEL_LOG=INFO`, `DURACAO_TOKEN_MINUTOS=30`, `PYTHON_VERSION=3.14.0` e `CORS_ORIGINS` com a URL do site.

Diferenças em relação à seção 8.3:

- As migrações rodam a cada início da API, e não no pré-deploy. O `db_setup.py` é idempotente, e a seção 8.3 já o executa duas vezes na validação.
- A publicação é feita pelo `deploy.yml` da seção 8.3, por tag `vX.Y.Z` ou pelo botão "Run workflow", com os segredos do Environment `producao` cadastrados em 03/12/2026 (`RENDER_API_KEY`, `RENDER_SERVICE_ID` e `APP_HEALTH_URL`). Os serviços foram ligados ao repositório pela URL pública, sem o aplicativo do Render no GitHub, então um merge no `main` não publica sozinho: só versões marcadas vão para produção.
- Os anexos ficam em `/tmp` e se perdem a cada deploy, porque não há disco persistente.
- A API hiberna depois de cerca de 15 minutos sem uso, e a primeira requisição pode levar até 1 minuto.
- Não há Cron Job, então a rotina agendada (#58) não roda no provedor. A expiração ao consultar continua valendo.

Evidência da publicação, em 03/12/2026: commit `e89eaa5` do `main`, migrações `V1` a `V9`. O `GET /api/health` respondeu `200` com `"status": "ok"`, `"version": "1.0.0"`, `"environment": "producao"` e `"database": "ok"`. A requisição de pré-voo de CORS a partir da origem do site foi aceita, o catálogo listou o serviço de demonstração e o login da conta `organizador.demo@eventfy.local` emitiu o token. O merge do PR #155 não gerou deploy automático, o que confirmou a limitação descrita acima.

Deploy pelo pipeline, em 03/12/2026: o `deploy.yml` da seção 8.3 validou a tag `v1.0.0`, publicou o commit `f025d20` pela API do Render e conferiu o `/api/health` (`"version": "v1.0.0"`, `"database": "ok"`). Run verde: https://github.com/dudanegreiro/EventFy/actions/runs/47101788281. Os runs anteriores, vermelhos, revelaram dois defeitos do workflow, corrigidos nos PRs #158 e #163 (`docs/RELEASE.md`).

**Endereços:** site `https://eventfy-g9yd.onrender.com`, API `https://eventfy-api-64th.onrender.com`. O banco gratuito expira em **02/01/2027**. Antes disso, faça o backup (seção 7.2, com a conexão externa) e decida entre migrar para um plano pago ou encerrar (seção 11).

**Monitoramento:** a produção tem duas verificações independentes, que consultam o `/api/health` a cada 5 minutos. Além de avisar se a API cair, as consultas mantêm a API acordada no plano gratuito.

- **Workflow `Monitoramento da producao`** (`.github/workflows/monitoramento-producao.yml`). O GitHub não garante a frequência de execuções agendadas e descarta muitas delas: com o agendamento `*/5`, entre 06 e 07/12/2026, ele rodou duas vezes em dez horas. Por isso, desde 07/12/2026, cada execução fica ativa por até 5 h 40 min e consulta a API a cada 5 minutos. Os disparos acontecem nos minutos 17 e 47 de cada hora, e basta um deles acontecer para cobrir o período. Se outra execução já estiver ativa há menos de 5 horas, a nova termina em segundos, sem erro. O run fica vermelho se a API não responder `ok` em três tentativas seguidas. O botão **Run workflow** inicia o monitoramento na hora.
- **Monitor externo no UptimeRobot** (plano gratuito, criado em 07/12/2026 e mantido pela Thalita). Ele acessa o `/api/health` a cada 5 minutos a partir de servidores próprios e avisa por e-mail se a API parar de responder. Ele tenta primeiro `HEAD`, que a API recusa com 405, e repete com `GET`, que responde 200.

O plano gratuito do Render oferece 750 horas de instância por mês, o que basta para manter só a API acordada o mês inteiro. Se as duas verificações pararem, a primeira requisição depois de 15 minutos sem uso leva de 30 a 60 segundos.

**Dados de demonstração publicados** (fictícios, mesma senha das contas de `docs/DATABASE.md`): além das três contas do seed, há os organizadores `marina.costa`, `rafael.lima` e `ana.souza` e os prestadores `sabores.cerrado`, `palmas.someluz`, `espaco.lagoazul`, `equipe.pronta`, `flor.jalapao` e `lente.viva`, todos `@eventfy.local`, com 15 serviços em 6 categorias, 6 eventos e reservas em todos os estados possíveis pela API. Eles foram criados pelas rotas públicas da API em 03/12/2026, e não por migração. Por isso não existem num banco local novo.

## 9. Incidentes: procedimento inicial

### 9.1 Passos gerais

1. **Registre** a hora, o sintoma, a mensagem exata e o `X-Request-ID` da resposta, se houver. Não altere nada antes de coletar o log (6.5).
2. **Verifique em três níveis** (6.2) para localizar a camada com problema.
3. **Procure o sintoma** na tabela abaixo.
4. Se houver risco aos dados, **pare a API e faça um backup** (7.2) antes de qualquer correção.
5. Se não resolver em uma hora ou se houver suspeita de vazamento, **acione** os responsáveis (seção 10).
6. Depois de resolver, **registre** o ocorrido em uma issue do repositório, com o rótulo `bug` ou `security`.

### 9.2 Sintomas, causas e ações

| Sintoma | Causa provável | Ação |
|---|---|---|
| Ao iniciar: `Invalid value for '--env-file': Path '.env' does not exist` | Falta o arquivo `.env` | Crie o `.env` a partir de `.env.example` (seção 5, passo 4) |
| `/api/health` dá `503` com `"database": "unavailable"`; o catálogo e o login dão `500` (com o banco parado, o `500` pode demorar cerca de 2 minutos) | Banco fora do ar, endereço errado ou senha errada no `URL_DO_BANCO` | Procure o alerta `database_unavailable` no log (6.5). Teste o banco com `psql -h 127.0.0.1 -U <usuário> -d <banco> -c "SELECT 1"` e confira o `URL_DO_BANCO` (seção 4) |
| `/api/health` e todas as rotas dão `500` com `INTERNAL_ERROR` | Configuração inválida, em geral `CHAVE_SECRETA_JWT` curta ou ausente | Procure o alerta `unhandled_exception` no log (6.5); o rastreamento logo abaixo cita a variável. Corrija o `.env` (seção 4) e reinicie (6.4) |
| Login responde `429` com `LOGIN_RATE_LIMITED`, mesmo com a senha certa | Cinco senhas erradas seguidas para o mesmo e-mail bloqueiam esse e-mail por 15 minutos (o cabeçalho `Retry-After` dá os segundos que faltam). As outras contas continuam entrando | Espere o prazo. Para liberar antes, depois de confirmar que a pessoa é a dona da conta: `psql -h 127.0.0.1 -U <usuário> -d <banco> -c "DELETE FROM public.tentativa_login WHERE email_digest = digest(lower(trim('<e-mail>')), 'sha256');"` (a resposta é `DELETE 1`) |
| Ao iniciar: `[Errno 10048] error while attempting to bind on address ('127.0.0.1', 8000)` | A porta 8000 já está em uso, em geral por outra instância (o texto que segue varia com o idioma do Windows) | Encerre o processo que usa a porta (seção 6.3) e inicie de novo |
| `401` para todos os usuários, de repente | A `CHAVE_SECRETA_JWT` foi trocada ou o token passou de 30 minutos | Esperado: peça que as pessoas entrem de novo |
| `Ha versoes de migracao duplicadas: V<n>` | Duas migrações com o mesmo número | Renumere a migração mais recente para o próximo número livre (7.1) |
| `A migracao V<n>__<nome>.sql foi alterada depois de aplicada. Crie uma nova migracao.` (o script termina com código 1) | Um arquivo de migração já aplicado foi editado | Restaure o arquivo original com `git checkout -- db/migrations`. Qualquer mudança entra em uma migração nova |
| Reservas vencidas continuam como pendentes | Não há processo agendado integrado (seção 2) | Um administrador aciona `POST /api/jobs/reservas/expiracoes`, ou a reserva é consultada |
| Dados apagados ou alterados por engano | Operação manual ou defeito | Pare a API e restaure o último backup (7.3) |
| Falha ao gravar anexos | Pasta `LOCAL_DOS_ARQUIVOS` inexistente, sem permissão ou sem espaço | Confira a pasta e o espaço livre (`Get-PSDrive`) |
| Suspeita de vazamento de chave, senha ou backup | Exposição de credenciais ou do arquivo `.dump` | Veja a seção 9.3 |

### 9.3 Suspeita de vazamento de credenciais

1. Gere uma nova `CHAVE_SECRETA_JWT` (seção 4), atualize o `.env` e reinicie a API (6.4). Isso **invalida todas as sessões**, o que impede o uso de tokens roubados.
2. Troque a senha do usuário do banco: `psql -U postgres -c "ALTER ROLE eventfy_dev PASSWORD '<nova senha>'"`, e atualize `URL_DO_BANCO` no `.env`.
3. Se um backup ou o `.env` foi exposto, trate como incidente de dados pessoais conforme a seção 6 de [`DADOS-PESSOAIS.md`](../DADOS-PESSOAIS.md) e avise os responsáveis (seção 10).
4. Registre o incidente (9.1, passo 6).

## 10. Contatos e responsabilidades

| Área | Responsável | GitHub | Acionar quando |
|---|---|---|---|
| Arquitetura, integração e implantação | Igor Anicezio Oliveira | [@IgorAnicezioOliveira](https://github.com/IgorAnicezioOliveira) | A API não inicia, problemas de ambiente, implantação ou rollback |
| Dados e backend | Gustavo Leite Bringel | [@GustavoBringel](https://github.com/GustavoBringel) | Banco, migrações, restauração ou erros `500` da API |
| Produto, requisitos e entrega | Eduarda Negreiro | [@dudanegreiro](https://github.com/dudanegreiro) | Dúvida sobre regra de negócio, escopo ou encerramento |
| Processos e qualidade | Thalita Teixeira Menezes | [@thalist](https://github.com/thalist) | Dúvida sobre este manual, testes ou registro de incidentes |
| Interface e experiência | José Guilherme Costa Oliveira | [@JoseGuilhermeCO](https://github.com/JoseGuilhermeCO) | Defeito nas telas |
| Docente responsável | Prof. Jackson Gomes de Souza | — | Decisão que afete a entrega da disciplina |

**Escalonamento:** o operador tenta o procedimento da seção 9; se não resolver em uma hora, aciona a área indicada; se houver suspeita de vazamento ou perda de dados, aciona imediatamente o responsável por arquitetura e o responsável por dados e backend.

**Canal e horário de atendimento.** O canal oficial é uma issue no repositório com o rótulo `operacao` (ou `bug`, se for defeito), mencionando o responsável da área na tabela acima. O atendimento é em dias úteis, das 8h às 18h, no horário de Palmas (UTC-3), com primeira resposta em até um dia útil. Suspeita de vazamento ou perda de dados não espera o horário: siga a seção 9.3 e acione imediatamente o responsável por arquitetura. Telefones e e-mails pessoais **não são registrados neste repositório público**; a equipe os informa ao operador por canal privado. Definido em 03/12/2026 pela responsável por processos e qualidade.

## 11. Encerramento seguro

Para desativar o sistema sem deixar dados ou credenciais expostos. A ordem importa: os comandos do banco exigem o PostgreSQL em execução, por isso ele é parado por último.

1. **Comunique** quem usa o sistema e defina a data e hora do encerramento.
2. **Faça o backup final** (7.2) e decida, com o responsável por produto, se ele será guardado ou descartado, conforme a retenção definida em [`DADOS-PESSOAIS.md`](../DADOS-PESSOAIS.md).
3. **Pare a interface e a API** (6.3) e confira que as portas 5500 e 8000 estão livres.
4. **Elimine os dados** que não precisam ser guardados: a pasta de anexos (`LOCAL_DOS_ARQUIVOS`), os arquivos `.dump` e, só depois da confirmação do responsável, o banco (`DROP DATABASE eventfy`). O usuário do banco só pode ser removido depois do banco que ele possui: `DROP ROLE eventfy_dev`.
5. **Revogue as credenciais** que sobrarem: apague o `.env`, descarte a `CHAVE_SECRETA_JWT` e, se o usuário do banco for mantido, troque a senha dele (`ALTER ROLE eventfy_dev PASSWORD '<valor aleatório>'`).
6. **Pare o PostgreSQL**, com o PowerShell como administrador. O nome do serviço pode variar; no instalador padrão é `postgresql-x64-17`: `Stop-Service postgresql-x64-17`.
7. **Na publicação de demonstração no Render (seção 8.4)**, faça também: o backup final do banco gratuito pelo painel ou por `pg_dump` com a conexão externa, antes de ele expirar; a exclusão dos três serviços (`eventfy`, `eventfy-api` e `eventfy-db`) no painel do Render; e a revogação da chave de API da conta usada para criá-los (Account Settings, API Keys). A `CHAVE_SECRETA_JWT` de produção só existe no Render e some com o serviço.
8. **Registre o encerramento** em uma issue: data, responsável, o que foi guardado, onde e o que foi apagado.

## 12. Pendências e verificação do manual

### 12.1 Ensaio realizado

Em 01/12/2026, em um **clone limpo** do commit `e03db09`, em Windows com Python 3.14.10 e PostgreSQL 17, foram executados: instalação das dependências, criação do `.env`, migrações em banco vazio, partida da API, verificação em três níveis, parada, troca da chave (com a invalidação das sessões), restauração segura e as falhas da tabela 9.2 (sem `.env`, chave curta, senha do banco errada, banco inacessível e porta ocupada). As mensagens e os resultados citados neste manual são os observados.

Em 02/12/2026, no commit `0432bea`, foram repetidos os pontos que mudaram com os PRs #110, #116 e #121: o health check com o banco no ar (`200`), parado (`503` em cerca de 3 segundos), com senha errada (`503`) e com chave curta (`500`); o formato das linhas de log, o `X-Request-ID` e os alertas `CRITICAL`; e o bloqueio de login na quinta senha errada (`429`, `Retry-After: 900`), com outra conta entrando normalmente e o desbloqueio de uma conta só pelo comando da tabela 9.2.

Os passos acima não foram repetidos depois da migração `V9` (PR #146) nem do procedimento da seção 8.3 (PR #126). Em 03/12/2026, a aplicação foi publicada no plano gratuito do Render (seção 8.4), e o procedimento da seção 8.3 foi executado contra o provedor com sucesso ([run](https://github.com/dudanegreiro/EventFy/actions/runs/47101788281)).

### 12.2 Validação por uma pessoa de fora

O critério "uma pessoa de fora consegue seguir o manual" **só se cumpre quando alguém que não participou do projeto executar as seções 5, 6 e 7.2 a 7.3** e registrar o resultado. O roteiro, as perguntas e o formato do registro estão em [`VALIDACAO-OPERACAO-EXTERNA.md`](./VALIDACAO-OPERACAO-EXTERNA.md):

| Executor | Data | Passos concluídos | Observações |
|---|---|---|---|
| **[A CONFIRMAR]** | — | — | — |

### 12.3 O que depende de outro trabalho

Situação em 06/12/2026, no `main` depois da tag `v1.0.0`.

| Item | Situação e dependência |
|---|---|
| Procedimento repetível de implantação (seção 8.3) | Integrado pelo PR #126 (EVT-35, #55): `render.yaml`, `.github/workflows/deploy.yml` e `scripts/deploy_preflight.py` |
| Criação do serviço e do banco no Render a partir do `render.yaml`, credenciais no GitHub Environment `producao` (`RENDER_API_KEY`, `RENDER_SERVICE_ID`, `APP_HEALTH_URL`) e primeira execução da seção 8.3 | Feita em 03/12/2026 no plano gratuito (seção 8.4), sem o `render.yaml`, que usa planos pagos. Os segredos do Environment `producao` foram cadastrados, e o `deploy.yml` publicou a `v1.0.0` |
| Recriação da tag `v1.0.0` no commit final do `main` | Feita em 03/12/2026, no commit `f025d20`, com a Release (`docs/RELEASE.md`) |
| Agendamento da rotina de expiração e finalização (`python -m eventfy_api.scheduled_jobs --once`, seções 2 e 9.2) no provedor | EVT-38 (#58). A rotina está no `main` (PR #117), assim como a expiração ao consultar e a rota `POST /api/jobs/reservas/expiracoes` (EVT-21, #41, fechada). O `render.yaml` ainda não declara o agendamento |
| Periodicidade do backup e retenção (7.2, 11) | Definição da equipe e validação jurídica, conforme `DADOS-PESSOAIS.md` |
| Validação por uma pessoa de fora (12.2) | Uma pessoa que não participou do projeto |
