# Pedido de Mudança Adaptativa — EVT-40 / Issue #60

| Campo | Registro |
|---|---|
| Identificador | PMA-EVT-40-001 |
| Issue de origem | [#60 — EVT-40: Planejar evolução do prazo de 45 para 60 dias](https://github.com/dudanegreiro/EventFy/issues/60) |
| Tipo | Mudança adaptativa de requisito e política de prazo |
| Responsável | Eduarda Negreiro |
| Apoio técnico | Igor Anicezio Oliveira |
| Data da solicitação | 19/11/2026 |
| Origem | Solicitação registrada por Gustavo Bringel na issue #60 do GitHub, classificada como `documentation`, `P1` e `maintenance` |
| Situação da decisão | Implementada no PR #146 (EVT-41, #61), com a migração V9. Data efetiva confirmada: 2026-12-02 |

## 1. Registro da necessidade

### 1.1 Requisito afetado

O requisito afetado é a política de prazo contratual da EVT-40: evoluir o prazo de **45 dias para 60 dias**. O pedido deve ser separado do SLA operacional de reservas atualmente implementado pelo EventFy, que expira reservas sem resposta após **48 horas** nos estados `SOLICITADA`, `EM_ANALISE` e `APROVADA`.

Esta separação é necessária porque a documentação atual descreve o SLA de 48 horas em `docs/REQUISITOS.md`, `docs/API.md`, `docs/diagrams/estados-reserva.md` e no backend. Não há, no modelo atual, um campo que represente prazo contratual de 45 dias.

### 1.2 Motivo da mudança

O prazo de 45 dias deixou de atender à necessidade operacional identificada pela equipe. A mudança já estava prevista na arquitetura: o `ARQUITETURA.md` coloca a política de prazo no domínio "para que uma mudança de 45 para 60 dias tenha um único ponto de alteração". A ampliação para 60 dias deve oferecer maior previsibilidade para contratos de eventos com planejamento mais longo, sem modificar contratos já iniciados nem o mecanismo de expiração de reservas por falta de resposta.

### 1.3 Origem e contexto

O pedido foi aberto em 19/11/2026 no GitHub por Gustavo Bringel, atribuído a `dudanegreiro`, com apoio de Igor Anicezio Oliveira. A issue solicita um pedido adaptativo formal, análise de impactos, regra de transição, migração, retrocompatibilidade, estimativa e responsável.

## 2. Escopo e premissas

### 2.1 Escopo incluído

- Formalizar a alteração de 45 para 60 dias.
- Versionar a política por contrato, preservando o prazo que vigorava na sua criação.
- Aplicar 60 dias somente a contratos iniciados a partir da data efetiva aprovada.
- Manter o SLA de 48 horas para resposta e confirmação de reservas.
- Preparar requisitos, modelo de dados, testes, código e documentação para uma implementação posterior.

### 2.2 Fora do escopo

- Alterar a expiração de 48 horas de reservas. A implementação desta mudança, na EVT-41 (#61), deve tornar configurável o **prazo contratual**, e não o SLA de 48 horas.
- Recalcular ou reabrir contratos já iniciados.
- Alterar estados da reserva, regras de cancelamento ou agenda.
- Criar cobrança, notificação ou integração externa sem requisito específico.
- Definir prazo jurídico definitivo sem validação do responsável pelo negócio.

### 2.3 Premissas de implementação

1. “Contrato iniciado” significa a contratação que alcançou `CONFIRMADA`, ou o primeiro estado contratual definido pelo requisito de negócio na implementação.
2. A data efetiva será definida antes do merge da implementação, em formato ISO 8601 e com fuso horário do sistema.
3. O prazo será armazenado como política aplicada ao contrato, e não apenas como uma constante global mutável.
4. A política de 48 horas continuará sendo uma regra independente para `SOLICITADA`, `EM_ANALISE` e `APROVADA`.

## 3. Análise de impacto

### 3.1 Impacto nos requisitos

| Artefato | Impacto | Ação planejada |
|---|---|---|
| EVT-40 / Issue #60 | Alto | Registrar 45 dias como regra anterior e 60 dias como regra nova, com data efetiva. |
| RF/RN de reserva e contratação | Médio | Acrescentar a definição de prazo contratual sem alterar as transições de reserva. |
| RN05 / expiração | Nenhum para o SLA | Manter 48 horas; revisar textos somente para evitar ambiguidade entre SLA e prazo contratual. |
| Critérios de aceitação | Alto | Criar casos para contrato antigo, contrato novo, data limite, fuso horário e ausência de prazo versionado. |
| RNF-06 / isolamento de políticas | Positivo | Concentrar a política de prazo em um ponto de domínio/configuração, conforme o critério de Parnas. |

### 3.2 Impacto no modelo de dados

O modelo atual não possui prazo contratual. A opção recomendada é adicionar uma política explícita na entidade `RESERVA` ou na futura entidade de contrato, por exemplo:

```text
prazo_contratual_dias smallint NOT NULL CHECK (prazo_contratual_dias > 0)
politica_prazo_versao varchar(30) NOT NULL
```

Alternativamente, a regra pode ser uma tabela de políticas versionadas:

```text
politica_prazo_contratual (
    versao,
    dias,
    vigencia_inicio,
    vigencia_fim,
    criada_em
)
```

A decisão preliminar é armazenar o valor efetivamente aplicado no contrato/reserva e a versão da política. Isso impede que uma alteração futura de configuração reescreva o comportamento histórico.

Não é permitido substituir a coluna de prazo do SLA de 48 horas por 60 dias: são conceitos, eventos e critérios de expiração diferentes.

### 3.3 Impacto nos testes

Deverão ser acrescentados testes de unidade e integração para:

- contrato criado antes da data efetiva receber 45 dias;
- contrato criado na data efetiva seguir a regra definida para a fronteira;
- contrato criado depois da data efetiva receber 60 dias;
- contrato antigo manter 45 dias mesmo após alteração da política global;
- prazo de 48 horas das reservas permanecer inalterado;
- valor inválido, ausência de versão ou data sem fuso serem rejeitados;
- migração preencher contratos existentes de forma determinística;
- registros de auditoria identificarem a política aplicada.

O teste de regressão deve continuar cobrindo expiração em 48 horas nos três estados de espera.

### 3.4 Impacto no código

O código deverá ser alterado somente após a decisão de produto confirmar o campo e o marco de início. A implementação esperada é:

- criar uma política de prazo isolada no domínio;
- aplicar a política no ponto em que o contrato/reserva é iniciado;
- persistir o prazo e sua versão;
- impedir que leituras posteriores consultem somente o valor global atual;
- manter `_expire_if_overdue` e `_expire_overdue_reservations` regidos por 48 horas;
- manter mensagens, auditoria e respostas da API coerentes com cada prazo.

Não se recomenda espalhar literais `45` ou `60` pelos handlers, schemas e testes.

### 3.5 Impacto na documentação

Deverão ser atualizados, durante a implementação:

- `docs/REQUISITOS.md`, com o requisito e os critérios de aceitação;
- `docs/API.md`, se o prazo for exibido ou recebido pela API;
- `docs/diagrams/estados-reserva.md`, somente se o diagrama precisar distinguir os prazos;
- `docs/PROJETO.md` ou documento de política de domínio, com a decisão e o isolamento;
- `TESTES.md`, com os casos de transição e compatibilidade;
- `CHANGELOG.md`, no release que entregar a funcionalidade;
- este documento, atualizando a decisão de “planejamento” para “implementada” e registrando a migration aplicada.

### 3.6 Impacto em processos existentes

- O fluxo de revisão continua obrigatório por Pull Request.
- A alteração deve ser implementada em branch `docs/` para esta documentação e em branch `feat/` para o código posterior.
- A migração deve ser incremental, versionada e executável sobre banco existente.
- O responsável pelo requisito deve aprovar a data efetiva; o apoio técnico deve revisar modelo, código e testes.
- A demonstração deve comprovar, no mínimo, um contrato antigo e um novo.

## 4. Regra de transição

### 4.1 Contratos iniciados antes da mudança

Contratos iniciados antes da data efetiva permanecem com **45 dias**, ainda que sejam consultados, editados ou finalizados depois da mudança. O prazo é congelado no momento de início e não é recalculado retroativamente.

### 4.2 Contratos iniciados após a mudança

Contratos iniciados a partir da data efetiva recebem **60 dias**, desde que atendam aos critérios de elegibilidade da nova política e tenham a versão da política persistida.

### 4.3 Fronteira da data efetiva

Como regra inicial, a data efetiva é inclusiva: `inicio_contrato >= data_efetiva` aplica 60 dias; `inicio_contrato < data_efetiva` aplica 45 dias. A comparação deve usar UTC ou o fuso oficial do sistema, sempre com timestamp completo.

### 4.4 Critérios de aplicação

1. O contrato deve ter uma data de início válida.
2. A data deve ser comparada com a data efetiva versionada.
3. O sistema deve persistir `prazo_contratual_dias` e `politica_prazo_versao`.
4. Alterações posteriores na política não modificam contratos já iniciados.
5. O SLA de resposta de 48 horas é avaliado separadamente e continua aplicável às reservas pendentes.

## 5. Migração e compatibilidade

### 5.1 Estratégia de migração

1. Criar migration incremental, sem editar migrations já aplicadas.
2. Adicionar os campos de prazo/versão como inicialmente preenchíveis durante a migração.
3. Preencher registros existentes com `45` e a versão `pma-45d-v1`, usando a data de início já persistida.
4. Validar contagem de registros preenchidos e ausência de nulos.
5. Aplicar `NOT NULL` e `CHECK` após o backfill validado.
6. Atualizar API, domínio e testes em uma mudança coerente.
7. Fazer rollout em ambiente de homologação, conferir contratos antigos e novos e somente então promover.

Não deve haver alteração destrutiva, arredondamento silencioso de datas ou reprocessamento automático de contratos.

### 5.2 Retrocompatibilidade

- Clientes que não conhecem os novos campos continuam consumindo as rotas existentes, se o contrato de API não exigir novos campos de entrada.
- Respostas podem expor os campos novos como opcionais durante a fase de transição.
- Dados antigos permanecem válidos por receberem a versão `pma-45d-v1`.
- O comportamento do SLA de 48 horas e dos estados atuais permanece compatível.
- Exportações e consultas antigas não devem perder contratos existentes.

### 5.3 Riscos identificados

| Risco | Probabilidade | Impacto | Mitigação |
|---|---:|---:|---|
| Confundir prazo contratual com SLA de 48 horas | Média | Alto | Nomear políticas separadamente, documentar a distinção e manter testes de regressão. |
| Data efetiva ambígua ou sem fuso | Média | Alto | Timestamp ISO 8601, regra inclusiva e validação centralizada. |
| Contratos antigos serem recalculados | Baixa | Alto | Persistir prazo e versão no início; migration com backfill explícito. |
| Cliente quebrar ao receber novos campos | Baixa | Médio | Tornar campos aditivos e manter entradas antigas compatíveis. |
| Backfill incompleto | Baixa | Alto | Contagem antes/depois, `NOT NULL`, constraint e execução em banco isolado. |
| Escopo jurídico/comercial diferente do assumido | Média | Alto | Aprovação da data efetiva e da definição de “contrato iniciado” antes da implementação. |

### 5.4 Cenários de falha

- Falha de migration: interromper o rollout, restaurar backup e não liberar a versão.
- Falha ao resolver a política: rejeitar a criação do contrato com erro explícito, sem gravar registro parcial.
- Data inválida: retornar erro de validação, sem escolher 45 ou 60 por padrão silencioso.
- Política ausente em contrato legado: executar rotina de saneamento controlada ou bloquear a operação até corrigir o dado; nunca inferir com base apenas na data atual.
- Job de expiração confundindo políticas: manter o job de 48 horas isolado e coberto por teste de regressão.

## 6. Decisão final da equipe

### 6.1 Alternativas avaliadas

| Alternativa | Avaliação |
|---|---|
| Alterar uma constante global de 45 para 60 | Rejeitada: não preserva contratos antigos e favorece regressão. |
| Aplicar 60 dias a todos os contratos existentes | Rejeitada: quebra retrocompatibilidade e altera acordos já iniciados. |
| Manter 45 dias indefinidamente | Rejeitada: não atende à necessidade registrada na issue. |
| Versionar a política e congelar o prazo no início do contrato | Escolhida: preserva histórico, permite evolução e limita o impacto. |

### 6.2 Solução escolhida

Adotar política versionada de prazo contratual: `pma-45d-v1` para contratos iniciados antes da data efetiva e `pma-60d-v2` para contratos iniciados a partir dela. O prazo será persistido no contrato/reserva e não será alterado por futuras mudanças globais.

O SLA operacional de expiração em 48 horas permanece inalterado.

### 6.3 Justificativa

A alternativa escolhida atende à evolução solicitada, evita reescrita histórica, reduz o risco de migração, preserva clientes existentes e respeita o isolamento de políticas previsto no projeto. Também torna auditável qual regra foi aplicada a cada contrato.

### 6.4 Estimativa e participantes

| Item | Registro |
|---|---|
| Estimativa | 3 pontos / 1 a 2 dias de trabalho, incluindo migration, domínio, API, testes e documentação |
| Responsável pelo pedido | Eduarda Negreiro |
| Responsável pela implementação | Gustavo Bringel, na EVT-41 (#61) |
| Apoio técnico | Igor Anicezio Oliveira |
| Participantes da análise | Eduarda Negreiro, Igor Anicezio Oliveira e Gustavo Bringel, que originou a solicitação e vai implementar |
| Dependência | Confirmação do marco efetivo e da definição de contrato iniciado pelo responsável de produto |

## 7. Rastreabilidade dos critérios da issue

| Critério | Evidência neste documento |
|---|---|
| Pedido registrado | Cabeçalho e seção 1 |
| Motivo documentado | Seção 1.2 |
| Data documentada | Tabela inicial e seção 1.3 |
| Origem documentada | Tabela inicial e seção 1.3 |
| Impacto em requisitos analisado | Seção 3.1 |
| Impacto em dados analisado | Seção 3.2 |
| Impacto em testes analisado | Seção 3.3 |
| Impacto em código analisado | Seção 3.4 |
| Impacto em documentação analisado | Seção 3.5 |
| Impacto em processos analisado | Seção 3.6 |
| Regra para contratos antigos | Seção 4.1 |
| Regra para contratos novos | Seção 4.2 |
| Critérios de aplicação | Seção 4.4 |
| Migração documentada | Seção 5.1 |
| Retrocompatibilidade documentada | Seção 5.2 |
| Riscos e falhas tratados | Seções 5.3 e 5.4 |
| Estimativa registrada | Seção 6.4 |
| Responsável identificado | Tabela inicial e seção 6.4 |

## 8. Resumo executivo

A equipe aprovou o planejamento da mudança adaptativa de 45 para 60 dias, condicionando a implementação à definição formal da data efetiva e do significado de contrato iniciado. A solução escolhida versiona e congela o prazo por contrato: mantém 45 dias para contratos antigos e aplica 60 dias aos novos. A migração será incremental e não destrutiva. O SLA de 48 horas para resposta de reservas não será alterado.

## 9. Validação da documentação

Para validar a entrega:

1. Conferir todos os itens da matriz de rastreabilidade da seção 7.
2. Verificar que a data da solicitação coincide com a abertura da issue #60.
3. Confirmar que a regra de fronteira é determinística e usa fuso horário.
4. Confirmar que a migration proposta preenche registros antigos sem apagar dados.
5. Revisar os cenários de falha e as mitigações com o apoio técnico.
6. Validar que nenhuma seção propõe alterar o SLA de 48 horas.
7. Executar o teste automatizado `tests/test_evt40_adaptive_change_doc.py`.

## 10. Registro da implementação

| Item | Registro |
|---|---|
| Implementação | PR #146 (EVT-41, #61) |
| Migração aplicada | `V9`, que grava o prazo contratual e a política em cada reserva e preenche as reservas existentes com 45 dias (`pma-45d-v1`) |
| Políticas | `pma-45d-v1` (45 dias) antes da data efetiva e `pma-60d-v2` (60 dias) a partir dela |
| Data efetiva confirmada | 2026-12-02 |
| SLA de 48 horas | Não foi alterado |
