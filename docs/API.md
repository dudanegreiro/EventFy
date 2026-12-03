# API REST — EventFy

Este arquivo é o contrato da API do EventFy: rotas, papéis, corpos, respostas e códigos de erro. O projeto não tem uma pasta `contrato/` separada. A conformidade é verificada pelos testes de integração em `tests/`, que exercitam as rotas contra um PostgreSQL real, e pelo `scripts/conferir-fatos.py`, que compara as rotas do código com a tabela desta página. Não há um teste de contrato isolado por operação.

A API do fluxo principal usa FastAPI, Psycopg 3 e PostgreSQL 17. O contrato OpenAPI e a interface Swagger ficam em `/openapi.json` e `/docs` quando o servidor esta em execucao.

Cada reserva congela uma política de prazo contratual no momento da criação. Contratos criados antes de `2026-12-02T00:00:00Z` usam `pma-45d-v1` com 45 dias; contratos no corte ou posteriores usam `pma-60d-v2` com 60 dias. A resposta da reserva expõe `prazo_contratual_dias`, `prazo_contratual_politica` e `prazo_contratual_fim`. Essa evolução não altera o SLA operacional de expiração por falta de resposta, que permanece em 48 horas.

## Executar localmente

1. Prepare o PostgreSQL e aplique as migracoes conforme [`DATABASE.md`](./DATABASE.md).
2. Crie `.env` a partir de `.env.example`, ajuste `URL_DO_BANCO` e gere `CHAVE_SECRETA_JWT` com pelo menos 32 caracteres aleatorios.
3. Na raiz do repositorio:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn eventfy_api.main:app --app-dir api --reload
```

O health check fica em `http://127.0.0.1:8000/api/health` e retorna situação da aplicação, versão (`VERSAO_APP`), ambiente (`AMBIENTE`) e conectividade real com o PostgreSQL (`200` com `status: "ok"` ou `503` com `status: "degraded"`). Todas as respostas incluem o cabeçalho `X-Request-ID`, e os logs da aplicação são emitidos em JSON estruturado (`timestamp`, `component`, `level`, `request_id`, `message`) sem senhas, tokens ou dados pessoais, marcando erros críticos com `"alert": true`. As contas ficticias e suas credenciais locais estao descritas em [`DATABASE.md`](./DATABASE.md).

Para desenvolvimento local, a API aceita chamadas do frontend servido em `localhost` ou `127.0.0.1`, nas portas `5500` (servidor estatico) e `5173` (Vite). Se o frontend usar outra origem, ajuste a lista `allow_origins` do `CORSMiddleware` em `api/eventfy_api/main.py` antes de iniciar a API.

## Autenticacao e erros

`POST /api/auth/register` recebe `nome`, `email`, `senha` (mínimo de 12 caracteres e máximo de 72 bytes em UTF-8) e `tipo_usuario` (`ORGANIZADOR` ou `PRESTADOR`). O papel `ADMINISTRADOR` nao pode ser escolhido no cadastro publico. Senhas sao armazenadas como hashes bcrypt com fator 12 usando `pgcrypto`.

`POST /api/auth/login` recebe `email` e `senha` em JSON. A resposta contem um token Bearer JWT com validade de 30 minutos. Cada requisicao protegida deve enviar `Authorization: Bearer <token>`. O usuario e o papel sao consultados novamente no banco; contas inativas nao autenticam. Cada token esta associado a uma sessao persistida, permitindo invalidacao imediata.

`POST /api/auth/logout` revoga a sessao do token autenticado. O token deixa de ser aceito e as demais sessoes do usuario permanecem ativas. O logout requer um token valido.

Erros usam um envelope uniforme:

```json
{
  "error": {
    "code": "SCHEDULE_CONFLICT",
    "message": "Ja existe uma reserva ativa para este servico e periodo."
  }
}
```

Respostas principais:

