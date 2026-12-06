# Iterações

Este arquivo registra, por iteração, **o que a equipe planejou, o que concluiu e o que aprendeu**. O `PROCESSO.md` diz como a equipe trabalha; este arquivo diz o que aconteceu de fato (livro, Capítulo 8, seção 8.11).

**Como ler os números**

- **Concluído** é o item que cumpre a Definição de Pronto (`PROCESSO.md`, seção 4): integrado ao **`main`** por Pull Request revisado e aprovado por outra pessoa. Item com PR aberto, ou integrado só em ramo intermediário, **não conta**.
- **Velocidade** é a soma dos pontos dos itens concluídos na iteração.
- Todo número tem a fonte ao lado, para outra pessoa conferir.
- Datas e horários estão em UTC, como o GitHub exibe. Dados coletados em **24/11/2026, por volta de 17h30 UTC**.
- Quem atualiza: Thalita (@thalist), com apoio de todos (issues #31 e #67). Toda alteração entra por Pull Request revisado por outra pessoa.

> **Estado deste arquivo:** atualizado em 03/12/2026, com dados coletados por volta de 9h UTC. As quatro iterações estão registradas, e a Iteração 4 foi fechada. A retrospectiva do processo (#67) recebeu os dados do fechamento; a observação da demonstração de 03/12 foi registrada em 06/12. Itens marcados com **[A CONFIRMAR]** dependem de uma resposta da equipe e não foram preenchidos por suposição.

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

## Iteração 4 (29 de novembro a 3 de dezembro)

**Meta:** [A CONFIRMAR]. Proposta: o fluxo principal funcionando de ponta a ponta na demonstração de 03/12, com o `main` verde e a documentação de entrega pronta.

**Situação no fechamento, em 03/12, às 9h UTC.** O quadro atribui 16 cartões a esta iteração: 13 em "Finalizadas", 2 em progresso (#59 e #67) e 1 em revisão (#58). Fonte: quadro, campo Iteração.

Foram integrados 51 PRs entre 29/11 e 03/12. Fonte: `gh pr list --state merged --search "merged:>=2026-11-29"` e as revisões de cada PR.

- **No `main`, com aprovação de outra pessoa e sem pedido de mudança pendente:** 39 PRs: #102, #105, #108, #109, #110, #112, #114, #116 a #124, #126 a #136, #140 a #151.
- **No `main`, com pedido de mudança de outra pessoa sem nova revisão:** 6 PRs. O #106, o #137 e o #138 tinham também uma aprovação; o #97 e o #99 (interface, integrados pelo próprio autor) e o #103 (integrado por quem pediu a mudança) não tinham.
- **No `main`, sem revisão:** 2 PRs. O #153 substitui o #125 (EVT-40), que estava em conflito e tinha dois pedidos de mudança; o #154 leva ao `main` o conteúdo do #152, que foi aprovado.
- **Só em ramo intermediário:** 4 PRs. O #98, o #100 e o #101 vêm da Iteração 3; o conteúdo do #101 chegou ao `main` pelo #136. O #152 foi integrado no ramo do #151, que já tinha entrado no `main`, e o conteúdo chegou pelo #154.
- **Issues fechadas na iteração:** 32, entre elas as EVT-07, EVT-09 (#29), EVT-14, EVT-15, EVT-17, EVT-18, EVT-20, EVT-21, EVT-35, EVT-40, EVT-41, EVT-44, EVT-45, EVT-46 e EVT-48. Fonte: `gh issue list --state closed --search "closed:>=2026-11-29"`.
- **Pendente no fechamento:**
  - a publicação em produção, **resolvida depois da contagem acima**: em 03/12, a aplicação foi publicada no plano gratuito do Render, (`docs/OPERACAO.md`, seção 8.4, PR #156), e a tag `v1.0.0` foi recriada como anotada em `f025d20`, com a Release `v1.0.0`. A #64 tinha sido fechada pelo PR #149 antes disso. Depois das correções dos PRs #158 e #163, o `deploy.yml` publicou a `v1.0.0` de ponta a ponta (https://github.com/dudanegreiro/EventFy/actions/runs/47101788281);
  - o agendamento da rotina de expiração e finalização no provedor (#58);
  - a validação do manual por uma pessoa de fora (#59, `docs/OPERACAO.md`, seção 12.2);
  - a auditoria de dependências no CI (#49), que depende da permissão `workflow`;
  - a observação do usuário na demonstração (#67).

**Resultado:** o `main` (`e89eaa5`) tem o fluxo principal pela tela, o gerenciamento de eventos, a fila do prestador, a avaliação, a moderação, a rotina de expiração e finalização, o prazo contratual versionado (`V9`), o procedimento de implantação e a versão `1.0.0` no código e no `CHANGELOG.md`. A integração contínua do `main` está verde nesse commit. A observação do usuário na demonstração: [A PREENCHER].

---

## Iteração 3 (26 a 29 de novembro)

**Meta:** [A CONFIRMAR]. Proposta: backend no `main` e verificação automática no GitHub.

**Capacidade:** [A CONFIRMAR]. Nenhum item desta iteração tem pontos, exceto os do `docs/BACKLOG.md` que vieram da Iteração 1 e as dívidas (#92 e #93).

O quadro atribui 11 cartões a esta iteração: 6 em "Finalizadas" e 5 em progresso.

- **Concluído (com aprovação de outra pessoa):** EVT-08 (#28, PR #85) e EVT-12 (#32, PR #96), 8 pontos, e o PR #107 (inspeção formal dos requisitos).
- **No `main`, mas sem cumprir a Definição de Pronto:** o PR #94 levou o backend ao `main` (EVT-03 a 06, #92 e #93, 37 pontos) **com o pedido de mudança ainda aberto**; o #104 (integração contínua, EVT-10) foi integrado sem nenhuma revisão; o #111 (reversão do #87) foi integrado pelo próprio autor.
- **Só em ramo intermediário:** o PR #88 (cancelamento justificado).
- **Não concluído:** EVT-09 (#29, testes automatizados); a conclusão ficou para depois da integração dos PRs de testes do Gustavo.

**Resultado:** o `main` passou a ter a API, o banco e a integração contínua. A observação do usuário na demonstração: [A PREENCHER].

---

## Iteração 2 (23 a 26 de novembro)

**Meta:** [A CONFIRMAR]. Sugestão: a API do fluxo principal está no `main`, e o organizador consegue criar um evento e solicitar uma reserva pela tela.

**Capacidade:** [A CONFIRMAR] pessoas equivalentes; previsão de [A CONFIRMAR] pontos.

O quadro atribui 9 cartões a esta iteração: 3 em "Finalizadas", 2 em progresso e 4 a fazer. Os itens que estavam planejados em 24/11 (#33 a #41) aparecem na tabela abaixo, com a situação atual.

| Item | Responsável | Situação em 01/12 |
|---|---|---|
| #33 EVT-13 Cadastro de contas e perfil | Gustavo | Fechada, mas o PR #87 foi **revertido** (#111); o critério de edição de perfil não está no `main` |
| #34 EVT-14 Criação e gerenciamento de eventos | José | PR #127 aberto, com mudanças pedidas |
| #35 EVT-15 Fila e detalhe do prestador | José | A fazer, sem PR |
| #36 EVT-16 Cancelamento justificado | Gustavo | Fechada; o código está no `main` (via #94) e o PR #88 entrou em ramo intermediário |
| #37 EVT-17 Acompanhamento do estado e histórico | José | A fazer, sem PR |
| #38 EVT-18 Avaliação única após finalização | José | A fazer, sem PR |
| #39 EVT-19 Anexos de serviço | Gustavo | Fechada; no `main` pelo #94 |
| #40 EVT-20 Moderação administrativa | Gustavo | PR #112 aberto, com mudanças pedidas |
| #41 EVT-21 Expiração automática por SLA | Gustavo | PR #113 aberto, com mudanças pedidas |

Fontes: quadro e página de cada PR.

**Resultado:** 18 pontos no `main` (EVT-01, EVT-02 e EVT-11), dos quais 13 cumprem a Definição de Pronto (EVT-02 e EVT-11). O EVT-01 (PR #83) foi integrado sem revisão registrada. A observação do usuário na demonstração: [A PREENCHER].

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

## Retrospectiva do processo (#67)

Esta seção compara o `PROCESSO.md` com o que a equipe realizou entre 19/11 e 03/12/2026. Os dados vêm das páginas dos 51 PRs abertos desde 19/11 (#69 a #131), das 47 revisões de outra pessoa que esses PRs receberam, das 8 execuções da integração contínua no `main`, do histórico do `main` e do quadro. Os horários estão em UTC. Dados coletados em **01/12/2026, por volta de 20h30 UTC**. Em **03/12/2026, por volta de 9h UTC**, foram atualizados a coluna da Iteração 4, a velocidade, os imprevistos e a situação das decisões, com o fechamento da iteração; as linhas que citam só o período até 01/12 mantêm os dados daquela coleta.

### Evidências por iteração

| Evidência | It. 1 (19 a 23/11) | It. 2 (23 a 26/11) | It. 3 (26 a 29/11) | It. 4 (29/11 a 03/12) |
|---|---:|---:|---:|---:|
| Cartões atribuídos no quadro | 12 | 9 | 11 | 16 |
| ... em "Finalizadas" | 11 | 3 | 6 | 13 |
| PRs abertos na iteração | 7 | 9 | 29 | 28 |
| PRs integrados na iteração | 1 | 11 | 7 | 51 |
| ... no `main`, com aprovação de outra pessoa | 1 | 5 | 3 | 39 |
| ... no `main`, sem aprovação | 0 | 1 | 2 | 2 |
| ... no `main`, com pedido de mudança pendente | 0 | 0 | 1 | 6 |
| ... só em ramo intermediário | 0 | 5 | 1 | 4 |
| Espera até a primeira revisão (mediana) | 4 d 10 h | 20 h 22 min | 16 h 53 min | 3 h 14 min* |
| Primeira revisão em até 24 h | 1 de 7 | 8 de 8 | 16 de 23 | 24 de 26* |
| Pontos no `main` | 0 | 18 | 50 | 27 |
| Pontos que cumprem a Definição de Pronto | 0 | 13 | 8 | 27 |

\* Dos 28 PRs abertos na Iteração 4, 2 não receberam revisão (#153 e #154), e a mediana considera os 26 revisados. Na Iteração 4, "com pedido de mudança pendente" inclui 3 PRs que também tinham aprovação (#106, #137 e #138). Os 27 pontos são as dívidas #91 (3), #89 (5) e #90 (3), o EVT-07 (8), cujo conteúdo completo chegou ao `main` pelo PR #136, aprovado, e o EVT-09 (8), fechado em 03/12 com os testes dos PRs #114, #118, #120, #133, #145 e #148, todos aprovados.

Fontes: `gh api repos/dudanegreiro/EventFy/pulls/<n>` e `.../reviews` de cada PR; quadro, campo Iteração; `git log --first-parent origin/main`. A contagem da Iteração 1 difere da tabela anterior (9 PRs, de 20 a 24/11) porque aqui as janelas seguem as datas do quadro.

### 1. O `PROCESSO.md` comparado ao processo realizado

| O que o `PROCESSO.md` diz | O que os dados mostram | Situação |
|---|---|---|
| Nenhuma alteração entra no `main` sem aprovação de outro membro (seções 1.1 e 4) | Dos 20 PRs integrados ao `main`, **14 (70%)** tinham aprovação de outra pessoa; 3 não tinham nenhuma (#83, #104, #111) e 3 foram integrados com pedido de mudança ainda pendente (#94, #97, #99). A proteção do `main` não pôde ser confirmada (a consulta à API devolveu 404) | Parcial |
| Integração frequente, ramos de 1 a 3 dias (seção 5) | Mediana de **1 d 1 h** entre abrir o PR e integrar no `main` (20 PRs; máximo 4 d 11 h). Porém 10 PRs tiveram base diferente de `main` e 9 foram integrados fora dele (#78 a #81, #87, #88, #98, #100, #101) | Parcial |
| Propriedade coletiva, com revezamento de revisores (seção 5) | Das 47 revisões de outra pessoa, **23 são do Igor (49%)**, 11 da Thalita, 9 do Gustavo, 4 do José (todas aprovações sem texto) e **nenhuma da Eduarda** | Parcial |
| Revisão por lentes, com as etiquetas do `CONTRIBUTING.md` (seção 5) | **37 de 43 revisões com texto usam etiquetas (86%)**, contra 3 de 7 na Iteração 1 | Cumprido |
| Iterações de **duas semanas** (seção 2) | Quatro iterações de 3 a 4 dias no quadro (19/11 a 03/12). O `PROCESSO.md` não foi atualizado; sua última entrada é de 28/10 | Não cumprido |
| Planejamento com capacidade e pontos, itens do topo do backlog (seção 2.1) | A capacidade é [A CONFIRMAR] em todas as iterações, e só **17 das 53 issues** de trabalho têm pontos (EVT-01 a 12 e as dívidas #89 a #93) | Não cumprido |
| Acompanhamento diário no canal da equipe (seção 2.1) | Não há registro no repositório | Não verificável |
| Demonstração ao fim da iteração, com roteiro (seção 2.1) | Existe o roteiro de validação com usuário externo (`docs/VALIDACAO-USUARIO-EVT-24.md`, issue #44 fechada), mas nenhuma observação de demonstração foi registrada por iteração | Parcial |
| Retrospectiva com evidências ao fim da iteração (seção 2.1) | A da Iteração 1 foi registrada em 24/11, depois do fim dela; as das Iterações 2 e 3 só foram escritas agora | Parcial (atrasada) |
| Definição de Pronto: critérios verificados por quem não escreveu, requisitos não funcionais verificados, rastreabilidade (seção 4) | 9 PRs declaram na descrição que **não executaram os testes** (#112, #113, #115, #117, #118, #119, #120, #121 e #122) e 3 têm o modelo de descrição em branco (#102, #111 e #127). Os RNFs não têm registro de verificação por item | Parcial |
| Artefatos escritos a cada marco (seção 1.1) | Existem requisitos, arquitetura, contrato da API, matriz de testes, inventário de dados pessoais, manual de operação (PR #131 aberto) e este arquivo | Cumprido |

**No fechamento da Iteração 4 (dados de 03/12):** dos 47 PRs integrados ao `main` na iteração, 39 (83%) tinham aprovação de outra pessoa sem pedido de mudança pendente, 6 entraram com pedido de mudança pendente e 2 sem revisão. Dos 28 PRs abertos na iteração, só o #152 teve base diferente de `main`. Das 67 revisões de outra pessoa feitas na iteração, 32 são da Thalita (48%), 17 do Gustavo, 12 do Igor, 6 do José e nenhuma da Eduarda. O `PROCESSO.md` continua com a última alteração em 13/11. A proteção do `main` continua sem confirmação: a consulta à API devolve 404.

### 2. Aderência e eficácia

**Aderência.** A regra que mais pesa, a aprovação de outra pessoa antes de integrar, foi seguida em 70% dos PRs do `main`. A primeira revisão passou de uma mediana de 4 d 10 h na Iteração 1 para menos de 24 h nas seguintes: **26 de 40 PRs revisados (65%) receberam a primeira revisão em até 24 h**, contra 1 de 7 na Iteração 1. Parte dessa melhora vem de a Thalita ter feito 10 revisões entre 28/11 e 01/12.

**Eficácia da revisão.** A revisão barrou defeitos: **23 dos 51 PRs (45%)** receberam ao menos um `[Bloqueia]`, num total de 36 comentários `[Bloqueia]`, 63 `[Sugere]`, 12 `[Pergunta]` e 39 `[Elogia]`. Mas **12 dos 23 foram integrados** depois do `[Bloqueia]`, e só 2 deles (#85 e #96) com nova aprovação registrada; os outros 10 (#78, #81, #87, #88, #94, #97, #98, #99, #100 e #101) não têm nova revisão confirmando a correção.

**Defeitos que escaparam depois da integração** (fonte: histórico do `main` e execuções da integração contínua):

- o `main` ficou com a integração contínua **vermelha por 1 d 1 h** (de 30/11 às 18:36 a 01/12 às 20:10), por um cabeçalho de autorização mascarado em um teste (`f"******"`), corrigido pelo PR #130;
- o conteúdo do PR #101 (histórico e cancelamento pela API) **ficou preso em ramo intermediário** e não chegou ao `main`, mas a issue #27 foi fechada;
- o PR #87 (cadastro e perfil) foi integrado e depois **revertido** (#111), e a issue #33 continua fechada sem a edição de perfil.

**Integração contínua.** O `main` só tem verificação automática desde o PR #104 (28/11): até 01/12, 8 execuções, 7 verdes e 1 vermelha. Na Iteração 1, não havia nenhuma. De 29/11 a 03/12, o workflow `ci` rodou 46 vezes no `main`: 32 verdes, 1 vermelha e 13 canceladas por um push mais novo (fonte: `gh run list --branch main --workflow ci.yml`). No commit `e89eaa5`, os checks `ci`, `quality` e `secrets-check` estão verdes.

**Revisão no fechamento.** Na Iteração 4, a mediana até a primeira revisão caiu para **3 h 14 min**, e 24 dos 26 PRs revisados receberam a primeira revisão em até 24 h.

**O que os dados não mostram.** Não mostram por que os pedidos de mudança foram integrados sem nova revisão (pode ser pressa, falta de aviso ou entendimento de que o ponto já estava resolvido); isso precisa ser perguntado ao grupo. Também não mostram o esforço em horas, que a equipe não registrou.

### 3. Velocidade, imprevistos e capacidade

**Velocidade.** Só 17 itens têm pontos: os 12 do `docs/BACKLOG.md` (76 pontos, planejados para a Iteração 1) e as 5 dívidas (19 pontos). Sobre esses **95 pontos**:

| Critério de contagem | Pontos | Parcela |
|---|---:|---:|
| Estão no `main` | 95 | 100% |
| Cumprem a Definição de Pronto (aprovados por outra pessoa) | 48 | 51% |
| Sem conclusão | 0 | 0% |

Em 01/12, estavam no `main` 71 pontos (75%), 24 cumpriam a Definição de Pronto, e 24 estavam sem conclusão (EVT-07, EVT-09 e as dívidas #89 e #90). Esses 24 pontos foram concluídos na Iteração 4, todos com aprovação. A diferença de 47 pontos entre "está no `main`" e "cumpre a Definição de Pronto" vem de três integrações: o PR #94 (37 pontos, com pedido de mudança pendente), o PR #83 (EVT-01, 5 pontos, sem revisão) e o PR #104 (EVT-10, 5 pontos, sem revisão). O planejado por iteração não existe, porque só a Iteração 1 tem pontos planejados; a velocidade realizada por iteração está na tabela de evidências. Os outros 36 itens de trabalho **não têm pontos e ficam fora da velocidade**, então ela subestima o que a equipe fez.

**Capacidade realizada.** Não há registro de horas. A capacidade de 5 pessoas não foi calculada em nenhuma iteração. O que há de medido é o fluxo: em 01/12, 22 PRs estavam abertos, com mediana de **3 d 18 h** de idade, e 8 deles sem nenhuma revisão. Em 03/12, às 9h UTC, depois de 51 integrações na Iteração 4, nenhum PR estava aberto.

**Imprevistos e seus efeitos:**

| Data (UTC) | O que aconteceu | Efeito | Fonte |
|---|---|---|---|
| 26/11, 12:24 | O PR #94 levou o backend ao `main` com pedido de mudança pendente | EVT-03 a 06, #92 e #93 contam no `main`, mas não cumprem a Definição de Pronto (37 pontos) | PR #94 |
| 27/11, 00:09 | O PR #87 (cadastro e perfil) foi revertido (#111) | A #33 ficou fechada sem o critério de edição de perfil | PRs #87 e #111 |
| 29/11 | O push do fluxo de auditoria de dependências foi recusado: o token não tinha a permissão `workflow` | O fluxo ficou em `docs/ci/` e a #49 segue aberta | PR #128 |
| 30/11, 02:48 e 02:50 | Os PRs #100 e #101 foram integrados em ramos empilhados, o #101 depois do #100 | O histórico e o cancelamento pela API não chegaram ao `main`; a #27 foi fechada em 30/11 às 18:36 | PRs #100, #101 e #99 |
| 30/11, 18:36 | Um cabeçalho de autorização mascarado em um teste | A integração contínua do `main` ficou vermelha por 1 d 1 h | PR #130 |
| 01/12 | Três PRs com migração disputam os números (#112 e #127 em V6, #121 em V7) | O `db_setup.py` recusa versões duplicadas; falta definir a ordem | PRs #112, #121 e #127 |
| 02/12 | O check `quality` do `main` falhou por formatação | Foi preciso um PR só de formatação para o check voltar a passar | PR #142 |
| 02/12 | O PR #146 usou a migração V8, já ocupada pelo #127 | A migração foi renumerada para V9, e entrou um teste de numeração única | PR #146 |
| 03/12, 08:32 | O PR #152 foi aprovado e integrado com base no ramo do #151, que já estava no `main` | O conteúdo não chegou ao `main` e foi levado pelo PR #154, integrado sem nova revisão | PRs #152 e #154 |
| 03/12, 08:38 | O PR #125 (EVT-40) estava em conflito e carregava um commit da versão 1.0.0 | Foi substituído pelo PR #153, integrado sem revisão, e fechado | PRs #125 e #153 |
| 03/12, 08:47 | A integração do PR #149 fechou a #64 antes da recriação da tag `v1.0.0` | A #64 aparece concluída sem os critérios da tag e da implantação | Issue #64 e PR #149 |
| 03/12, 09:52 | O push da tag `v1.0.0` disparou o `deploy.yml`, que falhou na validação: o `git fetch origin main --tags` se recusou a sobrescrever a tag que o checkout já tinha baixado (`would clobber existing tag`) | O deploy por tag falha até o workflow usar `git fetch --force`. Alterar o workflow depende da permissão `workflow` | Run 47080270200 do `deploy.yml` |

### 4. Decisões para a próxima etapa

> **Propostas para discussão com a equipe.** Não houve aceite registrado. A última coluna mostra a situação medida em 03/12, por volta de 9h UTC.

| Mudança | Dono (proposta) | Como conferir | Quando conferir | Situação em 03/12 |
|---|---|---|---|---|
| Ativar a proteção do `main`: exigir uma aprovação de outra pessoa e o check `ci` verde, e descartar aprovações antigas | Eduarda (administradora do repositório) | `gh api repos/dudanegreiro/EventFy/branches/main/protection` devolve a regra, e um PR sem aprovação aparece bloqueado | Antes da demonstração de 03/12 | Não feita: a consulta devolve 404 |
| Abrir cada PR a partir do `main` e esperar o anterior entrar, sem PRs empilhados; quem integra por último renumera a própria migração | Igor, com cada autor | `gh pr list --json baseRefName` mostra só `main` nos PRs novos, e o `db_setup.py` roda no CI sem versão duplicada | Em 03/12 | Parcial: dos 28 PRs abertos na Iteração 4, só o #152 teve outra base; a colisão do #146 foi resolvida com a V9 e um teste de numeração única |
| Primeira revisão em até 24 h, com revezamento entre as 5 pessoas | Thalita acompanha; todos revisam | Mediana e parcela em até 24 h por iteração (tabela de evidências), e nenhuma pessoa com mais de 40% das revisões | Em 03/12 e a cada iteração | Parcial: mediana de 3 h 14 min e 24 de 26 em até 24 h, mas 48% das revisões são da Thalita e nenhuma é da Eduarda |
| Decidir a duração das iterações (manter 2 semanas ou registrar 3 a 4 dias) e dar pontos a todo item antes de entrar na iteração | Eduarda, com a Thalita | Nova entrada no histórico do `PROCESSO.md`, e 100% dos cartões da iteração com pontos no planejamento | Início da próxima iteração | Não feita: o `PROCESSO.md` não muda desde 13/11 |

**Observação do usuário na demonstração:** a review final foi apresentada em 03/12/2026, com o sistema em produção. Segundo o relato da equipe, o professor deu um retorno positivo, e nenhuma correção foi pedida. A conferência completa do projeto pelo professor está marcada para 07/12/2026.

---

## Histórico de alterações deste arquivo

- **2026-11-24:** criação, com o replanejamento até 03/12, o plano da Iteração 2 e a retrospectiva da Iteração 1. Autora: Thalita Menezes (@thalist).
- **2026-11-24:** registro das dívidas técnicas e defeitos das revisões (#89 a #93), com estimativa em pontos. Autora: Thalita Menezes (@thalist).
- **2026-12-01:** registro das Iterações 2, 3 e 4 (parcial), tabela de evidências por iteração e retrospectiva do processo (#67): comparação com o `PROCESSO.md`, aderência e eficácia, velocidade e imprevistos, e decisões propostas. Autora: Thalita Menezes (@thalist).
- **2026-12-01:** medição do pagamento das dívidas técnicas (#63), com a linha do tempo da #91 e a situação de #89 a #93. Autora: Thalita Menezes (@thalist).
- **2026-12-02:** medição de #89 e #90, integradas pelos PRs #121 e #122. Autora: Thalita Menezes (@thalist).
- **2026-12-03:** publicação de demonstração no Render, recriação da tag `v1.0.0` e falha do `deploy.yml` na tag, registradas nas pendências e nos imprevistos da Iteração 4. Autora: Thalita Menezes (@thalist).
- **2026-12-03:** fechamento da Iteração 4 e atualização da retrospectiva do processo (#67) com os dados do fechamento: evidências, velocidade, imprevistos e situação das decisões. Autora: Thalita Menezes (@thalist).
