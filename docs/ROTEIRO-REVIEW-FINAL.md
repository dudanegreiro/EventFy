# Roteiro da review final — EventFy

> **Issue:** [#65 — EVT-45: Preparar demonstração da review final em produção](https://github.com/dudanegreiro/EventFy/issues/65)
>
> **Ensaio registrado:** `main` em `5dba2c0` (02/12/2026). Cada passo foi ensaiado contra a API desse commit, em banco descartável com o seed `V2__seed_demo_data.sql`: 21 de 21 verificações passaram. O primeiro ensaio, em `e03db09` (01/12/2026), teve o mesmo resultado. Esse registro é histórico; antes da apresentação, repetir os testes no SHA escolhido na seção 3.1.
>
> **Duração prevista:** 15 minutos, mais 5 de perguntas.

## 1. Critérios da issue e onde são atendidos

| Critério da #65 | Onde está |
|---|---|
| O health check é o primeiro passo mostrado | Passo 0 da seção 4 |
| O fluxo principal usa dados sintéticos | Seção 3: contas e dados fictícios do seed e evento criado na hora |
| Elementos simulados e fora de escopo são declarados | Seção 5, lida no início e no fim da apresentação |
| O plano de falha usa homologação ou segunda máquina | Seção 6: segunda máquina preparada com o mesmo commit |
| O roteiro liga requisitos, evidência e critério | Colunas **Requisito**, **Evidência** e **Critério de sucesso** da seção 4 |

## 2. Onde a demonstração roda

| Cenário | Quando usar | Primeiro passo |
|---|---|---|
| **A. Produção** | Cenário padrão: a aplicação foi publicada em 03/12 no plano gratuito do Render, na tag `v1.0.0` (`f025d20`), conforme `docs/OPERACAO.md`, seção 8.4 | `GET <URL pública>/api/health` |
| **B. Máquina principal** | Se não houver produção no dia, ou como plano de falha de A (seção 6) | `GET http://127.0.0.1:8000/api/health` |
| **C. Segunda máquina** | Plano de falha de B (seção 6), preparada com o mesmo SHA e seed | O mesmo passo 0, na segunda máquina |

O roteiro da seção 4 é o mesmo nos três cenários. Muda só o endereço. Os cenários B e C não dependem de implantação pública nem de uma tag de release.

## 3. Preparação

### 3.1 Na véspera (as duas máquinas)

1. Fixar o SHA de `origin/main` que será usado na apresentação. Usar o mesmo SHA nas duas máquinas; não é necessário criar ou aceitar uma tag de release.

   ```powershell
   git fetch origin main
   git rev-parse origin/main
   git switch --detach <SHA anotado>
   git show -s --format="%H %d"
   ```

   Anotar o SHA. As duas máquinas precisam mostrar o **mesmo** valor.
2. Instalar as dependências (`pip install -r requirements-dev.txt`) e conferir PostgreSQL 17 e Python. O passo a passo completo de instalação e verificação está em [`docs/OPERACAO.md`](./OPERACAO.md).
   No `.env` local, configurar `VERSAO_APP` com o valor definido pelo `pyproject.toml` do SHA escolhido.
3. Restaurar o banco de demonstração com os dados fictícios:

   ```powershell
   .\scripts\restore-demo-data.ps1 -Confirm
   psql -d eventfy_demo -c "SELECT status, count(*) FROM public.reserva GROUP BY status ORDER BY status;"
   ```

   Resultado esperado: uma reserva `APROVADA`, uma `FINALIZADA` e uma `SOLICITADA`.
4. Rodar a suíte automatizada num banco **descartável** e anotar o resultado (`pytest -q`). O número entra no passo 10.
5. Fazer o ensaio completo da seção 4 cronometrado, nas duas máquinas.

### 3.2 Trinta minutos antes

1. Restaurar de novo o banco de demonstração (passo 3 acima). O ensaio deixa reservas novas, e a demonstração precisa começar do seed. Em seguida, zerar os contadores de login, que a restauração não apaga: `psql -d eventfy_demo -c "DELETE FROM public.tentativa_login;"`.
2. Subir a API e as telas, conforme `prototipo/README.md`:

   ```powershell
   uvicorn eventfy_api.main:app --app-dir api --env-file .env --port 8000
   python -m http.server 5500 --bind 127.0.0.1 --directory prototipo
   ```

3. No cenário A, abrir a URL pública uns minutos antes, porque a primeira requisição depois de um tempo parado pode demorar, e conferir que a `version` do `/api/health` corresponde ao SHA fixado. Nos cenários B e C, confirmar que a API e as telas estão acessíveis nas duas máquinas antes de iniciar. A preparação é técnica; na apresentação, o primeiro passo mostrado continua sendo o health check.
4. Abrir o navegador em janela anônima e deixar prontas três abas: **health**, **telas (porta 5500)** e **`/docs`** (Swagger da API).
5. Pressionar `Ctrl+F5` nas telas. O servidor estático deixa o navegador guardar versões antigas do JavaScript.
6. Separar as contas de demonstração (`docs/DATABASE.md`). Todas usam a senha `EventFyDemo123!`.

   | Papel | E-mail |
   |---|---|
   | Organizador | `organizador.demo@eventfy.local` |
   | Prestador | `prestador.demo@eventfy.local` |
   | Administrador | `admin.demo@eventfy.local` |

   **Não errar a senha.** Desde o #121, a quinta senha errada seguida para o mesmo e-mail, dentro de 15 minutos, bloqueia esse e-mail por 15 minutos. Durante o bloqueio, até a senha certa recebe `429 LOGIN_RATE_LIMITED`. **Restaurar o banco de demonstração não desbloqueia**, porque o `restore-demo-data.ps1` não limpa a tabela `tentativa_login`. Para desbloquear na hora:

   ```powershell
   psql -d eventfy_demo -c "DELETE FROM public.tentativa_login;"
   ```

## 4. Roteiro

Dados fictícios usados ao vivo: evento **"Formatura Turma 2027"**, em Palmas - TO, de 15/10/2027 19:00 a 15/10/2027 23:59. Reserva do **Buffet Regional de Demonstracao** das 20:00 às 23:00. O serviço do seed atende de 01/01/2027 a 01/01/2028.

Os passos abaixo correspondem ao SHA de `origin/main` fixado na seção 3.1. A demonstração usa a versão e os recursos desse commit, sem depender de tag de release ou implantação pública.

| Passo | Ação | Requisito | Evidência mostrada | Critério de sucesso | Disponível | Tempo |
|---|---|---|---|---|---|---|
| **0** | Abrir `/api/health` | Implantação (EVT-37) | Resposta da API | `200`, `"status": "ok"`, `"database": "ok"` e a versão configurada para o SHA escolhido | Sim | 0:30 |
| **1** | Abrir o catálogo e filtrar a categoria **Alimentação**. Abrir o buffet. No `/docs`, chamar `GET /api/servicos/1001` | HU-05, RF05, RF06, RF07 | Lista filtrada, tela do serviço e resposta da API | O buffet aparece no filtro, e a tela mostra descrição e preço. A API lista o anexo `buffet-demonstracao.jpg`, que a tela ainda não exibe | Sim | 1:30 |
| **2** | Entrar como **organizador**, clicar em **Solicitar reserva**, escolher a opção de **novo evento**, preencher "Formatura Turma 2027" e pedir 20:00–23:00. Clicar em **Enviar solicitação** | HU-01, RF09, RF10 | Tela da solicitação | Evento e reserva criados, com a reserva em `SOLICITADA` | Sim | 2:00 |
| **3** | Pedir o mesmo período de novo, para outro evento. Depois, pedir um horário fora do evento | RNF-02, RN08, CA-01.2, CA-01.3 | Mensagens de erro da API | Conflito recusado (`409 SCHEDULE_CONFLICT`). Fora do evento recusado (`422 RESERVATION_OUTSIDE_EVENT`) | Sim | 1:30 |
| **4** | Sair e entrar como **prestador**. Abrir **Solicitações**, iniciar a análise, tentar recusar com motivo curto e, por fim, aprovar | HU-02, RF11, RF12, RN04 | Fila e tela de análise | O motivo curto é recusado. A aprovação leva a `APROVADA`; a fila mostra filtro por estado e nome do solicitante | Sim | 2:00 |
| **5** | Entrar como **organizador** e confirmar a reserva aprovada | HU-03, RF13 | Tela de reserva confirmada | `CONFIRMADA` e agenda bloqueada | Sim | 1:00 |
| **6** | Abrir **Ver histórico** da reserva | HU-04, RF18, RNF-05 | Lista de transições | `SOLICITADA → EM_ANALISE → APROVADA → CONFIRMADA`, com autor e data | Sim | 1:00 |
| **7** | No `/docs`, tentar ler a reserva como **administrador** e confirmar como **prestador** | RNF-07, CA-04.2 | Respostas da API | `403` nos dois casos | Sim | 1:00 |
| **8** | Como organizador, **cancelar** a reserva confirmada com justificativa e pedir o mesmo período de novo | HU-08, RF14, RN09 | Tela de cancelamento e nova solicitação | `CANCELADA` e o período volta a aceitar reserva (`201`) | Sim | 1:30 |
| **9** | Abrir a reserva `FINALIZADA` do seed na tela de avaliação | HU-10, RF17, RN12 | Nota registrada (5 de 5) | A nota aparece e não há formulário para avaliar de novo | Sim | 1:00 |
| **10** | Mostrar o CI verde do último commit e o resultado de `pytest -q` | EVT-09, EVT-10 | Página de Actions e terminal | CI verde e suíte sem falhas | Sim | 1:00 |
| **11** | Ler os itens simulados e fora de escopo (seção 5) | Transparência | Esta lista | Nenhum item simulado apresentado como entregue | Sim | 1:00 |

Total: cerca de 15 minutos.

**Usar o `/docs` com uma conta:** chamar `POST /api/auth/login` com o e-mail e a senha da conta, copiar o `access_token` da resposta, clicar em **Authorize** no topo da página e colar o token. Para trocar de conta, clicar em **Logout** no mesmo botão e repetir. Cada token vale 30 minutos. Gerar os três logo antes de começar e deixá-los num bloco de notas poupa tempo nos passos 6 a 8.

## 5. Elementos simulados e fora de escopo

Esta lista é lida no início (resumida) e no passo 11.

| Item | Situação | Como aparece na demonstração |
|---|---|---|
| Dados | Todos fictícios: contas `@eventfy.local`, serviço e eventos de demonstração | Seed `V2__seed_demo_data.sql` e evento criado na hora |
| Pagamento online (HU-11) | Fora de escopo | Não aparece |
| Sugestão de nova data (HU-14) | Fora de escopo | Não aparece |
| Notificações | Não especificadas em RF. O acompanhamento é pela fila e pelas telas de estado | Declarar quando a reserva mudar de estado |
| Finalização automática | A rotina agendada está disponível no SHA de `main` usado na demonstração | A reserva `FINALIZADA` do passo 9 vem do seed para manter o fluxo determinístico |
| Expiração automática por 48 horas | Ocorre ao consultar e pela rota `/api/jobs/reservas/expiracoes`; a execução agendada também está disponível no SHA escolhido | Não é mostrada ao vivo, porque exigiria esperar 48 horas. Citar o teste automatizado |
| Perfil do usuário (RF03) | Não entregue: revertido no PR #111 | Não aparece |
| Moderação pelo administrador (RF20) | Entregue no `main`, mas fora do fluxo principal desta demonstração | Não aparece |
| Armazenamento de anexos | Diretório local (`LOCAL_DOS_ARQUIVOS`), fora do banco. A tela do serviço ainda não lista os anexos | Anexo mostrado pela API no passo 1 |

O estado de cada requisito está em [`docs/MATRIZ-ESCOPO.md`](./MATRIZ-ESCOPO.md).

## 6. Plano de falha

A segunda máquina é preparada na véspera com o **mesmo SHA**, as mesmas versões e o mesmo seed (seção 3.1). Ela fica ligada, com a API e as telas no ar, durante toda a apresentação.

| Falha | Ação | Tempo máximo antes de trocar |
|---|---|---|
| URL pública fora do ar ou lenta (cenário A) | Trocar para a máquina principal local (cenário B) e dizer isso em voz alta | 1 minuto |
| API da máquina principal não responde | Reiniciar o Uvicorn. Se não voltar, trocar para a segunda máquina | 1 minuto |
| Banco indisponível ou dados alterados | Rodar `restore-demo-data.ps1`. Se falhar, trocar para a segunda máquina | 2 minutos |
| Conta bloqueada por tentativas de login (`429`) | Nos cenários B e C, rodar `DELETE FROM public.tentativa_login;` (seção 3.2, passo 6); restaurar o banco não resolve. No cenário A não há acesso ao banco pelo terminal: entrar com outra conta do mesmo papel (há organizadores e prestadores extras no banco publicado) ou esperar os 15 minutos do bloqueio | 30 segundos |
| Tela com comportamento antigo | `Ctrl+F5`. Se continuar, abrir em janela anônima | 30 segundos |
| Erro de CORS no navegador | Nos cenários B e C, conferir se as telas estão na porta 5500 e a API na 8000. No cenário A, conferir se a origem das telas está em `CORS_ORIGINS`; se não estiver, trocar para o cenário B | 30 segundos |
| As duas máquinas falham | Mostrar o resultado dos testes automatizados e o ensaio registrado, **dizendo que é registro e não execução ao vivo** | — |

Registrar qualquer falha ocorrida: comando, mensagem de erro, ação tomada e resultado.

## 7. Registro após a apresentação

- [ ] SHA usado
- [ ] Cenário usado (A, B ou C) e motivo
- [ ] Passos executados ao vivo e passos retirados, com o motivo de cada retirada
- [ ] Falhas e recuperações (seção 6)
- [ ] Perguntas da banca e respostas pendentes
