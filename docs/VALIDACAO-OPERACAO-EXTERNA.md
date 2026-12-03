# Validação do manual de operação por uma pessoa de fora

> **Issue:** [#59 — EVT-39: Criar manual OPERACAO para terceiros](https://github.com/dudanegreiro/EventFy/issues/59), critério "pessoa de fora consegue seguir o manual".
>
> **Manual validado:** [`docs/OPERACAO.md`](./OPERACAO.md). O resultado é registrado na seção 12.2 dele.

## 1. Para que serve

O manual só cumpre o critério quando alguém que **não participou do projeto** consegue instalar, operar, fazer backup e restaurar o EventFy seguindo apenas o texto. Este checklist organiza a execução e o registro. Ele **não** substitui o manual: cada passo aponta a seção que deve ser seguida.

## 2. Quem pode executar

- Uma pessoa que não escreveu código, documentação nem revisão do EventFy. Exemplos: colega de outra equipe, familiar ou amigo com algum costume de terminal.
- Alguém da equipe **acompanha em silêncio**: anota onde a pessoa travou, mas não explica nem digita por ela. Se precisar intervir, a intervenção é registrada, porque ela mostra onde o manual falhou.

## 3. Antes de começar

| Item | Como conferir |
|---|---|
| Windows com PowerShell | — |
| Git | `git --version` |
| Python 3.14 | `py -3.14 --version` |
| PostgreSQL 17 instalado e em execução, com a senha do usuário `postgres` | `psql --version` e `Get-Service postgresql*` |
| Uma pasta fora do repositório para o backup | por exemplo, `C:\backups-eventfy` |
| Cerca de 40 minutos | — |

Se faltar algum item, a instalação dele **não** faz parte da validação. Registre isso como pré-requisito ausente.

## 4. Roteiro

Marque cada passo e anote o tempo e qualquer dúvida. "Conforme" significa que o resultado foi o que o manual diz, sem ajuda.

| # | Seção do manual | O que fazer | Resultado esperado (do manual) | Conforme? | Observação |
|---|---|---|---|---|---|
| 1 | 5, passo 1 | Clonar o repositório e entrar na pasta | Pasta `EventFy` criada | [ ] | |
| 2 | 5, passo 2 | Criar o ambiente virtual e instalar as dependências | Instalação sem erro | [ ] | |
| 3 | 5, passo 3 | Criar o usuário `eventfy_dev` e o banco `eventfy` | Comandos sem erro | [ ] | |
| 4 | 5, passo 4, e seção 4 | Criar o `.env` a partir do `.env.example`, com `URL_DO_BANCO` e uma `CHAVE_SECRETA_JWT` própria | A API aceita a configuração no passo 6 | [ ] | |
| 5 | 5, passo 5 | Aplicar as migrações | Uma linha `Migracao V<n> aplicada` por arquivo e `Banco 'eventfy' pronto.` | [ ] | |
| 6 | 6.1 | Iniciar a API e a interface | `Uvicorn running on http://127.0.0.1:8000` | [ ] | |
| 7 | 6.2 | Verificação em três níveis | Nível 1 `status: ok` e `database: ok`; nível 2 lista de serviços; nível 3 `access_token` | [ ] | |
| 8 | 6.2 | Abrir `http://127.0.0.1:5500` no navegador e entrar com a conta de organizador de demonstração | Catálogo aparece depois do login | [ ] | |
| 9 | 7.2 | Fazer o backup na pasta separada | `pg_dump` sem mensagem; `pg_restore --list` mostra as tabelas com dados | [ ] | |
| 10 | 6.3 | Parar a API | A porta 8000 fica livre | [ ] | |
| 11 | 7.3 | Restaurar o backup | `pg_restore` termina sem mensagem | [ ] | |
| 12 | 6.1 e 6.2 | Iniciar de novo e repetir a verificação | Os três níveis passam, com os mesmos dados de antes | [ ] | |
| 13 | 6.3 | Parar a API e a interface | As portas 8000 e 5500 ficam livres | [ ] | |

## 5. Perguntas para depois

Fazer à pessoa, com as palavras dela:

1. Em que passo você ficou em dúvida, e o que o texto deveria dizer?
2. Algum comando deu um resultado diferente do que o manual dizia?
3. Você saberia a quem recorrer se algo desse errado (seção 10)?
4. Você se sentiria capaz de repetir o procedimento sozinha, sem ninguém acompanhando?

## 6. Registro

Preencha a tabela da seção 12.2 do `docs/OPERACAO.md` num PR com `Refs #59`, com:

- **Executor:** nome ou iniciais e a relação com o projeto (por exemplo, "colega de outra equipe"). Não registre telefone nem e-mail.
- **Data** e duração total.
- **Passos concluídos:** os números da seção 4 que ficaram "Conforme".
- **Observações:** as intervenções, as respostas da seção 5 e o que precisa mudar no manual.

Cada problema encontrado vira uma correção no manual ou uma issue com o rótulo `documentation`. O critério da #59 só é marcado como atendido quando os passos 1 a 13 foram concluídos sem intervenção, ou quando as intervenções viraram correções no manual.
