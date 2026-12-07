# 📝 Registro de Mudanças (Changelog) — EventFy

Todas as alterações notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e este projeto adere ao [Versionamento Semântico](https://semver.org/lang/pt-BR/).

---

## [Unreleased]

### Adicionado
- EVT-13 (#33) — Tela de criação de conta no protótipo (`prototipo/cadastro.html`), com escolha entre organizador e prestador, validação da senha e da confirmação, mensagem clara para e-mail já cadastrado e entrada automática depois do cadastro (RF01).
- EVT-29 (#49) — Auditoria de dependências ativa no CI (`.github/workflows/dependency-audit.yml`, PR #159): `pip-audit --strict` quando as dependências mudam, toda semana e sob demanda.
- EVT-39 (#59) — Canal e horário de atendimento no `docs/OPERACAO.md` (seção 10) e roteiro de validação do manual por uma pessoa de fora em `docs/VALIDACAO-OPERACAO-EXTERNA.md` (PR #162).
- Monitoramento da produção (`.github/workflows/monitoramento-producao.yml`): cada execução consulta o `/api/health` a cada 5 minutos por até 5 h 40 min, fica vermelha se a produção não responder `ok` e mantém a API acordada no plano gratuito.

### Corrigido
- EVT-35 (#55) — `deploy.yml`: o fetch da tag deixa de falhar com `would clobber existing tag` (PR #158), e o job de implantação passa a baixar o commit validado antes de conferir o `/api/health` (PR #163). Com as duas correções, a `v1.0.0` foi publicada pelo pipeline.

### Alterado
- Documentação alinhada à publicação e à tag `v1.0.0`: `README.md` com os endereços de produção, `docs/README_ENTREGA.md`, `docs/RELEASE.md`, `docs/PLATAFORMA-IMPLANTACAO.md`, `docs/OPERACAO.md` (seção 8.4), matriz de escopo, iterações e roteiro da review (PR #160 e este).

---

## [1.0.0] - 2026-12-03

Versão da entrega final da disciplina. Tag anotada `v1.0.0` no `main`; o procedimento está em `docs/RELEASE.md`.

### Adicionado
- EVT-35 (#55) — Procedimento repetível de implantação consolidado em `docs/OPERACAO.md` (com entrada `OPERACAO.md`), blueprint `render.yaml`, workflow `.github/workflows/deploy.yml` com deploy por commit e verificação de versão no `/api/health`, `scripts/deploy_preflight.py` e suporte a `CORS_ORIGINS`.
- EVT-14 (#34) — Cadastro, listagem, edição e desativação de eventos pelo organizador, com proteção de reservas ativas e migração V8 que permite evento com início igual ao fim.
- EVT-41 (#61) — Política versionada do prazo contratual: contratos existentes permanecem em 45 dias (`pma-45d-v1`) e novos contratos usam 60 dias (`pma-60d-v2`) desde o corte de 02/12/2026, sem alterar o SLA operacional de 48 horas.
- EVT-28 (#48) — Política de proteção de segredos, evidência de auditoria do histórico Git e plano de resposta a vazamento em `docs/SEGURANCA-SEGREDOS.md`, além da verificação automatizada `.github/workflows/secrets-check.yml`.
- EVT-42 (#62) — Refatoração do módulo de anexos (`api/eventfy_api/attachments.py`) extraído de `api/eventfy_api/main.py` sem alteração de contrato externo, protegido pela suíte de testes e coberto em `tests/test_attachments.py`.
- EVT-37 (#57) — Health check em `/api/health` retornando situação, versão (`VERSAO_APP`), ambiente e conectividade real com o PostgreSQL (`200`/`503`), cabeçalho `X-Request-ID` e logs JSON estruturados sem dados pessoais com alertas verificáveis para erros críticos (`api/eventfy_api/observability.py` e `tests/test_observability.py`).
- EVT-34 (#54) — Escolha da plataforma de implantação PaaS (Render), matriz comparativa de alternativas descartadas, cobertura de banco/storage/jobs/variáveis, URLs e `ADR-05` registrados em `docs/PLATAFORMA-IMPLANTACAO.md` e `ARQUITETURA.md`.
- EVT-33 (#53) — Definição dos ambientes de desenvolvimento, homologação e produção, paridade de código/dados sintéticos e matriz de variáveis por ambiente em `docs/AMBIENTES.md`.
- EVT-27 (#47) — Configuração de formatador, linter (`ruff`), build reproduzível e relatório de cobertura (`pytest-cov`) em `pyproject.toml`, `scripts/check.ps1` e `.github/workflows/quality.yml`, com justificativa de áreas sem cobertura em `TESTES.md` e comandos no `README.md`.
- EVT-07 (#27) — Login, catálogo paginado, criação de eventos, solicitação, lista e análise de reservas pela interface integrada à API.
- EVT-07 (#27) — Página inicial e catálogo com barra de busca grande (serviço e período) e cartões com o preço em destaque; a busca da página inicial abre o catálogo já filtrado.
- EVT-10 (#30) — Pipeline de integração contínua (`.github/workflows/ci.yml`) com PostgreSQL 17, runner multiplataforma de migrações (`scripts/db_setup.py`) e especificação do check obrigatório `ci` para proteção da branch `main` em `CONTRIBUTING.md`.
- EVT-25 (#45) — Testes unitários sem banco para disponibilidade, transições, cancelamento, limites do SLA de 48 horas e política de avaliação; regras puras compartilhadas pela API.
- EVT-20 (#40) — Moderação administrativa de contas e publicações, com visibilidade independente, revogação de sessões, proteção das reservas existentes e trilha de auditoria imutável (migração V6).
- EVT-23 (#43) — `TESTES.md` com a estratégia de testes em quatro níveis, 31 casos nas seis áreas críticas (agenda, autenticação, autorização, estados, anexos e auditoria), omissões deliberadas e dúvidas em aberto.
- #91 — Testes de valor limite da senha no cadastro (12 caracteres, 72 bytes, senhas com acento e último byte considerado no login), em `tests/test_password_limits.py`, com os casos TC-AUT-06 a TC-AUT-10 em `TESTES.md`; `docs/API.md` passa a informar que o mínimo conta caracteres e o máximo conta bytes.
- EVT-09 (#29) — Testes de acesso ao histórico da reserva (`tests/test_historico_acesso.py`, casos TC-AUZ-04 e TC-AUD-02): outro organizador, outro prestador e o administrador recebem 403; o titular e o prestador do serviço veem o histórico em ordem cronológica, com estado, data e responsável; o banco rejeita `UPDATE` e a API não tem rota para alterar ou apagar registros. Completa os critérios da EVT-17 (#37).
- EVT-09 (#29) — Testes de acesso e escopo da moderação administrativa (`tests/test_moderacao_acesso.py`, caso TC-AUZ-05): organizador e prestador recebem 403 em todas as rotas administrativas e sem login recebem 401, sem gravar nada; o administrador lista contas, publicações e o histórico com paginação, oculta e restaura uma publicação sem alterar reservas existentes e não opera reservas das partes; pedidos inválidos são recusados sem registro. Completa as evidências da RN13 e do RF20.
- EVT-24 (#44) — Roteiro de validação externa com tarefas neutras, registro de observações, rastreabilidade, retorno ao backlog e testes automatizados da estrutura documental.
- EVT-40 (#60) — Pedido de mudança adaptativa do prazo contratual de 45 para 60 dias em `docs/PEDIDO-MUDANCA-ADAPTATIVA-EVT-40.md`: análise de impacto, regra de transição com política versionada, migração não destrutiva, riscos e decisão. O SLA de 48 horas das reservas não muda.
- EVT-08 (#28) — Script para restaurar fixtures isoladas e roteiro rastreável da review parcial, com baseline anotada e plano de falha.
- EVT-29 (#49) — Auditoria de dependências: inventário das 36 dependências (10 diretas e 26 transitivas), fluxo de auditoria proposto em `docs/ci/dependency-audit.yml` (`pip-audit --strict` em pull requests, no `main` e toda semana; a ativação em `.github/workflows/` depende de uma permissão do token), plano de resposta a vulnerabilidades e política de atualização em `docs/SEGURANCA-DEPENDENCIAS.md`; `pytest` atualizado para `>=9.0.3,<10` por causa da PYSEC-2026-1845.
- EVT-01 (#21) — Quatro vistas arquiteturais, decisões de banco, anexos e autenticação e ambiente local com verificação da conexão ao PostgreSQL.
- Esquema PostgreSQL 17, migrações versionadas, dados fictícios e script PowerShell para preparar o banco local.
- EVT-46 (#66) — Matriz de escopo entregue em `docs/MATRIZ-ESCOPO.md`, com status e evidência de cada HU, RF, RNF, RE e RN.
- EVT-15 (#35) — Fila do prestador com filtro por estado (`GET /api/reservas?status=`) e detalhe com nome do evento e do solicitante, na API e nas telas `reservas.html` e `em-analise.html`.
- EVT-09 (#29) — Testes de concorrência na agenda (`tests/test_agenda_concorrente.py`, caso TC-AGD-04): duas e seis solicitações simultâneas ao mesmo período criam exatamente uma reserva e as demais recebem 409 `SCHEDULE_CONFLICT`; períodos adjacentes simultâneos são ambos criados.
- Documentação de configuração e acesso ao banco pelo pgAdmin em `docs/DATABASE.md`.
- EVT-43 (#63) — Medição do pagamento das dívidas técnicas em `ITERACOES.md`: linha do tempo da #91 (cerca de 29 min de esforço medido, nenhum retrabalho e lead time de 4 d 18 h 45 min), tempos de #89 e #90 (lead time de cerca de 7 d 8 h, um pedido de mudança na #90), situação de #92 e #93 e limitações da estimativa em pontos.
- EVT-45 (#65) — Roteiro da review final em `docs/ROTEIRO-REVIEW-FINAL.md`, com health check como primeiro passo, dados fictícios, itens simulados declarados e plano de falha com segunda máquina.
- API REST do fluxo principal com FastAPI, Psycopg 3, autenticação Bearer, catálogo, eventos, reservas e histórico auditável.
- EVT-39 (#59) — Manual de operação para terceiros (`docs/OPERACAO.md`): instalação, início, verificação em três níveis, parada, backup e restauração segura, atualização e retorno, incidentes, contatos e encerramento seguro, ensaiado em um clone limpo. A validação por uma pessoa de fora e as partes de implantação em plataforma ficam pendentes.
- EVT-18 (#38) — Avaliação única da reserva finalizada pelo organizador titular, com nota inteira de 1 a 5 e sem comentário (`/api/reservas/{id}/avaliacao`), e tela `avaliar.html`.
- Cadastro de organizadores e prestadores, hash bcrypt de senhas e sessões JWT revogáveis com autorização por papel e titularidade.
- EVT-47 (#67) — Retrospectiva do processo em `ITERACOES.md`: registro das Iterações 2, 3 e 4 (parcial), tabela de evidências por iteração, comparação com o `PROCESSO.md`, aderência e eficácia, velocidade e imprevistos, e quatro decisões propostas com dono e forma de conferir.
- Catálogo de serviços com filtros, gerenciamento do prestador, disponibilidade e anexos validados.
- Cancelamento justificado, expiração de reservas em 48 horas, liberação vinculada de agenda e proteção transacional contra confirmações concorrentes.
- Contrato da API e testes de integração PostgreSQL em `docs/API.md` e `tests/`.
- Governança do processo, rastreabilidade de Issues/PRs e orientações de configuração do repositório entregues pela Pessoa 1.
- Fluxo navegável do protótipo para solicitação, análise, aprovação, recusa, confirmação, histórico e cancelamento justificado.
- `ITERACOES.md` com o replanejamento até 03/12, o plano da Iteração 2 e a retrospectiva da Iteração 1, com a fonte de cada dado (EVT-11, #31, parcial).

### Alterado
- EVT-12 (#32) - README, guia de entrega, changelog e conferencia cruzada atualizados com pre-requisitos, instalacao, migracao, testes, execucao, operacao, variaveis sem segredos e limites da baseline pos-PR94.
- README e documentação do projeto para registrar a escolha do PostgreSQL no escopo da issue #22.
- README e changelog alinhados às duas baselines da review parcial e ao procedimento de restauração compatível com a pilha de migrações V1–V5 da PR #94.
- Documentação institucional, tema e papéis da equipe; arquivos de ambiente e instruções de Git.
- Guia de navegação do protótipo e documentação das limitações da demonstração estática.
- EVT-39 (#59) — Manual de operação (`docs/OPERACAO.md`) atualizado com o health check que consulta o banco (`200`/`503`), as variáveis `AMBIENTE`, `VERSAO_APP` e `NIVEL_LOG`, os logs JSON com `X-Request-ID` e alertas, o bloqueio de login e como liberar uma conta, a migração V7 e os ambientes e a plataforma já definidos.
- EVT-08 (#28) — Baselines da review parcial identificadas pelas tags anotadas `review-parcial-evt08` (`a6b9a21`, anterior à PR #94) e `review-parcial-evt08-v2` (`189f973`), com restauração dos dados de demonstração por `scripts/restore-demo-data.ps1`.
- EVT-48 (#68) — Pacote de entrega e conferência cruzada atualizados contra a baseline `66cc586`; passos de instalação, operação, evolução e encerramento alinhados ao código e às migrações V1–V8.

### Corrigido
- EVT-90 (#90) — Cadastro duplicado retorna `409 EMAIL_ALREADY_REGISTERED` com mensagem clara para e-mails iguais após normalização de caixa e espaços, coberto por teste de integração.
- EVT-89 (#89) — Bloqueio temporário persistente após cinco falhas consecutivas de login por e-mail, com resposta `429`, `Retry-After` e limpeza do contador após autenticação bem-sucedida.
- Cabeçalho do protótipo organizado em duas linhas em telas de até 520 px: marca e sessão na primeira, links de navegação na segunda (RNF-04).

### Removido
- Telas simuladas de histórico e cancelamento (`prototipo/js/script.js`), substituídas pelas telas ligadas à API (EVT-07, #27, PR #136).
- Gerenciamento de perfil (RF03), entregue no PR #87 e revertido no PR #111. A justificativa está em `docs/MATRIZ-ESCOPO.md`.

### Depreciado
- Nenhum recurso foi marcado como depreciado nesta versão.

---

## [0.2.0] - 2026-10-21

### Adicionado
- Especificação formal da arquitetura e decisões de isolamento por critérios de David Parnas em `PROJETO.md`.
- Consolidação dos 8 estados do ciclo de vida da reserva (`SOLICITADA`, `EM_ANALISE`, `APROVADA`, `CONFIRMADA`, `RECUSADA`, `CANCELADA`, `EXPIRADA`, `FINALIZADA`).
- Diagrama de sequência UML para o fluxo principal de reserva e recusa justificada.
- Protótipo navegável em HTML/CSS/JS cobrindo fluxo de solicitação, aprovação e tela de recusa com motivo obrigatório.
- Documentação do tema do projeto em `docs/TEMA.md`.

### Alterado
- Reconciliação dos requisitos em `REQUISITOS.md` com os novos diagramas e regras de negócio RN01 a RN07.
- Reestruturação de `PROCESSOS-NEGOCIO.md` com mapeamento detalhado dos fluxos P01 a P10.

---

## [0.1.0] - 2026-09-03

### Adicionado
- Estrutura inicial do repositório configurada.
- Documento `README.md` com apresentação da proposta do EventFy, atores e escopo inicial.
- Guia de contribuição `CONTRIBUTING.md` com convenções de ramos, commits e pull requests.
- Especificação inicial de requisitos e regras de negócio.
- Modelagem conceitual preliminar de domínio e dados.
