# Manual de operação do EventFy

Este manual orienta quem precisa operar o EventFy sem conhecer o código: instalar, iniciar, verificar, parar, fazer backup, restaurar, atualizar a versão, tratar um incidente e encerrar o sistema com segurança. Origem: EVT-39 (#59), conforme o capítulo 14.

**Situação descrita:** commit `e03db09` do `main`, em 01/12/2026, em Windows com PowerShell e Python 3.14. A implantação em uma plataforma de nuvem ainda não existe; a seção 8.3 lista o que falta. O que depende de trabalho em andamento está marcado como **Pendente** e reunido na seção 12.

Documentos relacionados: [`README.md`](../README.md) (visão geral), [`DATABASE.md`](./DATABASE.md) (banco), [`API.md`](./API.md) (rotas e códigos de erro), [`ARQUITETURA.md`](../ARQUITETURA.md) (decisões) e [`DADOS-PESSOAIS.md`](../DADOS-PESSOAIS.md) (tratamento de dados).

## 1. Como usar este manual

- Os comandos são de **PowerShell** e devem ser executados **na raiz do repositório**, salvo indicação contrária.
- Valores entre `<` e `>` devem ser substituídos pelos do ambiente. Nunca digite uma senha ou chave real em um arquivo versionado.
- Cada passo traz um **Resultado esperado**. Se o resultado for diferente, não prossiga: procure o sintoma na seção 9.

## 2. Componentes, serviços e portas

| Componente | O que é | Porta | Como saber que está no ar |
|---|---|---|---|
| **PostgreSQL 17** | Banco de dados relacional, com as extensões `btree_gist` e `pgcrypto` | 5432 | `psql -h 127.0.0.1 -U <usuário> -d <banco> -c "SELECT 1"` retorna uma linha |
| **API EventFy** | FastAPI executada pelo Uvicorn | 8000 | `GET /api/health` responde `{"status":"ok"}` |
| **Interface** | Arquivos estáticos da pasta `prototipo/`, servidos por `python -m http.server` | 5500 | A página inicial abre em `http://127.0.0.1:5500/` |
| **Anexos** | Arquivos enviados pelos prestadores, gravados em disco | — | A pasta `LOCAL_DOS_ARQUIVOS` existe e é gravável |

**Atenção ao `GET /api/health`.** Ele responde `200` mesmo quando o banco está fora do ar ou a configuração é inválida, porque não consulta o banco. Para saber se o sistema funciona de fato, use a verificação em três níveis da seção 6.2.

**Origens aceitas pela API (CORS).** A interface só funciona se for servida em `http://localhost` ou `http://127.0.0.1` nas portas **5500** ou **5173**. Abrir `index.html` diretamente (`file://`) não funciona.

**Expiração automática de reservas.** Não há processo agendado integrado ao `main` (Pendente, seção 12). Hoje o prazo de 48 horas é verificado quando a reserva é consultada ou alterada, e um administrador pode acionar uma varredura com `POST /api/jobs/reservas/expiracoes`.

## 3. Requisitos e dependências

| Item | Versão | Observação |
|---|---|---|
| Sistema | Windows com PowerShell 5.1 ou superior | Os scripts `.ps1` são de PowerShell. Em Linux ou macOS, use os comandos equivalentes do `README.md` |
| Python | 3.14 | Conferir com `py -3.14 --version` |
| PostgreSQL | 17, com `psql`, `createdb`, `pg_dump` e `pg_restore` no `PATH` | No Windows: `$env:Path += ';C:\Program Files\PostgreSQL\17\bin'` |
| Git | Qualquer versão recente | Para obter o código e trocar de versão |
| Navegador | Qualquer versão atual | Para usar a interface |

**Bibliotecas Python.** `requirements.txt` lista as dependências de execução: `fastapi`, `python-multipart`, `psycopg[binary]`, `pydantic-settings`, `PyJWT` e `uvicorn[standard]`. No ensaio desta versão, a instalação deixou 26 pacotes. `requirements-dev.txt` acrescenta `httpx` e `pytest`, necessários só para testes e desnecessários em operação.

## 4. Variáveis de ambiente

As variáveis ficam no arquivo `.env`, na raiz. O arquivo **nunca** vai para o Git (já está no `.gitignore`); o modelo é `.env.example`.

| Variável | Obrigatória | Padrão | Descrição |
|---|---|---|---|
| `URL_DO_BANCO` | Sim | — | `postgresql://<usuário>:<senha>@<servidor>:5432/<banco>`. Caracteres reservados da senha devem ser codificados (`@` vira `%40`) |
| `CHAVE_SECRETA_JWT` | Sim | — | Segredo que assina os tokens de sessão. Mínimo de 32 caracteres e não pode começar com `GERAR_` |
| `DURACAO_TOKEN_MINUTOS` | Não | `30` | Validade de cada sessão, em minutos |
| `LOCAL_DOS_ARQUIVOS` | Não | `./uploads` | Pasta dos anexos |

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

   Resultado esperado, em um banco vazio: uma linha `Migracao V<n> aplicada` para cada arquivo de `db/migrations/` e, no fim, `Banco 'eventfy' pronto.` No estado descrito, são as versões V1 a V5, e o banco fica com 3 usuários, 1 serviço e 3 reservas de demonstração. O comando pode ser repetido: versões já aplicadas aparecem como `ja aplicada`.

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
# 1. A API responde (não prova que o banco funciona)
Invoke-RestMethod http://127.0.0.1:8000/api/health

# 2. A API consegue ler o banco
Invoke-RestMethod http://127.0.0.1:8000/api/servicos

# 3. Autenticação funciona (em banco de demonstração; ver DATABASE.md)
$corpo = @{ email = 'organizador.demo@eventfy.local'; senha = '<senha de demonstração>' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/auth/login -ContentType 'application/json' -Body $corpo
```

Resultado esperado: o nível 1 devolve `status: ok`; o nível 2 devolve a lista de serviços (um serviço no banco de demonstração); o nível 3 devolve um `access_token`. Se o nível 1 passar e os outros derem erro `500`, o problema é de configuração ou de banco: veja a seção 9. A documentação interativa fica em `http://127.0.0.1:8000/docs`.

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

O Uvicorn escreve os registros de acesso e os erros na saída do próprio processo. Para guardá-los em arquivo:

```powershell
.\.venv\Scripts\python.exe -m uvicorn eventfy_api.main:app --app-dir api --env-file .env 2>&1 | Tee-Object -FilePath eventfy-api.log
```

Os erros `500` trazem o rastreamento completo no log. Não publique esse arquivo: ele pode conter dados de requisições.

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

**Cuidados.** O arquivo contém e-mails e hashes de senha, que são dados pessoais: guarde-o **fora do repositório**, em pasta com acesso restrito, e não o envie por canais abertos. O `.gitignore` não bloqueia `*.dump` (Pendente, seção 12), então confira `git status` antes de qualquer commit.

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

### 8.3 Ambientes e plataforma de implantação (Pendente)

Ainda não estão definidos nem integrados: os ambientes de desenvolvimento, homologação e produção (EVT-33, #53), a plataforma de implantação (EVT-34, #54), o procedimento repetível de implantação (EVT-35, #55), o health check com versão e logs (EVT-37, #57) e o agendamento da expiração no ambiente implantado (EVT-38, #58). Quando forem integrados, esta seção deve ser completada com o endereço de cada ambiente, o processo de publicação e o monitoramento.

## 9. Incidentes: procedimento inicial

### 9.1 Passos gerais

1. **Registre** a hora, o sintoma e a mensagem exata. Não altere nada antes de coletar o log (6.5).
2. **Verifique em três níveis** (6.2) para localizar a camada com problema.
3. **Procure o sintoma** na tabela abaixo.
4. Se houver risco aos dados, **pare a API e faça um backup** (7.2) antes de qualquer correção.
5. Se não resolver em uma hora ou se houver suspeita de vazamento, **acione** os responsáveis (seção 10).
6. Depois de resolver, **registre** o ocorrido em uma issue do repositório, com o rótulo `bug` ou `security`.

### 9.2 Sintomas, causas e ações

| Sintoma | Causa provável | Ação |
|---|---|---|
| Ao iniciar: `Invalid value for '--env-file': Path '.env' does not exist` | Falta o arquivo `.env` | Crie o `.env` a partir de `.env.example` (seção 5, passo 4) |
| A API inicia, `/api/health` dá `200`, mas o catálogo e o login dão `500` | Configuração inválida (chave curta ou ausente), senha do banco errada ou banco fora do ar | Leia o final do log (6.5). Confira o `.env` (seção 4). Teste o banco com `psql -h 127.0.0.1 -U <usuário> -d <banco> -c "SELECT 1"` |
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

**Canal e horário de atendimento: [A CONFIRMAR].** Telefones e e-mails pessoais **não são registrados neste repositório público**; a equipe os informa ao operador por canal privado. Até lá, o canal oficial é uma issue do repositório com o rótulo `bug`, mencionando o responsável da área.

## 11. Encerramento seguro

Para desativar o sistema sem deixar dados ou credenciais expostos. A ordem importa: os comandos do banco exigem o PostgreSQL em execução, por isso ele é parado por último.

1. **Comunique** quem usa o sistema e defina a data e hora do encerramento.
2. **Faça o backup final** (7.2) e decida, com o responsável por produto, se ele será guardado ou descartado, conforme a retenção definida em [`DADOS-PESSOAIS.md`](../DADOS-PESSOAIS.md).
3. **Pare a interface e a API** (6.3) e confira que as portas 5500 e 8000 estão livres.
4. **Elimine os dados** que não precisam ser guardados: a pasta de anexos (`LOCAL_DOS_ARQUIVOS`), os arquivos `.dump` e, só depois da confirmação do responsável, o banco (`DROP DATABASE eventfy`). O usuário do banco só pode ser removido depois do banco que ele possui: `DROP ROLE eventfy_dev`.
5. **Revogue as credenciais** que sobrarem: apague o `.env`, descarte a `CHAVE_SECRETA_JWT` e, se o usuário do banco for mantido, troque a senha dele (`ALTER ROLE eventfy_dev PASSWORD '<valor aleatório>'`).
6. **Pare o PostgreSQL**, com o PowerShell como administrador. O nome do serviço pode variar; no instalador padrão é `postgresql-x64-17`: `Stop-Service postgresql-x64-17`.
7. **Registre o encerramento** em uma issue: data, responsável, o que foi guardado, onde e o que foi apagado.

## 12. Pendências e verificação do manual

### 12.1 Ensaio realizado

Em 01/12/2026, em um **clone limpo** do commit `e03db09`, em Windows com Python 3.14.10 e PostgreSQL 17, foram executados: instalação das dependências, criação do `.env`, migrações em banco vazio, partida da API, verificação em três níveis, parada, troca da chave (com a invalidação das sessões), restauração segura e as falhas da tabela 9.2 (sem `.env`, chave curta, senha do banco errada, banco inacessível e porta ocupada). As mensagens e os resultados citados neste manual são os observados.

### 12.2 Validação por uma pessoa de fora

O critério "uma pessoa de fora consegue seguir o manual" **só se cumpre quando alguém que não participou do projeto executar as seções 5, 6 e 7.2 a 7.3** e registrar o resultado:

| Executor | Data | Passos concluídos | Observações |
|---|---|---|---|
| **[A CONFIRMAR]** | — | — | — |

### 12.3 O que depende de outro trabalho

| Item | Depende de |
|---|---|
| Ambientes, plataforma e implantação (8.3) | EVT-33 a EVT-37 (#53 a #57) |
| Health check que consulte o banco, versão e logs estruturados (2, 6.2) | EVT-37 (#57) |
| Processo agendado de expiração e finalização (2, 9.2) | EVT-21 (#41) e EVT-38 (#58) |
| Periodicidade do backup e retenção (7.2, 11) | Definição da equipe e validação jurídica, conforme `DADOS-PESSOAIS.md` |
| `.gitignore` bloqueando `backups/` e `*.dump` (7.2) | Alteração do `.gitignore` |
| Bloqueio de login por tentativas inválidas e como liberar uma conta (9.2) | Dívida técnica #89 |
| Canal e horário de atendimento (10) | Definição da equipe |
