# Release v1.0.0

## Fonte da release

A release final deve ser criada somente depois que o commit de baseline estiver
integrado à branch `main`. A identificação oficial é a tag anotada `v1.0.0`.

O commit e a tag precisam ser validados antes da implantação:

```powershell
git fetch origin main --tags
git show-ref --verify refs/remotes/origin/main
git rev-parse 'v1.0.0^{commit}'
git merge-base --is-ancestor 'v1.0.0^{commit}' origin/main
git cat-file -t v1.0.0
git show v1.0.0 --no-patch --format=fuller
```

`git cat-file -t v1.0.0` deve retornar `tag`, confirmando que a tag é anotada.

## Contrato publicado

O serviço implantado deve ser construído a partir de `v1.0.0`. Após iniciar a
API, `/api/health` deve retornar:

```json
{
  "status": "ok",
  "version": "1.0.0"
}
```

O mesmo valor deve aparecer em `/openapi.json` e em `docs/API.md`.

## Limite atual

Este repositório não contém workflow, script ou configuração de deploy. Portanto,
o provedor, o destino e o comando de implantação ainda precisam ser definidos
antes de marcar o critério de deploy como concluído. Quando definidos, o processo
deve fazer checkout exclusivamente de `v1.0.0`, nunca de `main` ou de uma branch
de desenvolvimento.
