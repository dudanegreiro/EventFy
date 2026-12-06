# Release v1.0.0

A versão de entrega do EventFy é a tag anotada **`v1.0.0`** no `main` (EVT-44, #64). Este documento diz como ela é criada e como conferir.

## Quando criar

Só depois do último PR integrado no dia da entrega, com o CI verde no `main`. O PR da versão é o último a entrar. Ele fecha o `CHANGELOG.md` na seção `[1.0.0]` e troca a versão padrão para `1.0.0` em `api/eventfy_api/config.py`, `api/eventfy_api/main.py`, `pyproject.toml` e `.env.example`.

## A tag antiga

Uma tag `v1.0.0` foi criada em 30/11/2026 no commit `9ce40a8`, antes de boa parte da entrega (bloqueio de login, histórico na tela, health check com versão). Nenhuma release foi publicada com ela. Por isso ela é **substituída** pela tag do commit final, e não mantida:

```powershell
git fetch origin --tags
git checkout main
git pull
git tag -d v1.0.0
git push origin :refs/tags/v1.0.0
git tag -a v1.0.0 -m "EventFy v1.0.0 - entrega final"
git push origin v1.0.0
```

Quem já tinha baixado a tag antiga atualiza com `git fetch origin --tags --force`.

## Como conferir

```powershell
git fetch origin main --tags --force
git cat-file -t v1.0.0                                   # deve dizer: tag (anotada)
git rev-parse --short 'v1.0.0^{commit}'                  # commit da entrega
git merge-base --is-ancestor 'v1.0.0^{commit}' origin/main; $LASTEXITCODE   # deve dizer: 0
git show v1.0.0 --no-patch --format=fuller
```

Com a API iniciada a partir da tag (`git checkout v1.0.0`):

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
(Invoke-RestMethod http://127.0.0.1:8000/openapi.json).info.version
```

Resultado esperado: o health check responde `status: ok`, `version: 1.0.0` e `database: ok`, e o `/openapi.json` mostra `1.0.0`. Se o ambiente definir `VERSAO_APP`, ela precisa ser `1.0.0`. Na produção, a `VERSAO_APP` é `v1.0.0`, com o "v", porque a Etapa 5 do `deploy.yml` confere a versão do `/api/health` contra o nome da tag.

## Implantação

O ambiente implantado deve ser construído a partir da tag `v1.0.0`, e nunca do `main` ou de outro ramo. A plataforma é o Render (ADR-05, [`PLATAFORMA-IMPLANTACAO.md`](./PLATAFORMA-IMPLANTACAO.md)). O procedimento repetível de implantação é a EVT-35 (#55). Enquanto ele não estiver integrado, a demonstração usa a máquina local na tag `v1.0.0`, como prevê o plano de falha do roteiro da review final (#65).

## Registro da publicação

- **03/12/2026:** tag `v1.0.0` recriada como anotada no commit `f025d20` e [Release](https://github.com/dudanegreiro/EventFy/releases/tag/v1.0.0) publicada.
- O primeiro push da tag disparou o `deploy.yml`, que falhou ao baixar a tag de novo (`would clobber existing tag`). A correção entrou no PR #158.
- O deploy da tag pelo botão "Run workflow" publicou o commit exato no Render, mas a conferência final falhou porque o job de implantação não baixava o código. A correção entrou no PR #163.
- **Deploy verde de ponta a ponta:** [run 47101788281](https://github.com/dudanegreiro/EventFy/actions/runs/47101788281). O `/api/health` respondeu `{"status":"ok","version":"v1.0.0","environment":"producao","database":"ok"}`.