| HTTP | Uso |
|---|---|
| `201` | Recurso criado |
| `200` | Consulta ou transicao concluida |
| `401` | Credenciais ou token ausentes/invalidos |
| `403` | Papel ou propriedade nao autorizados |
| `404` | Recurso inexistente ou nao visivel |
| `409` | Estado invalido, reserva expirada, conflito de agenda ou e-mail já cadastrado (`EMAIL_ALREADY_REGISTERED`) |
| `409` | Estado invalido, reserva expirada, conflito de agenda, acao administrativa sem efeito ou e-mail já cadastrado (`EMAIL_ALREADY_REGISTERED`) |
| `413` | Arquivo acima de 10.000.000 bytes |
| `415` | Conteudo ou MIME de anexo nao permitido |
| `422` | Corpo invalido ou regra de periodo/justificativa nao atendida |
| `429` | Login temporariamente bloqueado após tentativas inválidas consecutivas |

### Limite de tentativas de login

Após **5 falhas consecutivas para o mesmo e-mail normalizado** dentro de uma janela de 15 minutos, novas tentativas são recusadas por 15 minutos, inclusive com a senha correta. A API responde `429 LOGIN_RATE_LIMITED` e envia `Retry-After` em segundos. Uma autenticação bem-sucedida limpa o contador; e-mails desconhecidos e senhas incorretas seguem a mesma regra para evitar enumeração. Os contadores persistem no PostgreSQL como SHA-256 do e-mail, sem armazenar o endereço em texto puro.

## Autorização e dados sensíveis

O backend é a autoridade para cada operação; ocultar um botão na interface não concede nem revoga acesso. A rota autentica o token e consulta o papel atual da conta no banco. Token ausente, inválido, expirado ou revogado resulta em `401`. Papel incorreto ou recurso pertencente a outra conta resulta em `403`; estados de negócio incompatíveis permanecem `409`.

| Recurso/ação | Regra no backend |
|---|---|
| Eventos | Somente organizador; leitura e alteração limitadas ao titular |
| Serviços e anexos de gestão | Somente prestador; alteração limitada ao titular |
| Solicitação de reserva | Organizador autenticado e titular do evento |
| Análise e decisão de reserva | Prestador autenticado e titular do serviço relacionado |
| Confirmação de reserva | Organizador solicitante da reserva |
| Cancelamento e histórico | Participante da reserva (organizador ou prestador relacionado) |
| Jobs administrativos | Somente administrador |

Não registre senha, token Bearer, cookie de sessão, chave JWT, corpo de autenticação nem dados pessoais em logs. Registre somente identificadores técnicos mínimos, resultado e correlation ID quando necessário. Respostas de erro não incluem SQL, stack trace, credenciais ou conteúdo do token.

## Operacoes implementadas

