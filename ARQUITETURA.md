# Arquitetura do EventFy

**EVT-01 · Proposta para revisão da equipe.** O EventFy conecta organizadores a prestadores de serviços. A decisão que mais pesa na arquitetura é a aprovação de uma reserva. Se duas solicitações disputarem o mesmo intervalo de um serviço, apenas uma poderá ocupá-lo. Agenda, reserva e histórico precisam registrar o mesmo resultado.

O ambiente local inclui o protótipo e a API REST. A API implementa autenticação, catálogo e anexos, eventos e o fluxo de reservas com histórico e controle concorrente de agenda. As vistas abaixo descrevem a arquitetura e seus limites atuais; a situação das entregas é registrada no backlog e nas issues correspondentes. [Issue #21](https://github.com/dudanegreiro/EventFy/issues/21) · [Requisitos](./docs/REQUISITOS.md) · [Modelo de domínio](./docs/diagrams/modelo-dominio.md)

## Tecnologias e versões de referência

| Área | Escolha | Uso no projeto |
|---|---|---|
| Frontend | HTML Living Standard, CSS com Grid/Flexbox e JavaScript ECMAScript 2022 | Reaproveitar o protótipo. O navegador consome JSON com Fetch. A interface dispensa compilação e pode ser servida como arquivos estáticos. |
| API | Python 3.14, FastAPI 0.165.0 e Uvicorn 0.54.0 | Validar requisições, servir rotas HTTP e publicar o contrato OpenAPI. O ambiente local lê o arquivo de configuração com python-dotenv 1.2.4. |
| Persistência | PostgreSQL 17 e Psycopg 3.3.9 | Executar SQL parametrizado e transações. As migrações versionadas e os dados fictícios estão em `db/migrations/` e `docs/DATABASE.md`; as rotas de negócio usam essa persistência transacional. |
| Autenticação | JWT Bearer com HS256, PyJWT 2.x (a partir de 2.10) e bcrypt pelo pgcrypto do PostgreSQL 17 | A EVT-04 implementa login, expiração e revogação de sessão. |
| Anexos | Sistema de arquivos em volume persistente, acessado por `pathlib` do Python 3.14 | Conservar os binários fora do banco e servir o conteúdo pela API. |
| Testes | pytest 8.4.x, HTTPX 0.28.x e PostgreSQL 17 | Testes de unidade para regras de domínio e testes de integração da API com banco isolado. O uso do mesmo SGBD permite testar conflitos reais de agenda. |

As dependências da API estão em [requirements.txt](./requirements.txt), e as ferramentas de desenvolvimento e teste em [requirements-dev.txt](./requirements-dev.txt). O runner diagnóstico inicial da EVT-01 mantém suas dependências em [dev/requirements.txt](./dev/requirements.txt). Banco, API e autenticação foram implementados nas [EVT-02](https://github.com/dudanegreiro/EventFy/issues/22), [EVT-03](https://github.com/dudanegreiro/EventFy/issues/23) e [EVT-04](https://github.com/dudanegreiro/EventFy/issues/24).

## 1. Vista lógica

```mermaid
flowchart LR
    UI["Interface do organizador e do prestador"] -->|REST/JSON| API["API"]
    API --> Ident["Identidade e autorização"]
    API --> Catalogo["Catálogo e anexos"]
    API --> Eventos["Eventos"]
    API --> Reservas["Reservas e histórico"]
    Reservas --> Agenda["Disponibilidade do serviço"]
    Reservas --> Politica["Políticas de transição e cancelamento"]
    Catalogo --> Arquivos["Armazenamento de arquivos"]
```

Identidade fornece o usuário e o papel. Cada operação de escrita verifica a propriedade do evento ou serviço. Reservas coordena a transição, verifica disponibilidade e registra o autor e a justificativa. A política de prazo fica no domínio para que uma mudança de 45 para 60 dias tenha um único ponto de alteração. Essas responsabilidades seguem os [critérios de isolamento do projeto](./docs/PROJETO.md).

## 2. Vista de desenvolvimento

```mermaid
flowchart TB
    subgraph Backend["API executável · api/eventfy_api"]
        Rotas["main.py · rotas e regras"]
        Auth["security.py · autenticação e autorização"]
        Schemas["schemas.py · validação e respostas"]
        Config["config.py · configuração"]
        Dados["database.py · conexões PostgreSQL"]
        Arquivos["filesystem configurável · anexos"]
        Rotas --> Auth
        Rotas --> Schemas
        Rotas --> Dados
        Rotas --> Arquivos
    end
    PostgreSQL["PostgreSQL 17"]
    Migracoes["db/migrations/ · esquema e dados"] --> PostgreSQL
    Dados --> PostgreSQL
    Testes["tests/ · pytest e HTTPX"] --> Rotas
    subgraph Prototipo["Protótipo demonstrativo"]
        Front["prototipo/ · HTML, CSS e JavaScript"]
    end
```

O contrato entre o navegador e o backend é HTTP sob `/api/`. A API de negócio expõe `GET /api/health` e o contrato completo em `/openapi.json`. O runner diagnóstico inicial da EVT-01, em `dev/ambiente.py`, continua disponível para conferir o PostgreSQL e servir o protótipo separadamente. As telas do protótipo usam dados de demonstração.

## 3. Vista de processos

A aprovação ilustra a fronteira transacional implementada nas EVT-03 e EVT-06. O conflito é decidido pelo banco mesmo quando duas requisições passam simultaneamente pela verificação inicial.

```mermaid
sequenceDiagram
    actor P as Prestador
    participant UI as Navegador
    participant API as API de reservas
    participant BD as PostgreSQL
    P->>UI: Aprovar solicitação
    UI->>API: Enviar aprovação e credencial
    API->>BD: Abrir transação e validar sessão, titular e estado
    API->>BD: Reservar intervalo e atualizar reserva e histórico
    alt Intervalo disponível e transição válida
        API->>BD: COMMIT
        API-->>UI: Sucesso com o novo estado
    else Conflito entre reservas
        API->>BD: ROLLBACK
        API-->>UI: HTTP 409
    end
```

A EVT-06 implementa expiração agendada e lazy para reservas sem resposta após 48 horas. A rotina e as rotas de reserva revalidam e bloqueiam o estado dentro da transação para impedir que aprovação, cancelamento e expiração confirmem decisões incompatíveis. [Ciclo de vida da reserva](./docs/diagrams/estados-reserva.md)

## 4. Vista de implantação

```mermaid
flowchart LR
    subgraph Local["Desenvolvimento"]
        Browser["Navegador"] -->|HTTP em 127.0.0.1:8000| App["Uvicorn + API FastAPI"]
        App -->|Psycopg em 127.0.0.1:5432| DevDB[("PostgreSQL 17")]
        Browser -->|arquivos estáticos| Front["prototipo/"]
        App --> Volume["LOCAL_DOS_ARQUIVOS"]
    end
    subgraph Alvo["Topologia prevista para implantação"]
        Cliente["Navegador"] -->|HTTPS| Web["Entrada web e arquivos estáticos"]
        Web -->|/api/| Backend["Backend FastAPI"]
        Backend --> DB[("PostgreSQL em rede privada")]
        Backend --> Vol["Volume persistente de anexos"]
        Job["Rotina agendada"] --> DB
    end
```

O ambiente local precisa apenas de Python e PostgreSQL. Na topologia de implantação, a interface e a API compartilham uma origem pública e o banco recebe conexões internas. O agendador executa o código de domínio do backend. A separação entre desenvolvimento, homologação e produção está documentada em [`docs/AMBIENTES.md`](./docs/AMBIENTES.md); a escolha do provedor e a configuração de backup ficam nas entregas correspondentes. [Ambientes · EVT-33](./docs/AMBIENTES.md) · [Plataforma · EVT-34](https://github.com/dudanegreiro/EventFy/issues/54)

## Registro das decisões arquiteturais

### ADR-01 · Monólito modular

**Decisão.** Implantar uma API e organizar o código por identidade, catálogo, eventos e reservas. Manter regras voláteis, como prazos e disponibilidade, atrás de operações de domínio.

**Motivo e consequência.** A equipe consegue aprovar uma reserva e gravar agenda e histórico em uma única transação. Microsserviços exigiriam coordenar falhas entre serviços para essa mesma operação. Uma aplicação com regras concentradas nos handlers tornaria mudanças de prazo dependentes de cada rota. Com o monólito modular, os módulos compartilham a implantação e releases do backend são coordenados pela equipe.

### ADR-02 · PostgreSQL para dados transacionais

**Decisão.** Persistir entidades em PostgreSQL 17. Usar chaves estrangeiras, migrações SQL versionadas e transações para reserva, agenda e histórico. Representar o período por um intervalo e aplicar uma restrição de exclusão aos bloqueios ativos do mesmo serviço.

**Motivo e consequência.** A restrição protege a agenda inclusive sob concorrência (RNF-02). SQLite simplificaria a instalação, mas exigiria outra implementação e outro teste para a exclusão de intervalos. A equipe passa a manter um servidor local e usa a mesma família de banco na integração. [Modelo de dados](./docs/diagrams/modelo-dados.md) · [Restrições sobre intervalos no PostgreSQL](https://www.postgresql.org/docs/17/rangetypes.html#RANGETYPES-CONSTRAINT)

### ADR-03 · Anexos em volume persistente

**Decisão.** Gravar arquivos em diretório privado configurado por `LOCAL_DOS_ARQUIVOS`. O backend gera a chave de armazenamento, verifica titularidade no envio, valida o conteúdo e o tipo permitido (JPEG, PNG, WebP, PDF ou DOCX) e aplica o limite de 10.000.000 bytes. A tabela `ARQUIVO` guarda metadados e URL de acesso pela API (RF19 e RE-04).

**Motivo e consequência.** Guardar binários em colunas do banco contrariaria RE-04. Um serviço de objetos acrescentaria credenciais e provisionamento ao ambiente inicial. O volume atende à primeira implantação com uma instância do backend. A operação precisa incluir o volume no backup e remover arquivos órfãos se a gravação de metadados falhar. Múltiplas instâncias exigirão armazenamento compartilhado ou serviço de objetos.

### ADR-04 · Autenticação e autorização

**Decisão.** A API emite JWT Bearer assinado com HS256, com validade inicial de 30 minutos. O segredo vem de `CHAVE_SECRETA_JWT`. O identificador do token corresponde a uma sessão revogável no banco. Em rotas protegidas, a API valida assinatura e prazo, consulta a sessão e o usuário ativo e confere papel e propriedade do recurso. Senhas usam bcrypt com salt e custo 12 via pgcrypto (RNF-01 e RNF-07).

**Motivo e consequência.** Um token aceito apenas pela assinatura continuaria válido após o logout até expirar. A consulta da sessão permite revogação imediata ao custo de uma leitura por requisição protegida. Um provedor de identidade externo acrescentaria configuração e dependência de rede à demonstração acadêmica. A equipe fica responsável por proteger o segredo e transportar as credenciais por HTTPS na implantação.

### ADR-05 · Plataforma de implantação PaaS (Render)

**Decisão.** Implantar o EventFy no provedor PaaS **Render** (`https://render.com`), utilizando Web Service (FastAPI/Uvicorn), PostgreSQL 17 gerenciado em rede privada (com `btree_gist` e `pgcrypto`), Persistent Disk para `LOCAL_DOS_ARQUIVOS`, Cron Jobs para rotinas agendadas (`EVT-21`/`EVT-38`) e grupos de variáveis isolados por ambiente (`homologacao` e `producao`). URLs convencionadas: `https://eventfy-api.onrender.com` (produção) e `https://eventfy-homolog.onrender.com` (homologação), detalhadas em [`docs/PLATAFORMA-IMPLANTACAO.md`](./docs/PLATAFORMA-IMPLANTACAO.md).

**Alternativas descartadas.** VPS/IaaS manual (custo alto de manutenção de SO, Nginx, TLS e backup para equipe de 5 pessoas), Serverless puro/Vercel (sem disco persistente e atrito com conexões transacionais PostgreSQL), Fly.io (maior complexidade operacional do banco) e Railway (cobrança variável por uso contínuo e menor padronização para disco + cron).

**Motivo e consequência.** O PaaS reduz esforço de operação sem introduzir código proprietário na aplicação. Como consequências aceitas, o uso de disco persistente limita o serviço a uma instância (suficiente para o escopo atual; escalabilidade futura exigirá Object Storage S3-compatível) e planos gratuitos possuem hibernação por inatividade (mitigada por plano contínuo ou aquecimento prévio via `/api/health` na demonstração).

**Registro de 03/12/2026: publicação de demonstração no plano gratuito.** Para a review final, a aplicação foi publicada no plano gratuito do Render, e não na topologia acima. São um Web Service (`https://eventfy-api-64th.onrender.com`), um Static Site (`https://eventfy-g9yd.onrender.com`) e um PostgreSQL 17 gratuito. Ficaram de fora o disco persistente (os anexos ficam em `/tmp` e se perdem a cada deploy), o Cron Job (#58), a homologação e o deploy a cada merge (a publicação é feita pelo `deploy.yml`, por tag ou pelo botão do workflow). O motivo foi o prazo da review e o custo zero. A consequência aceita é que a decisão acima continua sendo a referência para uma operação contínua: o `render.yaml` e o `.github/workflows/deploy.yml` (seção 8.3 de `docs/OPERACAO.md`) a implementam, e a publicação de demonstração está descrita na seção 8.4. Se a condição mudar e houver operação contínua, o caminho é aplicar o `render.yaml` num plano pago e cadastrar os segredos do Environment `producao`.
