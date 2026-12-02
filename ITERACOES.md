# Iterações

Este arquivo registra, por iteração, **o que a equipe planejou, o que concluiu e o que aprendeu**. O `PROCESSO.md` diz como a equipe trabalha; este arquivo diz o que aconteceu de fato (livro, Capítulo 8, seção 8.11).

**Como ler os números**

- **Concluído** é o item que cumpre a Definição de Pronto (`PROCESSO.md`, seção 4): integrado ao **`main`** por Pull Request revisado e aprovado por outra pessoa. Item com PR aberto, ou integrado só em ramo intermediário, **não conta**.
- **Velocidade** é a soma dos pontos dos itens concluídos na iteração.
- Todo número tem a fonte ao lado, para outra pessoa conferir.
- Datas e horários estão em UTC, como o GitHub exibe. Dados coletados em **24/11/2026, por volta de 17h30 UTC**.
- Quem atualiza: Thalita (@thalist), com apoio de todos (issues #31 e #67). Toda alteração entra por Pull Request revisado por outra pessoa.

> **Estado deste arquivo:** primeira versão. Itens marcados com **[A CONFIRMAR]** dependem de uma resposta da equipe e não foram preenchidos por suposição. A retrospectiva da Iteração 1 está completa; a da Iteração 2 ainda não existe, porque ela termina em 26/11.

---

## Replanejamento até a demonstração de 03/12 (proposta)

Faltam 9 dias para a apresentação do sistema funcionando. O livro (cap. 8) manda que o que não terminou **volte ao backlog sem mudar a duração da iteração**, então o replanejamento ordena o que falta pelo que a demonstração precisa. A ordem abaixo é uma **proposta para a equipe decidir**.

A demonstração precisa mostrar o fluxo principal funcionando de ponta a ponta: o organizador cria um evento e solicita uma reserva, o prestador analisa e aprova ou recusa, e o organizador confirma (HU-01 a HU-04, `docs/REQUISITOS.md`).

| Prioridade | O que precisa acontecer | Itens | Quem (proposta) | Prazo-alvo |
|---|---|---|---|---|
| 1 | **Levar a API e os testes ao `main`**: resolver os três comentários [Bloqueia] do Igor e integrar o ramo `feat/service-catalog-management` ao `main` | #23 a #26 (EVT-03 a 06) | Gustavo, revisão do Igor | 26/11 |
| 2 | **Tela ligada à API**: eventos, solicitação, análise, confirmação e histórico | #27 (EVT-07), #34, #35, #37 | José | 28/11 |
| 3 | **Testes e verificação automática no GitHub** | #29, #30, #43, #47 | Thalita, Igor, Gustavo | 29/11 |
| 4 | **Sistema no ar**, com verificação de saúde e a versão | #53 a #57 | Igor, Gustavo | 01/12 |
| 5 | **Documentação de entrega e versão v1.0.0** | #32, #44, #59, #64, #65, #66, #68 | Eduarda, Thalita | 02/12 |
| 6 | Retrospectiva e dívida técnica | #63, #67 | Thalita | 02/12 |

**Candidatos a ficar de fora, para a equipe decidir [A CONFIRMAR]:** #38 avaliação, #39 anexos de serviço, #40 moderação administrativa, #41 expiração automática, #36 cancelamento justificado. O que for cortado deve aparecer como "não entregue" na matriz de escopo (#66), não escondido. O livro valoriza dizer com honestidade o que não ficou pronto.

**Risco principal:** o item 1 bloqueia os itens 2, 3 e 4. Sem a API no `main`, não há o que ligar à tela, testar na integração contínua ou colocar no ar.

---

## Iteração 2 (23 a 26 de novembro)

**Meta:** [A CONFIRMAR]. Sugestão: a API do fluxo principal está no `main`, e o organizador consegue criar um evento e solicitar uma reserva pela tela.

**Capacidade:** [A CONFIRMAR] pessoas equivalentes; previsão de [A CONFIRMAR] pontos.

| Item | Responsável | Pontos | Situação em 24/11 |
|---|---|---:|---|
| #33 EVT-13 Cadastro de contas e perfil | Gustavo | sem estimativa | Em progresso |
| #34 EVT-14 Criação e gerenciamento de eventos | José | sem estimativa | A fazer |
| #35 EVT-15 Fila e detalhe das solicitações do prestador | José | sem estimativa | A fazer |
| #36 EVT-16 Cancelamento justificado | Gustavo | sem estimativa | A fazer |
| #37 EVT-17 Acompanhamento do estado e histórico | José | sem estimativa | A fazer |
| #38 EVT-18 Avaliação única após finalização | José | sem estimativa | A fazer |
| #39 EVT-19 Anexos de serviço | Gustavo | sem estimativa | A fazer |
| #40 EVT-20 Moderação administrativa | Gustavo | sem estimativa | A fazer |
| #41 EVT-21 Expiração automática por SLA de 48 horas | Gustavo | sem estimativa | A fazer |

Fonte: quadro "EventFy - Desenvolvimento", campo Iteração.

**Resultado:** preencher ao fim da iteração, com a observação do usuário na demonstração.

---

## Iteração 1 (19 a 23 de novembro)

**Meta:** [A CONFIRMAR]. O `docs/BACKLOG.md` liga os itens EVT-01 a EVT-08 ao "Marco 2: Review parcial" e EVT-09 a EVT-12 ao "Marco 3: Qualidade verificada".

**Planejado:** 76 pontos (12 itens, EVT-01 a EVT-12). Fonte: quadro, campo Iteração, e estimativas do `docs/BACKLOG.md`.

**Concluído até o fim da iteração (23/11):** **0 pontos**. Nenhum PR de EVT havia sido integrado ao `main`. Fonte: `git log --first-parent origin/main`.

**Concluído em 24/11 (já na Iteração 2):** **13 pontos**, EVT-01 (PR #83, 5 pontos) e EVT-02 (PR #77, 8 pontos). Pela regra do livro, esses pontos contam na velocidade da Iteração 2, e não da 1.

**Devolvido ao backlog / continua:** 10 itens, 63 pontos.

| Item | Responsável | Pontos | Situação em 24/11 |
|---|---|---:|---|
| #21 EVT-01 Tecnologias, arquitetura e ambiente local | Igor | 5 | Concluído (PR #83 no `main`) |
| #22 EVT-02 Banco, migrações e dados de demonstração | Gustavo | 8 | Concluído (PR #77 no `main`) |
| #23 EVT-03 API REST do fluxo principal | Gustavo | 8 | PR #78 integrado só em ramo intermediário; **não está no `main`**; 1 [Bloqueia] |
| #24 EVT-04 Autenticação e autorização por papel | Gustavo | 5 | PR #79 integrado só em ramo intermediário; **não está no `main`** |
| #25 EVT-05 Catálogo, filtros e gerenciamento de serviços | Gustavo | 8 | PR #80 integrado só em ramo intermediário; **não está no `main`** |
| #26 EVT-06 Máquina de estados e agenda concorrente | Gustavo | 8 | PR #81 integrado só em ramo intermediário; **não está no `main`**; 2 [Bloqueia] |
| #27 EVT-07 Eventos e solicitações no frontend | José | 8 | A fazer |
| #28 EVT-08 Preparar review parcial executável | Eduarda | 3 | Em revisão (PR #85 aberto) |
| #29 EVT-09 Testes unitários e de integração | Thalita | 8 | A fazer |
| #30 EVT-10 Integração contínua e proteção do `main` | Igor | 5 | A fazer |
| #31 EVT-11 Checklist de revisão e evidências | Thalita | 5 | Parcial: PR #82 no `main`; este arquivo e as dívidas com estimativa (#89 a #93) entram no PR #86 |
| #32 EVT-12 Documentação operacional e linha de base | Eduarda | 5 | Em progresso |

### Retrospectiva

**Evidências**

| Evidência | Valor | Fonte |
|---|---|---|
| Itens planejados | 12 itens, 76 pontos | Quadro e `docs/BACKLOG.md` |
| Itens concluídos até 23/11 | 0 | `git log --first-parent origin/main` |
| Itens concluídos até 24/11 | 2 itens, 13 pontos (EVT-01 e EVT-02) | PRs #83 e #77, no `main` |
| Itens como "Finalizadas" no quadro | 6 itens, 42 pontos (EVT-01 a 06) | Quadro, 24/11 |
| Itens "Finalizadas" sem o código no `main` | 4 itens, 29 pontos (EVT-03 a 06) | `git ls-tree -r origin/main` sem `api/` nem `tests/`; PRs #78 a #81 têm base diferente de `main` |
| Pull Requests abertos de 20 a 24/11 | 9 (#77 a #85) | `gh pr list --state all` |
| Integrados no `main` | 3 (#77, #82, #83) | Página de cada PR |
| Integrados só em ramo intermediário | 4 (#78 a #81) | Campo "base" de cada PR |
| Ainda abertos | 2 (#84, #85) | Página de cada PR |
| Espera até a primeira revisão | #77: 107 h 52 min; #78: 107 h 31 min; #79: 53 h 7 min; #80: 107 h 7 min; #81: 106 h 52 min; #82: 53 h 7 min | Página de cada PR |
| Meta de revisão do `CONTRIBUTING.md` | até 24 h; **nenhum dos 6 PRs revisados cumpriu** | `CONTRIBUTING.md`, seção 4, item 4 |
| Horário das revisões do Igor | seis revisões enviadas entre 14:57:24 e 14:57:35 de 24/11 | Páginas dos PRs #77 a #82 |
| Revisões feitas | 7 (6 do Igor, 1 da Thalita) | Páginas dos PRs |
| Revisões que usaram as etiquetas do `CONTRIBUTING.md` | 3 de 7 (as duas com pedido de mudança do Igor e a da Thalita) | Corpo de cada revisão |
| Comentários [Bloqueia] | 3, sobre 2 problemas: testes que falham na segunda execução (#78 e #81) e fila de reservas que não concorda com o detalhe na expiração (#81) | Revisões do Igor em #78 e #81 |
| Comentários da revisão do PR #79 pela Thalita | 0 Bloqueia, 4 Sugere, 2 Pergunta, 3 Elogia | Revisão de @thalist, 22/11 08:42 |
| PR integrado no `main` sem revisão registrada | 1 de 3 (#83) | Página do PR #83 |
| Defeitos achados depois da integração | ainda não medido | Só há 3 itens integrados no `main` |
| Issues com estimativa em pontos | 12 de 48 | `docs/BACKLOG.md`; as demais issues não têm pontos |
| Cartões em "A fazer" | 38 de 48 | Quadro, 24/11 |

**Leitura**

- Os dados mostram que **o código foi escrito em 20/11 e revisado só em 24/11**, depois do fim da iteração. Nenhum PR foi revisado dentro de 24 horas. A revisão ocorreu em bloco, não de forma contínua.
- Os dados mostram que **o quadro e o `main` não contam a mesma história**: quatro cartões estão em "Finalizadas", mas o código deles ainda não está no `main`. Pela Definição de Pronto, eles não estão concluídos. Isso importa porque a demonstração depende da API.
- Os dados mostram que dois PRs foram integrados em ramo intermediário com pedido de mudança aberto. Eu **não verifiquei** se os três [Bloqueia] já foram corrigidos depois.
- Os dados **não mostram** por que as revisões demoraram. Pode ser falta de aviso, de tempo ou de clareza sobre quem revisa. Isso precisa ser perguntado ao grupo.
- Os dados também **não mostram** a eficácia da revisão, porque há poucos itens no `main` para medir defeitos que escapam depois da integração.
- Só 12 de 48 issues têm estimativa, então não dá para planejar a Iteração 2 por pontos, como o livro pede.
- O `PROCESSO.md` (seção 2) descreve iterações de **duas semanas**, mas o quadro tem quatro iterações de 3 a 4 dias (19/11 a 03/12). Essa diferença deve ser tratada na retrospectiva final (#67).

**Decisões (no máximo duas, cada uma com dono e forma de conferir)**

> **Propostas para discussão com a equipe.** Ninguém aceitou ainda. Só passam a valer depois que o grupo concordar e o dono for confirmado.

| Mudança | Dono | Como conferir | Quando conferir |
|---|---|---|---|
| Levar a API e os testes ao `main` e, daqui em diante, todo PR ter como base o `main` | [A CONFIRMAR] | `git ls-tree -r origin/main` lista `api/` e `tests/`; PRs novos mostram base `main` | Fim da Iteração 2 (26/11) |
| Todo PR abre já com revisor pedido, e a primeira revisão sai em até 24 h | [A CONFIRMAR] | Tempo entre a abertura do PR e a primeira revisão, lido na página de cada PR | Retrospectiva da Iteração 2 |

**Observação do usuário na demonstração:** [A PREENCHER] (ainda não houve demonstração).

**Riscos revisados:** [A PREENCHER], com o `DESCOBERTA.md`.

### Dívidas técnicas e defeitos registrados

Registrei 3 dívidas e 2 defeitos que apareceram nas revisões dos PRs #78, #79 e #81. Cada um tem origem, impacto, estimativa em pontos e gatilho na própria issue. Somam 19 pontos. A comparação entre a estimativa e o esforço real está na seção "Medição do pagamento das dívidas (#63)", abaixo.

| Item | Tipo | Pontos | Gatilho |
|---|---|---:|---|
| #89 Login sem limite de tentativas | dívida | 5 | antes de publicar a API fora do ambiente local |
| #90 E-mail repetido sem teste e sem mensagem clara | dívida | 3 | junto à EVT-09 |
| #91 Faltam testes de valor limite da senha | dívida | 3 | ao montar a suíte da EVT-09 e da EVT-23 |
| #92 Testes quebram na segunda execução | bug | 3 | antes de levar o ramo ao `main` |
| #93 Fila e detalhe divergem na expiração | bug | 5 | antes de integrar o #81 ao `main` |

Fonte: issues #89 a #93 e as revisões dos PRs #78, #79 e #81. Os pontos são estimativa minha e podem mudar quando a equipe revisar.

### Medição do pagamento das dívidas (#63)

**Método.** Os tempos vêm dos horários do GitHub (criação e atribuição da issue; abertura, revisão e integração do PR) e do registro do trabalho. *Registro* é o intervalo entre o pedido de registro das dívidas (24/11) e a criação das issues; foi feito para as cinco de uma vez (#89 a #93), e o valor por item é a média. *Trabalho* é o intervalo entre o início da tarefa e a abertura do PR. *Lead time* é o intervalo entre a criação e o fechamento da issue. *Retrabalho* é o esforço depois do PR aberto: commits adicionais e pedidos de mudança. Situação em 02/12.

**#91 (3 pontos), paga em 28 e 29/11 pelo PR #124.**

| Medida | Valor |
|---|---|
| Registro das cinco dívidas (24/11, no total) | 28 min (cerca de 6 min por item) |
| Criada até atribuída | 3 d 5 h |
| Atribuída até o início do trabalho | 17 h |
| **Trabalho (início até PR aberto)** | **23 min** |
| PR aberto até a primeira revisão | 19 h 29 min |
| PR aberto até integrado | 20 h |
| **Retrabalho** | **Nenhum** (1 commit, 1 revisão aprovada, 0 pedidos de mudança) |
| Tamanho | 4 arquivos, +116/−2 linhas, 13 testes novos e 5 casos novos em `TESTES.md` |
| **Esforço medido ligado à #91** | **Cerca de 29 min** (6 de registro e 23 de pagamento) |
| **Lead time** | **4 d 18 h 45 min** |

**Demais dívidas e defeitos.**

| Item | Pontos | Situação |
|---|---:|---|
| #92 Testes quebram na segunda execução | 3 | Fechada em 1 d 16 h, corrigida dentro do PR #94; esforço não separável |
| #93 Fila e detalhe divergem na expiração | 5 | Fechada em 1 d 16 h, corrigida dentro do PR #94; esforço não separável |
| #89 Login sem limite de tentativas | 5 | Fechada em 02/12 pelo PR #121; medida abaixo |
| #90 E-mail repetido sem teste e sem mensagem clara | 3 | Fechada em 02/12 pelo PR #122; medida abaixo |

**#89 (5 pontos) e #90 (3 pontos), pagas pelo Gustavo nos PRs #121 e #122.**

| Medida | #89 (PR #121) | #90 (PR #122) |
|---|---|---|
| Criada até atribuída | 3 d 5 h | 3 d 5 h |
| Atribuída até PR aberto | 13 min | 14 min |
| PR aberto até a primeira revisão | 3 d 18 h 35 min | 15 h 59 min |
| PR aberto até integrado | 4 d 1 h 55 min | 4 d 2 h 46 min |
| **Retrabalho** | **Nenhum pedido de mudança** | **1 pedido de mudança**, corrigido antes da integração |
| Tamanho | 5 arquivos, +140/−2 linhas | 4 arquivos, +41/−2 linhas |
| **Lead time** | **7 d 7 h 30 min** | **7 d 8 h 22 min** |

O tempo de trabalho dessas duas não foi medido: os PRs foram abertos 13 e 14 minutos depois da atribuição, então o trabalho começou antes dela, e não há registro do início. O ramo dos dois PRs foi reescrito antes da integração, por isso o número de commits não serve para contar retrabalho; o pedido de mudança foi contado pelas revisões.

**Leitura.**

1. **A espera domina o tempo.** Os cerca de 29 minutos de esforço medido (registro e pagamento) são cerca de 0,4% do lead time. O resto é espera: 3 d 22 h até o início do trabalho e cerca de 20 h de revisão. A primeira parte inclui 3 d 5 h sem responsável atribuído no GitHub e o restante decorre da minha gestão de tempo, que ficou complicada com o fim do semestre.
2. **A estimativa não pode ser validada em horas.** O projeto não tem conversão de pontos em horas: só 12 das 48 issues têm pontos e a capacidade da iteração continua a confirmar. A #91, estimada em 3 pontos, levou 23 minutos de trabalho de pagamento (cerca de 29 com o registro) e nenhum retrabalho, mas esse resultado é uma única observação.
3. **O escopo cresceu além do estimado.** A issue pedia quatro casos de teste; o PR entregou 13 testes, 5 casos em `TESTES.md` e a correção de uma frase de `docs/API.md`, porque o teste existente do limite de 73 caracteres nunca chegava à regra de bytes. Isso é ampliação de escopo, não retrabalho.
4. **A espera também domina em #89 e #90.** As duas levaram cerca de 7 d 8 h da criação ao fechamento. Desse tempo, 3 d 5 h foram sem responsável e cerca de 4 d com o PR aberto. Na #89, a primeira revisão levou 3 d 18 h. A #89 (5 pontos) mudou mais código que a #90 (3 pontos), +140 contra +41 linhas, o que é coerente com a estimativa relativa, mas o tamanho do PR não mede esforço.

**Limitação.** A origem das dívidas (a revisão dos PRs #78, #79 e #81, em que foram identificadas) não foi medida e não consta no esforço acima. O tempo de trabalho é uma observação isolada, de uma sessão contínua e com os casos de teste já definidos na issue. Não deve ser usado como conversão de pontos em horas nem para prever outras entregas. Para calibrar, cada dívida paga passa a registrar os minutos de trabalho e os pontos, na tabela acima. Em #89 e #90 só há os tempos do GitHub, porque o início do trabalho não foi registrado.

---

## Histórico de alterações deste arquivo

- **2026-11-24:** criação, com o replanejamento até 03/12, o plano da Iteração 2 e a retrospectiva da Iteração 1. Autora: Thalita Menezes (@thalist).
- **2026-11-24:** registro das dívidas técnicas e defeitos das revisões (#89 a #93), com estimativa em pontos. Autora: Thalita Menezes (@thalist).
- **2026-12-01:** medição do pagamento das dívidas técnicas (#63), com a linha do tempo da #91 e a situação de #89 a #93. Autora: Thalita Menezes (@thalist).
- **2026-12-02:** medição de #89 e #90, integradas pelos PRs #121 e #122. Autora: Thalita Menezes (@thalist).