| Metodo | Rota | Papel | Descricao |
|---|---|---|---|
| `GET` | `/api/health` | Publico | Verifica a API e a conexao com o banco; devolve versao e ambiente (`200` ou `503`) |
| `POST` | `/api/auth/register` | Publico | Cria conta de organizador ou prestador |
| `POST` | `/api/auth/login` | Publico | Emite token Bearer |
| `POST` | `/api/auth/logout` | Autenticado | Revoga a sessao do token enviado |
| `GET` | `/api/admin/usuarios` | Administrador | Lista contas para gerenciamento, com paginacao |
| `PATCH` | `/api/admin/usuarios/{id}/status` | Administrador | Desativa ou reativa uma conta; exige `ativo` e `motivo` |
| `GET` | `/api/admin/servicos` | Administrador | Lista publicacoes incluindo estado ativo e visibilidade |
| `PATCH` | `/api/admin/servicos/{id}/visibilidade` | Administrador | Oculta ou restaura a publicacao; exige `visivel_catalogo` e `motivo` |
| `GET` | `/api/admin/moderacoes` | Administrador | Consulta o registro imutavel de acoes de moderacao, com paginacao |
| `GET` | `/api/servicos` | Publico | Busca servicos ativos e visiveis por `termo`, `categoria`, `preco_minimo`, `preco_maximo`, `localizacao` e periodo (`data_inicio` + `data_fim`); suporta paginacao `limit`/`offset` |
| `GET` | `/api/servicos/{id}` | Publico | Consulta um servico ativo e visivel |
| `POST` | `/api/servicos` | Prestador | Cadastra servico proprio com preco e localizacao |
| `GET` | `/api/prestador/servicos` | Prestador | Lista servicos proprios ativos e inativos |
| `PATCH` | `/api/servicos/{id}` | Prestador titular | Atualiza dados descritivos; preco/localizacao ficam protegidos por reserva ativa |
| `DELETE` | `/api/servicos/{id}` | Prestador titular | Desativa logicamente o servico se nao houver reserva ativa |
| `POST` | `/api/servicos/{id}/disponibilidades` | Prestador titular | Adiciona periodo disponivel ou bloqueio manual |
| `GET` | `/api/servicos/{id}/disponibilidades` | Prestador titular | Lista periodos de disponibilidade e bloqueios proprios |
| `DELETE` | `/api/servicos/{id}/disponibilidades/{availability_id}` | Prestador titular | Desativa periodo de disponibilidade |
| `POST` | `/api/servicos/{id}/arquivos` | Prestador titular | Armazena JPEG/PNG/WebP/PDF/DOCX de ate 10.000.000 bytes |
| `GET` | `/api/arquivos/{uuid}` | Publico | Baixa anexo ativo de servico ativo e visivel |
| `DELETE` | `/api/servicos/{id}/arquivos/{file_id}` | Prestador titular | Desativa logicamente anexo proprio |
| `POST` | `/api/eventos` | Organizador | Cria evento proprio |
| `GET` | `/api/eventos` | Organizador | Lista eventos proprios |
| `PATCH` | `/api/eventos/{id}` | Organizador titular | Atualiza nome e descricao; periodo e local nao mudam enquanto houver reserva ativa |
| `DELETE` | `/api/eventos/{id}` | Organizador titular | Desativa logicamente o evento se nao houver reserva ativa |
| `POST` | `/api/reservas` | Organizador | Solicita reserva em periodo disponivel e registra auditoria |
| `GET` | `/api/reservas` | Organizador ou prestador | Lista as reservas do ator autenticado (o prestador ve somente as dos proprios servicos); `?status=` filtra por estado e um valor fora dos 8 estados devolve `422` |
| `GET` | `/api/reservas/{id}` | Participante | Consulta reserva propria, com `nome_evento` e `nome_solicitante`; quem nao participa recebe `403` |
| `POST` | `/api/reservas/{id}/analise` | Prestador titular | Transita de `SOLICITADA` para `EM_ANALISE` |
| `POST` | `/api/reservas/{id}/decisao` | Prestador titular | Aprova ou recusa; recusa exige justificativa com 10 caracteres ou mais |
| `POST` | `/api/reservas/{id}/confirmacao` | Organizador titular | Confirma aprovacao em ate 48 horas, sob bloqueio transacional da reserva |
| `POST` | `/api/reservas/{id}/cancelamento` | Organizador titular ou prestador titular | Cancela com justificativa de pelo menos 10 caracteres antes do inicio do evento; prestador somente cancela reservas confirmadas |
| `POST` | `/api/jobs/reservas/expiracoes` | Administrador | Expira reservas sem resposta ha 48 horas; destinado a uma rotina agendada |
| `CLI` | `python -m eventfy_api.scheduled_jobs --once` | Processo operacional | Expira SLAs e finaliza reservas confirmadas após `data_fim` |
| `GET` | `/api/reservas/{id}/historico` | Participante | Consulta transicoes em ordem cronologica |
| `POST` | `/api/reservas/{id}/avaliacao` | Organizador titular | Registra nota inteira de 1 a 5 (`{"nota": 4}`), sem comentario, uma unica vez, somente em reserva `FINALIZADA`; `409 RESERVATION_NOT_FINALIZED`, `409 RESERVATION_ALREADY_RATED`, `422` para nota invalida ou campo extra |
| `GET` | `/api/reservas/{id}/avaliacao` | Participante | Consulta a nota registrada; `404 RATING_NOT_FOUND` enquanto nao ha avaliacao |

