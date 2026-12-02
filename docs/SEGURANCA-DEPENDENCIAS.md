# Segurança de dependências e cadeia de suprimentos

Este documento registra as dependências de terceiros do EventFy, a forma de auditá-las, o plano de resposta a vulnerabilidades e a política de atualização. Origem: EVT-29 (#49), conforme o capítulo 13 (segurança e cadeia de suprimentos). O tratamento de segredos é objeto da EVT-28 (#48).

## 1. Inventário de dependências

### 1.1 Onde as dependências são declaradas

| Arquivo | Conteúdo |
|---|---|
| [`requirements.txt`](../requirements.txt) | Dependências diretas de produção (API). |
| [`requirements-dev.txt`](../requirements-dev.txt) | Inclui `requirements.txt` e acrescenta as ferramentas de teste, cobertura e lint. Fonte usada pelo CI e pela auditoria. |
| [`dev/requirements.txt`](../dev/requirements.txt) | Lista com versões fixas do ambiente local da EVT-01. O CI só a usa se `requirements-dev.txt` não existir. Ver a seção 4. |

As versões são declaradas em faixas (`>=piso,<próxima major`) e não há arquivo de travamento (*lockfile*). Por isso, a versão instalada depende do momento da instalação, e o inventário abaixo é uma fotografia datada.

### 1.2 Resolução de 02/12/2026

Resultado de `pip-audit -r requirements-dev.txt` em Windows com Python 3.14: **36 pacotes, sendo 10 diretos e 26 transitivos, sem vulnerabilidade conhecida.** Em Linux (CI), os marcadores de plataforma dos pacotes acrescentam `uvloop` e dispensam `colorama` e `tzdata`.

| Pacote | Versão | Tipo | Uso | Finalidade ou origem |
|---|---|---|---|---|
| `annotated-doc` | 0.0.7 | transitiva | — | Trazida por: fastapi |
| `annotated-types` | 0.8.0 | transitiva | — | Trazida por: pydantic |
| `anyio` | 4.16.0 | transitiva | — | Trazida por: fastapi, httpx, starlette, watchfiles |
| `certifi` | 2026.11.20 | transitiva | — | Trazida por: httpcore, httpx |
| `click` | 8.5.1 | transitiva | — | Trazida por: uvicorn |
| `colorama` | 0.4.6 | transitiva | — | Trazida por: pytest |
| `coverage` | 7.18.0 | transitiva | — | Trazida por: pytest-cov |
| `fastapi` | 0.165.0 | direta | produção | Framework web da API |
| `h11` | 0.16.0 | transitiva | — | Trazida por: httpcore, uvicorn |
| `httpcore` | 1.0.9 | transitiva | — | Trazida por: httpx |
| `httptools` | 0.9.0 | transitiva | — | Extra `standard` do `uvicorn` |
| `httpx` | 0.29.0 | direta | teste | Cliente HTTP usado pelo cliente de teste da API |
| `idna` | 3.20 | transitiva | — | Trazida por: anyio, httpx |
| `iniconfig` | 2.3.1 | transitiva | — | Trazida por: pytest |
| `opentelemetry-api` | 1.45.3 | transitiva | — | Trazida por: fastapi |
| `pluggy` | 1.7.0 | transitiva | — | Trazida por: pytest, pytest-cov |
| `psycopg` | 3.3.9 | direta | produção | Acesso ao PostgreSQL |
| `psycopg-binary` | 3.3.9 | transitiva | — | Extra `binary` do `psycopg` |
| `pydantic` | 2.14.4 | transitiva | — | Trazida por: fastapi, pydantic-settings |
| `pydantic-core` | 2.50.5 | transitiva | — | Trazida por: pydantic |
| `pydantic-settings` | 2.16.3 | direta | produção | Leitura das configurações por variáveis de ambiente |
| `pygments` | 2.21.0 | transitiva | — | Trazida por: pytest |
| `pyjwt` | 2.15.1 | direta | produção | Emissão e validação dos tokens de sessão |
| `pytest` | 9.2.0 | direta | teste | Execução dos testes automatizados |
| `pytest-cov` | 6.3.0 | direta | teste | Relatório de cobertura dos testes |
| `python-dotenv` | 1.2.4 | transitiva | — | Trazida por: pydantic-settings |
| `python-multipart` | 0.0.34 | direta | produção | Recebimento de arquivos enviados (anexos) |
| `pyyaml` | 6.0.4 | transitiva | — | Extra `standard` do `uvicorn` |
| `ruff` | 0.17.6 | direta | teste | Formatação e análise estática do código |
| `starlette` | 1.10.0 | transitiva | — | Trazida por: fastapi |
| `typing-extensions` | 4.16.0 | transitiva | — | Trazida por: anyio, fastapi, opentelemetry-api, pydantic, pydantic-settings, pydantic_core, typing-inspection |
| `typing-inspection` | 0.4.5 | transitiva | — | Trazida por: fastapi, pydantic, pydantic-settings |
| `tzdata` | 2026.6 | transitiva | — | Trazida por: psycopg |
| `uvicorn` | 0.55.0 | direta | produção | Servidor ASGI que executa a API |
| `watchfiles` | 1.3.0 | transitiva | — | Extra `standard` do `uvicorn` (e `anyio` como requisito) |
| `websockets` | 17.4 | transitiva | — | Extra `standard` do `uvicorn` |

Para regenerar a tabela:

```powershell
pip-audit -r requirements-dev.txt --strict --desc -f json -o auditoria.json
pip show <pacote>   # campo "Required-by" indica quem trouxe a dependência
```

## 2. Auditoria automática

### 2.1 No CI (fluxo proposto, ainda não ativo)

O fluxo está em [`ci/dependency-audit.yml`](./ci/dependency-audit.yml) e **ainda não está ativo**: criar arquivos em `.github/workflows/` exige a permissão `workflow` no token de quem publica, que não foi usada neste PR. Para ativá-lo, um PR de quem tenha essa permissão deve mover o arquivo:

```powershell
git mv docs/ci/dependency-audit.yml .github/workflows/dependency-audit.yml
```

Depois de ativado, o fluxo executa `pip-audit --strict` sobre `requirements-dev.txt` (e sobre `dev/requirements.txt`, quando existir):

- em todo pull request que altere um arquivo de dependências ou o próprio fluxo;
- em todo *push* no `main` que altere esses arquivos;
- **toda segunda-feira, às 11h UTC** (8h em Palmas), para detectar vulnerabilidades divulgadas depois da última alteração;
- sob demanda, pela aba *Actions* (`workflow_dispatch`).

O fluxo falha quando há vulnerabilidade conhecida ou quando algum pacote não pode ser auditado (`--strict`). O fluxo é independente do check obrigatório `ci`: uma falha não impede o merge sozinha, mas deve ser tratada conforme a seção 3.

### 2.2 Localmente

Em um ambiente virtual separado, para não alterar o ambiente do projeto:

```powershell
python -m venv .venv-audit
.\.venv-audit\Scripts\python.exe -m pip install pip-audit==2.10.1
.\.venv-audit\Scripts\python.exe -m pip_audit -r requirements-dev.txt --strict --desc
```

Código de saída `0` indica ausência de vulnerabilidades conhecidas; `1`, presença. A base consultada é a do PyPI, de modo que o resultado muda com o tempo.

## 3. Plano de resposta a vulnerabilidades

### 3.1 Classificação e prazos

| Gravidade | Critério | Avaliar em | Corrigir ou mitigar em |
|---|---|---|---|
| **Crítica** | Dependência de produção; exploração remota, sem autenticação ou com execução de código ou vazamento de dados | 1 dia útil | 3 dias, inclusive fora do ciclo normal de entregas |
| **Alta** | Dependência de produção; exige autenticação ou condição específica | 2 dias úteis | 7 dias |
| **Média ou baixa** | Dependência apenas de teste ou desenvolvimento, exploração local ou improvável no ambiente do projeto | 5 dias úteis | Próxima atualização, em até 30 dias |

### 3.2 Responsáveis

| Papel | Responsabilidade |
|---|---|
| Processos e qualidade | Acompanha o resultado da auditoria, abre a issue e registra o caso na seção 3.5. |
| Backend | Avalia se o código usa o recurso afetado e aplica a correção. |
| Arquitetura e operação | Decide mitigações de implantação (versão do runtime, configuração, bloqueio de rota). |
| Revisor independente | Confere a correção, conforme a Definição de Pronto. |

### 3.3 Passos

1. **Confirmar:** identificar o pacote, a versão instalada, o identificador (PYSEC, GHSA ou CVE) e a versão corrigida.
2. **Avaliar a exposição:** verificar se o pacote é de produção ou de teste, se o recurso afetado é usado e em quais plataformas.
3. **Classificar** conforme a seção 3.1 e abrir uma issue com o rótulo `security` (e `bug` ou `divida-tecnica`, quando não for corrigida no mesmo PR).
4. **Corrigir:** subir o piso da faixa em `requirements.txt` ou `requirements-dev.txt` para a versão corrigida; quando não houver correção, aplicar mitigação e registrar o motivo.
5. **Validar:** executar a suíte completa e a auditoria (seção 2.2) e conferir que o código de saída é `0`.
6. **Registrar:** acrescentar a linha na seção 3.5, atualizar o inventário da seção 1.2 e o `CHANGELOG.md`.

### 3.4 Exceções

Uma vulnerabilidade só pode ser ignorada (`--ignore-vuln <ID>` no fluxo de auditoria) quando não houver correção disponível ou aplicável. Toda exceção exige justificativa, responsável e **data de revisão em até 30 dias**, e é listada abaixo.

| Identificador | Pacote | Justificativa | Responsável | Revisar até |
|---|---|---|---|---|
| — | — | Nenhuma exceção vigente. | — | — |

### 3.5 Registro de vulnerabilidades tratadas

| Data | Identificador | Pacote e versão | Gravidade | Tratamento |
|---|---|---|---|---|
| 28/11/2026 | PYSEC-2026-1845 (CVE-2025-71176, GHSA-6w46-j5rx-g56g) | `pytest` 8.4.2 | Baixa | Dependência de teste, afeta apenas sistemas UNIX (uso previsível do diretório `/tmp/pytest-of-{usuário}`) e o CI usa uma máquina descartável de um único usuário. Corrigido em `pytest` 9.0.3: faixa alterada de `>=8.3,<9` para `>=9.0.3,<10`, com a suíte completa passando e a auditoria sem vulnerabilidades. |

## 4. Dependências descartadas e em avaliação

Toda dependência removida, recusada em revisão ou substituída registra aqui a data, o motivo e a alternativa. A tabela de decisões abaixo é a fonte para quem perguntar "por que não usamos X".

| Data | Item | Decisão | Motivo | Alternativa |
|---|---|---|---|---|
| 28/11/2026 | `pytest>=8.3,<9` | Descartada a faixa | Todas as versões 8.x têm a vulnerabilidade PYSEC-2026-1845 | `pytest>=9.0.3,<10` |

Itens identificados na auditoria e **ainda sem decisão**:

| Item | Observação | Decisão pendente |
|---|---|---|
| `dev/requirements.txt` | Segunda lista de dependências, com versões fixas e composição diferente de `requirements.txt` (inclui `python-dotenv`; não inclui `PyJWT` nem `python-multipart`). Só o CI a usa, como alternativa. | Manter, sincronizar com `requirements.txt` ou remover. |
| Extra `uvicorn[standard]` | Traz `httptools`, `pyyaml`, `watchfiles`, `websockets` e `python-dotenv`. A API não usa WebSocket nem recarga automática. | Manter ou usar `uvicorn` sem o extra para reduzir a superfície. |

## 5. Política de atualização

### 5.1 Regras

1. **Faixas de versão:** manter `>=piso,<próxima major`. O piso sobe quando uma correção de segurança exige ou quando uma funcionalidade nova é necessária.
2. **Atualização de segurança:** fora do ciclo, nos prazos da seção 3.1.
3. **Atualização de rotina:** uma vez por mês, o responsável por processos e qualidade executa `pip list --outdated` em um ambiente limpo e abre um único PR com as atualizações compatíveis, com a suíte completa passando e a auditoria sem vulnerabilidades.
4. **Mudança de versão maior:** exige PR próprio, com os testes ajustados e nota no `CHANGELOG.md`.
5. **Nova dependência:** o PR justifica a necessidade e a alternativa na biblioteca padrão, indica quem a mantém e a data do último lançamento, conta as dependências transitivas que ela acrescenta e atualiza o inventário da seção 1.2.
6. **Auditoria:** nenhum PR que altere dependências é integrado com a auditoria vermelha, salvo exceção registrada na seção 3.4. Enquanto o fluxo da seção 2.1 não estiver ativo, quem altera as dependências executa a auditoria local da seção 2.2 antes do merge e registra o resultado no PR.

### 5.2 Recomendações ainda não aplicadas

Dependem de decisão da equipe e de permissões no repositório:

- **Atualizações automáticas (Dependabot).** Exemplo de `.github/dependabot.yml`, que abriria até 2 PRs por mês:

  ```yaml
  version: 2
  updates:
    - package-ecosystem: "pip"
      directory: "/"
      schedule:
        interval: "monthly"
      open-pull-requests-limit: 2
    - package-ecosystem: "github-actions"
      directory: "/"
      schedule:
        interval: "monthly"
  ```

- **Fixar as ações do GitHub por commit.** Os fluxos usam tags móveis (`actions/checkout@v4`, `actions/setup-python@v5`). Fixar o identificador completo do commit evita que uma tag seja redirecionada.
- **Arquivo de travamento.** Um `requirements.lock` gerado a partir da resolução do inventário tornaria as instalações reprodutíveis, ao custo de manutenção a cada atualização.
