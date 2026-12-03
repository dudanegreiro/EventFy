# Matriz de escopo entregue — EventFy

> **Issue:** [#66 — EVT-46: Avaliar escopo entregue contra requisitos](https://github.com/dudanegreiro/EventFy/issues/66)
>
> **Posição avaliada:** `main` no commit `f025d20` (03/12/2026), o mesmo da tag `v1.0.0` e da publicação de demonstração (`docs/OPERACAO.md`, seção 8.4). Pull requests abertos aparecem como evidência pendente e **não** contam como entrega.
>
> **Fonte dos requisitos:** [`docs/REQUISITOS.md`](./REQUISITOS.md) (HU, RF, RNF, RE e RN).

## 1. Como ler a matriz

Cada requisito recebe um único status. A coluna **Evidência** aponta código, teste, documento ou PR. Os testes citados ficam em `tests/` e rodam no CI a cada PR.

| Status | Significado |
|---|---|
| **Verificado** | Está no `main` e um teste automatizado que passa no CI confirma o comportamento. |
| **Implementado** | Está no `main`, mas sem teste automatizado próprio. A evidência é código ou documento. |
| **Parcial** | Parte dos critérios está no `main`. A coluna Observação diz o que falta. |
| **Em revisão** | A implementação existe em PR aberto, fora do `main`. Não conta como entregue. |
| **Não verificado** | A verificação prevista no requisito não foi executada. Não equivale a aprovado. |
| **Não entregue** | Não há implementação. A justificativa aparece na seção 7. |
| **Fora de escopo** | Excluído por decisão registrada no backlog. |

Um teste que não pôde ser executado é classificado como **Não verificado**, nunca como **Verificado**.

## 2. Histórias de usuário

| ID | Requisito | Status | Evidência | Observação |
|---|---|---|---|---|
| HU-01 | Solicitação de reserva | Parcial | `POST /api/reservas`; testes `test_organizer_provider_flow_records_immutable_history` e `test_overlapping_active_reservation_returns_conflict`; código `RESERVATION_OUTSIDE_EVENT`; telas `reserva.html` e `solicitada.html` | A notificação ao prestador (CA-01.1) não existe. O prestador vê a solicitação na fila. |
| HU-02 | Análise e decisão do prestador | Parcial | `POST /api/reservas/{id}/analise` e `/decisao`; teste `test_rejection_requires_a_meaningful_reason_and_accepts_a_valid_reason`; tela `reservas.html` | Não há notificação ao organizador (CA-02.1 e CA-02.2). |
| HU-03 | Confirmação definitiva | Verificado | `POST /api/reservas/{id}/confirmacao`; testes `test_concurrent_confirmation_records_only_one_transition`, `test_expiration_job_expires_each_unanswered_stage` e `test_overlapping_active_reservation_returns_conflict`; tela `confirmada.html` | — |
| HU-04 | Acompanhamento e trilha de auditoria | Verificado | `GET /api/reservas/{id}/historico`; testes `test_admin_cannot_read_other_users_reservation` e os de `tests/test_historico_acesso.py` (403 para quem não é titular, ordem cronológica e imutabilidade); gatilho `historico_reserva_imutavel_trg` (V1); tela `historico.html` ligada à API | A tela não tem teste automatizado próprio; a regra é verificada na API. |
| HU-05 | Catálogo com busca e filtros | Verificado | `GET /api/servicos`; testes `test_health_and_public_catalog`, `test_service_management_catalog_filters_and_file_lifecycle` e `test_catalog_returns_200_services_within_rnf03`; tela `catalogo.html` | — |
| HU-06 | Cadastro e gerenciamento de serviços | Verificado | Rotas `/api/servicos` e `/api/prestador/servicos`; testes `test_service_management_catalog_filters_and_file_lifecycle` e `test_service_edits_respect_ownership_and_active_reservations` | Sem tela de gerenciamento para o prestador. |
| HU-07 | Cadastro e gerenciamento de eventos | Verificado | `POST`, `GET`, `PATCH` e `DELETE /api/eventos`; testes `test_event_management_enforces_active_reservation_rules`, `test_event_cannot_end_before_it_starts`, `test_only_the_owner_can_edit_or_deactivate_an_event` e `test_deactivated_event_cannot_be_edited_or_receive_reservations`; tela `eventos.html` | A tela não tem teste automatizado próprio; a regra é verificada na API. |
| HU-08 | Cancelamento justificado | Verificado | `POST /api/reservas/{id}/cancelamento`; testes `test_organizer_cancels_approved_reservation_and_releases_schedule`, `test_confirmed_reservation_can_be_cancelled_by_provider` e `test_cancellation_after_event_start_is_rejected` | As telas `cancelar.html` e `cancelada.html` usam a API. Elas não têm teste automatizado próprio; a regra é verificada na API. |
| HU-09 | Expiração automática por SLA de 48 horas | Parcial | Expiração na consulta (`_expire_if_overdue`); rota `POST /api/jobs/reservas/expiracoes`; testes `test_expiration_job_expires_each_unanswered_stage` e `test_reservation_queue_and_detail_align_expiration_before_job` | A rotina agendada (`python -m eventfy_api.scheduled_jobs`, PR #117) está no `main` e tem testes. O PR #113, que propunha um segundo executor, foi fechado como duplicata. O procedimento de implantação entrou pelo PR #126, mas o agendamento da rotina no provedor não foi feito: o plano gratuito do Render, usado na publicação de demonstração, não oferece Cron Job (#58, aberta). |
| HU-10 | Avaliação após finalização | Verificado | `POST` e `GET /api/reservas/{id}/avaliacao`; testes de `tests/test_avaliacao.py` (nota de 1 a 5, uma só avaliação, só o organizador titular, só reserva `FINALIZADA`, entrada inválida sem gravar nada); tela `avaliar.html` | A tela não tem teste automatizado próprio; a regra é verificada na API. |
| HU-11 | Pagamento online | Fora de escopo | Backlog, item 11 | — |
| HU-12 | Anexos de serviço | Verificado | `POST /api/servicos/{id}/arquivos`; testes `test_service_management_catalog_filters_and_file_lifecycle` e `test_file_upload_rejects_mime_mismatch_and_oversized_content` | Os arquivos ficam no diretório `LOCAL_DOS_ARQUIVOS`, fora do banco (RE-04). |
| HU-13 | Contas e moderação | Verificado | `PATCH /api/admin/usuarios/{id}/status`; testes `test_moderation_deactivates_provider_services_and_revokes_sessions`, `test_inactive_user_cannot_login_or_use_an_existing_token` e `tests/test_moderacao_acesso.py` (acesso às rotas administrativas, listagens, ocultação/restauração sem alterar reservas existentes e histórico de moderação); migração V6 | — |
| HU-14 | Sugestão de nova data | Fora de escopo | Backlog, item 14 | — |

## 3. Requisitos funcionais

| ID | Requisito | Status | Evidência | Observação |
|---|---|---|---|---|
| RF01 | Cadastro de usuário | Verificado | `POST /api/auth/register`; testes `test_registration_hashes_password_limits_public_roles_and_logout_revokes_token`, `test_registration_rejects_duplicate_email_ignoring_case_and_whitespace` e `tests/test_password_limits.py` | E-mail repetido responde `409 EMAIL_ALREADY_REGISTERED`, ignorando caixa e espaços. |
| RF02 | Autenticação | Verificado | `/api/auth/login` e `/api/auth/logout`; testes `test_login_rejects_invalid_credentials`, `test_registration_hashes_password_limits_public_roles_and_logout_revokes_token` e `test_login_blocks_email_after_five_consecutive_failures`; migração V7 | Após cinco falhas seguidas, o e-mail fica bloqueado por 15 minutos (`429 LOGIN_RATE_LIMITED`). |
| RF03 | Gerenciamento de perfil | Não entregue | Entregue no PR #87 e revertido no PR #111 | Ver as seções 7 e 8. |
| RF04 | Cadastro de serviço | Verificado | `POST /api/servicos`; teste `test_service_management_catalog_filters_and_file_lifecycle` | — |
| RF05 | Consulta de serviços | Verificado | `GET /api/servicos`; teste `test_health_and_public_catalog` | — |
| RF06 | Busca e filtragem | Verificado | Parâmetros `categoria`, `termo`, `preco_minimo`, `preco_maximo`, `localizacao`, `data_inicio` e `data_fim`; teste `test_service_management_catalog_filters_and_file_lifecycle` | — |
| RF07 | Detalhes do serviço | Implementado | `GET /api/servicos/{id}` devolve os anexos; tela `servico.html` | Sem teste próprio do detalhe. |
| RF08 | Gerenciamento de serviços | Verificado | `PATCH` e `DELETE /api/servicos/{id}`; teste `test_service_edits_respect_ownership_and_active_reservations` | — |
| RF09 | Cadastro de evento | Implementado | `POST /api/eventos`, usado como preparação nos testes de reserva; testes `test_event_accepts_sql_looking_text_as_literal_data` e `test_oversized_user_text_is_rejected` | Os testes cobrem o texto do evento. As validações de data do evento não têm teste próprio. |
| RF10 | Solicitação de reserva | Verificado | `POST /api/reservas`; teste `test_organizer_provider_flow_records_immutable_history` | A concorrência entre solicitações simultâneas é verificada em `tests/test_agenda_concorrente.py`. |
| RF11 | Fila de solicitações | Verificado | `GET /api/reservas` (prestador); teste `test_reservation_queue_and_detail_align_expiration_before_job`; tela `reservas.html`; testes de `tests/test_fila_prestador.py` (só as solicitações dos próprios serviços, filtro por estado, detalhe com evento e solicitante, 403 para outro prestador e persistência) | — |
| RF12 | Análise da solicitação | Verificado | `/analise` e `/decisao`; teste `test_rejection_requires_a_meaningful_reason_and_accepts_a_valid_reason` | — |
| RF13 | Confirmação de reserva | Verificado | `/confirmacao`; testes `test_organizer_provider_flow_records_immutable_history` e `test_concurrent_confirmation_records_only_one_transition` | — |
| RF14 | Cancelamento de reserva | Verificado | `/cancelamento`; três testes de cancelamento (ver HU-08); telas `cancelar.html` e `cancelada.html` | — |
| RF15 | Gerenciamento de eventos | Verificado | `PATCH` e `DELETE /api/eventos/{id}`; mesmos testes da HU-07 | Nome e descrição podem mudar com reserva ativa; período, local e desativação são bloqueados (`409 EVENT_HAS_ACTIVE_RESERVATIONS`). |
| RF16 | Acompanhamento de reservas | Verificado | `GET /api/reservas/{id}`; teste `test_reservation_queue_and_detail_align_expiration_before_job`; telas de estado (`aprovada.html`, `em-analise.html`, `recusada.html` e outras) | — |
| RF17 | Avaliação de serviços | Verificado | Ver HU-10 | O schema recusa o campo `comentario` (`422`), como pede o requisito. |
| RF18 | Histórico e auditoria | Verificado | Tabela `historico_reserva` com gatilho de imutabilidade; teste `test_organizer_provider_flow_records_immutable_history` | — |
| RF19 | Anexos de serviço | Verificado | Ver HU-12 | — |
| RF20 | Administração e moderação | Verificado | Ver HU-13 | — |

## 4. Requisitos não funcionais

| ID | Requisito | Status | Evidência | Observação |
|---|---|---|---|---|
| RNF-01 | Credenciais protegidas | Verificado | `crypt(..., gen_salt('bf', 12))`; testes de cadastro e `tests/test_password_limits.py` | Atende ao nível aceitável (bcrypt com custo ≥ 10). O nível pretendido (Argon2id) não foi adotado. |
| RNF-02 | Integridade concorrente da agenda | Verificado | Restrição `reserva_sem_sobreposicao_ativa`; testes `test_overlapping_active_reservation_returns_conflict`, `test_concurrent_confirmation_records_only_one_transition` e os de `tests/test_agenda_concorrente.py` (duas e seis solicitações simultâneas ao mesmo período e períodos adjacentes) | — |
| RNF-03 | Desempenho do catálogo | Parcial | Teste `test_catalog_returns_200_services_within_rnf03` | O teste mede a API. A medição no navegador (três execuções no DevTools) prevista no requisito não foi registrada. |
| RNF-04 | Responsividade em 360 px | Não verificado | Roteiro em [`VALIDACAO-USUARIO-EVT-24.md`](./VALIDACAO-USUARIO-EVT-24.md) | O próprio documento registra que a sessão e os resultados estão pendentes. O cabeçalho foi ajustado para telas de até 520 px (#139). |
| RNF-05 | Auditoria imutável | Verificado | Gatilho `historico_reserva_imutavel_trg`; testes do fluxo principal, de cancelamento e de expiração | Cobre as transições existentes, inclusive a finalização automática, que registra o histórico com executor nulo (`test_scheduled_job_finalizes_confirmed_reservation_once`). |
| RNF-06 | Isolamento da política de prazo | Parcial | Constante `RESERVATION_RESPONSE_SLA` em `api/eventfy_api/domain.py`; testes `test_expiration_uses_an_explicit_clock_and_the_48_hour_boundary` e demais de `tests/test_domain_rules.py` | A regra das 48 horas está num único ponto, mas duas mensagens em `api/eventfy_api/main.py` escrevem "48 horas" no texto. Mudar o prazo exige alterar os dois arquivos para as mensagens continuarem certas. O teste de Parnas não foi executado. O PR #115 foi fechado em 02/12 porque tornava configurável o SLA de 48 horas, e a EVT-40 manda mantê-lo. A evolução do prazo contratual (45 para 60 dias) foi integrada pelo PR #146 (#61), com a política versionada no domínio (`CONTRACT_POLICY_CUTOVER`) e o SLA de 48 horas mantido. |
| RNF-07 | Autorização por papel e propriedade | Parcial | Testes `test_authorization_enforces_roles_and_ignores_role_claim`, `test_admin_cannot_read_other_users_reservation` e `test_service_edits_respect_ownership_and_active_reservations` | O acesso ao histórico de reserva alheia tem teste (`tests/test_historico_acesso.py`). O `tests/test_moderacao_acesso.py` (PR #148) cobre o não administrador em todas as rotas administrativas, e a #29 foi fechada em 03/12. Continua faltando uma matriz que percorra todas as operações para cada papel. |

## 5. Restrições

| ID | Restrição | Status | Evidência | Observação |
|---|---|---|---|---|
| RE-01 | Cliente e servidor web com API REST JSON | Implementado | `api/eventfy_api/main.py`; telas em `prototipo/` consumindo `js/api.js` | — |
| RE-02 | Banco relacional com transações | Verificado | PostgreSQL 17, migrações versionadas de `db/migrations/` (V1 a V9 em `f025d20`); toda a suíte roda contra o banco | — |
| RE-03 | Privacidade e LGPD | Implementado | [`DADOS-PESSOAIS.md`](../DADOS-PESSOAIS.md) (EVT-32) | Inventário documental. Não há teste automatizado de minimização. |
| RE-04 | Anexos com tipo e tamanho limitados | Verificado | Teste `test_file_upload_rejects_mime_mismatch_and_oversized_content` | — |

## 6. Regras de negócio

| ID | Regra | Status | Evidência | Observação |
|---|---|---|---|---|
| RN01 | Evento pertence a um organizador | Verificado | Teste `test_authorization_enforces_roles_and_ignores_role_claim` (outro organizador recebe 403) | — |
| RN02 | Serviço pertence ao prestador | Verificado | Teste `test_service_edits_respect_ownership_and_active_reservations` | — |
| RN03 | Vínculos obrigatórios da reserva | Implementado | Chaves estrangeiras e `NOT NULL` em `V1__create_relational_schema.sql` | — |
| RN04 | Motivo de recusa obrigatório | Verificado | Teste `test_rejection_requires_a_meaningful_reason_and_accepts_a_valid_reason` | — |
| RN05 | Máquina de estados estrita | Verificado | Transições até `CONFIRMADA`, `RECUSADA`, `CANCELADA`, `EXPIRADA` e `FINALIZADA` cobertas por teste; testes de domínio das transições e `test_scheduled_job_finalizes_confirmed_reservation_once` | A finalização é feita pelo job agendado (PR #117). |
| RN06 | Sem duas reservas confirmadas sobrepostas | Verificado | Restrição `reserva_sem_sobreposicao_ativa`; teste `test_overlapping_active_reservation_returns_conflict` | O banco aplica uma regra mais restritiva (todas as reservas ativas). Ver DA-01 em [`TESTES.md`](../TESTES.md). |
| RN07 | Auditoria imutável | Verificado | Ver RNF-05 | — |
| RN08 | Períodos de disponibilidade | Verificado | Rotas de disponibilidade; migração V5; teste `test_overlapping_active_reservation_returns_conflict` | Fronteira semiaberta. Ver DA-02 em `TESTES.md`. |
| RN09 | Cancelamento justificado | Verificado | Ver HU-08 | — |
| RN10 | Evento com reserva ativa | Verificado | Teste `test_event_management_enforces_active_reservation_rules` (`409 EVENT_HAS_ACTIVE_RESERVATIONS` ao mudar período ou local e ao desativar) | O teste usa uma reserva `SOLICITADA`. `EM_ANALISE`, `APROVADA` e `CONFIRMADA` também contam como ativas no código, mas não têm teste próprio. |
| RN11 | Serviço com reserva ativa | Verificado | Teste `test_service_edits_respect_ownership_and_active_reservations` | — |
| RN12 | Avaliação única | Verificado | `test_owner_rates_a_finalized_reservation_only_once`; restrição `UNIQUE` em `avaliacao.id_reserva` (V1) | — |
| RN13 | Escopo do administrador | Verificado | Ver HU-13 | — |

## 7. Itens não entregues e justificativa

| Item | Justificativa | Destino |
|---|---|---|
| RF03 (perfil) | A implementação do PR #87 foi revertida no PR #111 em 27/11/2026 e não voltou ao `main`. | Pendente. Precisa de novo PR. |
| Notificações (CA-01.1, CA-02.1, CA-02.2 e fluxos 4a e 6b) | Nenhum mecanismo de notificação foi especificado em RF ou RNF. O acompanhamento acontece pela fila e pelas telas de estado. | Fora do escopo entregue. Registrar como mudança de requisito se a equipe aceitar. |

## 8. Histórico de mudanças de requisito

| Data | Mudança | Origem | Situação |
|---|---|---|---|
| 03/09/2026 a 28/10/2026 | Linhas de base dos requisitos | Seção 12 de `REQUISITOS.md` | Registradas |
| 27/11/2026 | Perfil (RF03) entregue e depois revertido | PRs #87 e #111 | RF03 volta a pendente |
| 30/11/2026 | Pedido de mudança adaptativa: prazo de 45 para 60 dias | #60, PR #125 | Implementada. O pedido de mudança entrou pelo PR #153, que substituiu o #125, e o prazo contratual pelo PR #146 (#61), com a migração V9 e o corte em 02/12/2026 (`docs/PEDIDO-MUDANCA-ADAPTATIVA-EVT-40.md`, seção 10). O PR #115, que divergia, foi fechado em 02/12. |
| Aberta | DA-01: a RN06 limita o conflito a `CONFIRMADA`, mas o banco considera todas as reservas ativas | `TESTES.md` | Aguarda decisão do backend e da arquitetura |
| Aberta | DA-02: o banco usa intervalo semiaberto, e o diagrama descreve intervalo fechado | `TESTES.md` | Aguarda decisão do backend e da arquitetura |

Cada decisão tomada sobre esses itens deve gerar uma linha na seção 12 de `REQUISITOS.md`.

## 9. Resumo

| Status | HU | RF | RNF | RE | RN | Total |
|---|---:|---:|---:|---:|---:|---:|
| Verificado | 9 | 17 | 3 | 2 | 12 | 43 |
| Implementado | 0 | 2 | 0 | 2 | 1 | 5 |
| Parcial | 3 | 0 | 3 | 0 | 0 | 6 |
| Em revisão | 0 | 0 | 0 | 0 | 0 | 0 |
| Não verificado | 0 | 0 | 1 | 0 | 0 | 1 |
| Não entregue | 0 | 1 | 0 | 0 | 0 | 1 |
| Fora de escopo | 2 | 0 | 0 | 0 | 0 | 2 |
| **Total** | **14** | **20** | **7** | **4** | **13** | **58** |

## 10. Atualização

A matriz deve ser reavaliada a cada PR integrado ao `main` até a entrega. Ao integrar um PR citado aqui:

1. Mudar o status do item para **Verificado** ou **Implementado**, conforme houver teste.
2. Trocar a referência ao PR pelo caminho do código ou pelo nome do teste.
3. Atualizar o commit avaliado no cabeçalho e o resumo da seção 9.