O servidor valida papel, titularidade, periodo do evento, disponibilidade, estado atual, justificativa, prazo e conflitos. O periodo do evento aceita inicio igual ao fim; os periodos de reserva e disponibilidade exigem fim posterior ao inicio. Eventos com reservas ativas (`SOLICITADA`, `EM_ANALISE`, `APROVADA` ou `CONFIRMADA`) permitem edicao de nome e descricao, mas bloqueiam mudancas de periodo/local e desativacao. A expiracao tambem e verificada ao consultar ou tentar alterar uma reserva. As mutacoes e os respectivos registros de historico usam a mesma transacao PostgreSQL; o pre-bloqueio de agenda referencia diretamente a reserva e e liberado ao cancelar ou expirar. A restricao de exclusao de `reserva` e os bloqueios de linha protegem contra conflitos e requisicoes concorrentes.

Consultas SQL usam parâmetros Psycopg para valores externos; trechos SQL dinâmicos são restritos a predicados internos definidos pelo servidor. Limites de tamanho e formato são aplicados no schema da API e novamente pelo banco quando há restrições. A resposta `422` expõe somente campo, tipo e mensagem da validação, sem repetir o valor recebido ou detalhes internos do banco.
Consultas SQL usam parâmetros Psycopg para valores externos; trechos SQL dinâmicos são restritos a predicados internos definidos pelo servidor. Limites de tamanho e formato são aplicados no schema da API e novamente pelo banco quando há restrições. A resposta `422` expõe somente campo, tipo e mensagem da validação, sem repetir o valor recebido ou detalhes internos do banco.

As rotas administrativas requerem papel `ADMINISTRADOR`; os demais papeis recebem `403`. Acoes exigem motivo e gravam ator, alvo, operacao, instante e motivo em `historico_moderacao`, cuja trilha e imutavel. Desativar uma conta revoga suas sessoes. A ultima conta administradora ativa e a propria conta do administrador autenticado nao podem ser desativadas. Ocultar uma publicacao altera `visivel_catalogo`, separado do estado ativo do prestador; a publicacao deixa de aparecer no catalogo, detalhe, downloads e novas reservas. Nenhuma dessas operacoes altera ou cancela reservas existentes.

Em produção, configure `PYTHONPATH=api` e execute `python -m eventfy_api.scheduled_jobs --once` por um agendador de plataforma a cada minuto, ou mantenha `python -m eventfy_api.scheduled_jobs --interval-seconds 60` como processo dedicado. O job usa lock transacional compartilhado, grava transições no histórico e registra resultado/falhas no log do processo; configure o supervisor para reiniciar o processo após falha.

Filtros de data devem ser enviados juntos e incluir fuso horario. Quando usados, o servico precisa ter um intervalo `DISPONIVEL` que cubra todo o periodo, sem bloqueio manual ou reserva ativa conflitante. A ordenacao por identificador e a paginacao limitada a 100 resultados permitem percorrer catalogos maiores.

Uploads verificam limite de bytes, extensao, assinatura do conteudo e MIME declarado. Em desenvolvimento, os binarios ficam em `LOCAL_DOS_ARQUIVOS` (padrao `./uploads`) e o banco armazena somente os metadados e URL. A rota de download consulta novamente o estado logico do anexo e do servico antes de entregar o arquivo.

## Testes

Prepare um banco isolado com as migracoes aplicadas e aponte `TEST_DATABASE_URL` para ele; nao use uma base com dados importantes. Execute:

```powershell
$env:TEST_DATABASE_URL = 'postgresql://postgres:SENHA_LOCAL@localhost:5432/eventfy_test'
pytest
```

Os testes de integracao cobrem cadastro e hash de senha, login/logout e revogacao de token, usuarios inativos, matriz de papeis e titularidade, filtros de catalogo, 200 servicos dentro do limite de 3 segundos, protecao de servico com reserva ativa, gerenciamento de eventos, limites de periodo e protecao de eventos com reservas ativas, disponibilidade, validacao e ciclo de vida de anexos, fluxo de solicitacao ate confirmacao, cancelamento e liberacao de agenda, expiracao em cada etapa, historico, recusa sem motivo suficiente, controle de acesso, conflito de agenda e confirmacoes concorrentes.

Ao iniciar e ao terminar uma execucao, a fixture de testes recria completamente o schema do banco apontado por `TEST_DATABASE_URL` a partir das migracoes. Use exclusivamente um banco descartavel de testes: executar `pytest` duas vezes seguidas deve produzir o mesmo conjunto de dados sem conflitos residuais.
