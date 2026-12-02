# Matriz de escopo entregue — EventFy

> **Issue:** [#66 — EVT-46: Avaliar escopo entregue contra requisitos](https://github.com/dudanegreiro/EventFy/issues/66)
>
> **Posição avaliada:** `main` no commit `13659fa` (02/12/2026). Pull requests abertos aparecem como evidência pendente e **não** contam como entrega.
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
| HU-04 | Acompanhamento e trilha de auditoria | Verificado | `GET /api/reservas/{id}/historico`; teste `test_admin_cannot_read_other_users_reservation`; gatilho `historico_reserva_imutavel_trg` (V1); tela `historico.html` ligada à API | A tela não tem teste automatizado próprio; a regra é verificada na API. |
| HU-05 | Catálogo com busca e filtros | Verificado | `GET /api/servicos`; testes `test_health_and_public_catalog`, `test_service_management_catalog_filters_and_file_lifecycle` e `test_catalog_returns_200_services_within_rnf03`; tela `catalogo.html` | — |
| HU-06 | Cadastro e gerenciamento de serviços | Verificado | Rotas `/api/servicos` e `/api/prestador/servicos`; testes `test_service_management_catalog_filters_and_file_lifecycle` e `test_service_edits_respect_ownership_and_active_reservations` | Sem tela de gerenciamento para o prestador. |
| HU-07 | Cadastro e gerenciamento de eventos | Parcial | `POST /api/eventos` e `GET /api/eventos` | A edição e as regras com reserva ativa estão em revisão no PR #127 (#34). |
| HU-08 | Cancelamento justificado | Verificado | `POST /api/reservas/{id}/cancelamento`; testes `test_organizer_cancels_approved_reservation_and_releases_schedule`, `test_confirmed_reservation_can_be_cancelled_by_provider` e `test_cancellation_after_event_start_is_rejected` | As telas `cancelar.html` e `cancelada.html` usam a API. Elas não têm teste automatizado próprio; a regra é verificada na API. |
| HU-09 | Expiração automática por SLA de 48 horas | Parcial | Expiração na consulta (`_expire_if_overdue`); rota `POST /api/jobs/reservas/expiracoes`; testes `test_expiration_job_expires_each_unanswered_stage` e `test_reservation_queue_and_detail_align_expiration_before_job` | A execução agendada está em revisão (PR #113, #41, e PR #117, #58). |
| HU-10 | Avaliação após finalização | Não entregue | — | Ver a seção 7. |
| HU-11 | Pagamento online | Fora de escopo | Backlog, item 11 | — |
| HU-12 | Anexos de serviço | Verificado | `POST /api/servicos/{id}/arquivos`; testes `test_service_management_catalog_filters_and_file_lifecycle` e `test_file_upload_rejects_mime_mismatch_and_oversized_content` | Os arquivos ficam no diretório `LOCAL_DOS_ARQUIVOS`, fora do banco (RE-04). |
| HU-13 | Contas e moderação | Em revisão | PR #112 (#40); teste `test_inactive_user_cannot_login_or_use_an_existing_token` | Uma conta inativa já é bloqueada no `main`. As ações do administrador estão no #112. |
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
| RF10 | Solicitação de reserva | Verificado | `POST /api/reservas`; teste `test_organizer_provider_flow_records_immutable_history` | A concorrência entre solicitações está em revisão (PR #133). |
| RF11 | Fila de solicitações | Verificado | `GET /api/reservas` (prestador); teste `test_reservation_queue_and_detail_align_expiration_before_job`; tela `reservas.html` | — |
| RF12 | Análise da solicitação | Verificado | `/analise` e `/decisao`; teste `test_rejection_requires_a_meaningful_reason_and_accepts_a_valid_reason` | — |
| RF13 | Confirmação de reserva | Verificado | `/confirmacao`; testes `test_organizer_provider_flow_records_immutable_history` e `test_concurrent_confirmation_records_only_one_transition` | — |
| RF14 | Cancelamento de reserva | Verificado | `/cancelamento`; três testes de cancelamento (ver HU-08); telas `cancelar.html` e `cancelada.html` | — |
| RF15 | Gerenciamento de eventos | Parcial | `GET /api/eventos` | A edição está em revisão (PR #127). |
| RF16 | Acompanhamento de reservas | Verificado | `GET /api/reservas/{id}`; teste `test_reservation_queue_and_detail_align_expiration_before_job`; telas de estado (`aprovada.html`, `em-analise.html`, `recusada.html` e outras) | — |
| RF17 | Avaliação de serviços | Não entregue | — | Ver a seção 7. |
| RF18 | Histórico e auditoria | Verificado | Tabela `historico_reserva` com gatilho de imutabilidade; teste `test_organizer_provider_flow_records_immutable_history` | — |
| RF19 | Anexos de serviço | Verificado | Ver HU-12 | — |
| RF20 | Administração e moderação | Em revisão | PR #112 (#40) | — |

## 4. Requisitos não funcionais

| ID | Requisito | Status | Evidência | Observação |
|---|---|---|---|---|
| RNF-01 | Credenciais protegidas | Verificado | `crypt(..., gen_salt('bf', 12))`; testes de cadastro e `tests/test_password_limits.py` | Atende ao nível aceitável (bcrypt com custo ≥ 10). O nível pretendido (Argon2id) não foi adotado. |
| RNF-02 | Integridade concorrente da agenda | Parcial | Restrição `reserva_sem_sobreposicao_ativa`; testes `test_overlapping_active_reservation_returns_conflict` e `test_concurrent_confirmation_records_only_one_transition` | O teste com duas solicitações simultâneas, que é o "como verificar" do requisito, está em revisão (PR #133). |
| RNF-03 | Desempenho do catálogo | Parcial | Teste `test_catalog_returns_200_services_within_rnf03` | O teste mede a API. A medição no navegador (três execuções no DevTools) prevista no requisito não foi registrada. |
| RNF-04 | Responsividade em 360 px | Não verificado | Roteiro em [`VALIDACAO-USUARIO-EVT-24.md`](./VALIDACAO-USUARIO-EVT-24.md) | O próprio documento registra que a sessão e os resultados estão pendentes. O cabeçalho foi ajustado para telas de até 520 px (#139). |
| RNF-05 | Auditoria imutável | Verificado | Gatilho `historico_reserva_imutavel_trg`; testes do fluxo principal, de cancelamento e de expiração | Cobre as transições existentes. A transição para `FINALIZADA` ainda não existe (RN05). |
| RNF-06 | Isolamento da política de prazo | Parcial | Constante `RESERVATION_RESPONSE_SLA` em `api/eventfy_api/domain.py`; testes `test_expiration_uses_an_explicit_clock_and_the_48_hour_boundary` e demais de `tests/test_domain_rules.py` | A regra das 48 horas está num único ponto, mas duas mensagens em `api/eventfy_api/main.py` escrevem "48 horas" no texto. Mudar o prazo exige alterar os dois arquivos para as mensagens continuarem certas. O teste de Parnas não foi executado. O prazo configurável está em revisão (PR #115, #61). |
| RNF-07 | Autorização por papel e propriedade | Parcial | Testes `test_authorization_enforces_roles_and_ignores_role_claim`, `test_admin_cannot_read_other_users_reservation` e `test_service_edits_respect_ownership_and_active_reservations` | A matriz completa de operação por papel está pendente na #29. |

## 5. Restrições

| ID | Restrição | Status | Evidência | Observação |
|---|---|---|---|---|
| RE-01 | Cliente e servidor web com API REST JSON | Implementado | `api/eventfy_api/main.py`; telas em `prototipo/` consumindo `js/api.js` | — |
| RE-02 | Banco relacional com transações | Verificado | PostgreSQL 17, migrações V1 a V5 e V7; toda a suíte roda contra o banco | — |
| RE-03 | Privacidade e LGPD | Implementado | [`DADOS-PESSOAIS.md`](../DADOS-PESSOAIS.md) (EVT-32) | Inventário documental. Não há teste automatizado de minimização. |
| RE-04 | Anexos com tipo e tamanho limitados | Verificado | Teste `test_file_upload_rejects_mime_mismatch_and_oversized_content` | — |

## 6. Regras de negócio

| ID | Regra | Status | Evidência | Observação |
|---|---|---|---|---|
| RN01 | Evento pertence a um organizador | Verificado | Teste `test_authorization_enforces_roles_and_ignores_role_claim` (outro organizador recebe 403) | — |
| RN02 | Serviço pertence ao prestador | Verificado | Teste `test_service_edits_respect_ownership_and_active_reservations` | — |
| RN03 | Vínculos obrigatórios da reserva | Implementado | Chaves estrangeiras e `NOT NULL` em `V1__create_relational_schema.sql` | — |
| RN04 | Motivo de recusa obrigatório | Verificado | Teste `test_rejection_requires_a_meaningful_reason_and_accepts_a_valid_reason` | — |
| RN05 | Máquina de estados estrita | Parcial | Transições até `CONFIRMADA`, `RECUSADA`, `CANCELADA` e `EXPIRADA` cobertas por teste | Não há transição para `FINALIZADA`. A rotina de finalização está em revisão (PR #117, #58). |
| RN06 | Sem duas reservas confirmadas sobrepostas | Verificado | Restrição `reserva_sem_sobreposicao_ativa`; teste `test_overlapping_active_reservation_returns_conflict` | O banco aplica uma regra mais restritiva (todas as reservas ativas). Ver DA-01 em [`TESTES.md`](../TESTES.md). |
| RN07 | Auditoria imutável | Verificado | Ver RNF-05 | — |
| RN08 | Períodos de disponibilidade | Verificado | Rotas de disponibilidade; migração V5; teste `test_overlapping_active_reservation_returns_conflict` | Fronteira semiaberta. Ver DA-02 em `TESTES.md`. |
| RN09 | Cancelamento justificado | Verificado | Ver HU-08 | — |
| RN10 | Evento com reserva ativa | Em revisão | PR #127 (#34) | Sem edição de evento no `main`, a regra ainda não tem o que proteger. |
| RN11 | Serviço com reserva ativa | Verificado | Teste `test_service_edits_respect_ownership_and_active_reservations` | — |
| RN12 | Avaliação única | Não entregue | — | Ver a seção 7. |
| RN13 | Escopo do administrador | Em revisão | PR #112 (#40) | — |

## 7. Itens não entregues e justificativa

| Item | Justificativa | Destino |
|---|---|---|
| HU-10, RF17 e RN12 (avaliação) | A avaliação depende do estado `FINALIZADA`, que ainda não é atingido (RN05). A prioridade no backlog é **Desejável**. A issue #38 continua em A Fazer. | Pendente. Só pode começar depois da rotina de finalização (PR #117). |
| RF03 (perfil) | A implementação do PR #87 foi revertida no PR #111 em 27/11/2026 e não voltou ao `main`. | Pendente. Precisa de novo PR. |
| Notificações (CA-01.1, CA-02.1, CA-02.2 e fluxos 4a e 6b) | Nenhum mecanismo de notificação foi especificado em RF ou RNF. O acompanhamento acontece pela fila e pelas telas de estado. | Fora do escopo entregue. Registrar como mudança de requisito se a equipe aceitar. |

## 8. Histórico de mudanças de requisito

| Data | Mudança | Origem | Situação |
|---|---|---|---|
| 03/09/2026 a 28/10/2026 | Linhas de base dos requisitos | Seção 12 de `REQUISITOS.md` | Registradas |
| 27/11/2026 | Perfil (RF03) entregue e depois revertido | PRs #87 e #111 | RF03 volta a pendente |
| 30/11/2026 | Pedido de mudança adaptativa: prazo de 45 para 60 dias | #60, PR #125 | Em revisão. Diverge do PR #115 quanto a qual prazo muda. |
| Aberta | DA-01: a RN06 limita o conflito a `CONFIRMADA`, mas o banco considera todas as reservas ativas | `TESTES.md` | Aguarda decisão do backend e da arquitetura |
| Aberta | DA-02: o banco usa intervalo semiaberto, e o diagrama descreve intervalo fechado | `TESTES.md` | Aguarda decisão do backend e da arquitetura |

Cada decisão tomada sobre esses itens deve gerar uma linha na seção 12 de `REQUISITOS.md`.

## 9. Resumo

| Status | HU | RF | RNF | RE | RN | Total |
|---|---:|---:|---:|---:|---:|---:|
| Verificado | 6 | 14 | 2 | 2 | 8 | 32 |
| Implementado | 0 | 2 | 0 | 2 | 1 | 5 |
| Parcial | 4 | 1 | 4 | 0 | 1 | 10 |
| Em revisão | 1 | 1 | 0 | 0 | 2 | 4 |
| Não verificado | 0 | 0 | 1 | 0 | 0 | 1 |
| Não entregue | 1 | 2 | 0 | 0 | 1 | 4 |
| Fora de escopo | 2 | 0 | 0 | 0 | 0 | 2 |
| **Total** | **14** | **20** | **7** | **4** | **13** | **58** |

## 10. Atualização

A matriz deve ser reavaliada a cada PR integrado ao `main` até a entrega. Ao integrar um PR citado aqui:

1. Mudar o status do item para **Verificado** ou **Implementado**, conforme houver teste.
2. Trocar a referência ao PR pelo caminho do código ou pelo nome do teste.
3. Atualizar o commit avaliado no cabeçalho e o resumo da seção 9.
