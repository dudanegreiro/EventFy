# Conferência cruzada — pacote de entrega

> **Atualização de 06/12/2026:** depois desta conferência, a tag `v1.0.0` foi recriada em `f025d20`, a aplicação foi publicada no Render e o `deploy.yml` foi executado com sucesso ([run](https://github.com/dudanegreiro/EventFy/actions/runs/47101788281)). A linha "Versão e changelog" abaixo descreve a situação de antes. A situação atual está em `docs/RELEASE.md` e na seção 8.4 de `docs/OPERACAO.md`.

Esta conferência avalia o código de `main` no commit `66cc586` (03/12/2026). A documentação deste pacote foi alinhada a essa baseline. A atualização da matriz de requisitos está no PR #151 e deve ser integrada antes deste PR.

| Evidência | Fontes comparadas | Como conferir | Resultado |
|---|---|---|---|
| Contrato da API | `api/eventfy_api/main.py`, `docs/API.md` | Compare os métodos e caminhos registrados no código e na tabela da API; o script `scripts/conferir-fatos.py` automatiza a comparação | 36 rotas no código e 36 entradas na tabela. A descrição do health check informa que ele testa a conexão com PostgreSQL e retorna `200` ou `503`. |
| Esquema e migrações | `db/migrations/`, `docs/DATABASE.md`, `docs/OPERACAO.md` | Compare os arquivos versionados com os procedimentos e a descrição do esquema | O `main` contém V1 a V8. A documentação agora inclui a tentativa de login (V7) e a permissão de evento com início igual ao fim (V8); a V6 de moderação também existe. |
| Variáveis de ambiente | `api/eventfy_api/config.py`, `.env.example`, `docs/OPERACAO.md` | Compare os nomes do exemplo com os campos de `Settings` | As seis variáveis do `.env.example` correspondem a campos de `Settings`. `DURACAO_TOKEN_MINUTOS` é opcional, tem padrão 30 e está documentada no manual de operação. |
| Testes | CI do PR #148, `tests/`, `TESTES.md` | Consulte a execução de CI da baseline e use um banco PostgreSQL descartável para reproduzir | A execução de CI do PR #148 passou com `167 passed` e uma advertência. A suíte recria o schema; não use um banco com dados necessários. |
| Requisitos e escopo | `docs/REQUISITOS.md`, `docs/MATRIZ-ESCOPO.md` | Confira os IDs, estados, evidências e totais da matriz | A matriz cobre 58 itens. Sua atualização para o commit `66cc586`, incluindo as evidências de moderação, está no PR #151, base desta entrega. |
| Instalação e operação | `README.md`, `docs/README_ENTREGA.md`, `docs/OPERACAO.md`, `docs/DATABASE.md` | Siga os comandos de instalação, migração, verificação, backup e restauração | Os passos locais apontam para os scripts e procedimentos versionados. A implantação em nuvem ainda não está no `main`; veja as pendências abaixo. |
| Arquitetura e plataforma | `ARQUITETURA.md`, `docs/PLATAFORMA-IMPLANTACAO.md`, `docs/AMBIENTES.md` | Compare as decisões e os ambientes documentados com os componentes da aplicação | A plataforma escolhida é Render e as consequências estão documentadas. A existência da decisão não significa que a aplicação já esteja publicada. |
| Dados pessoais e encerramento | `DADOS-PESSOAIS.md`, `docs/OPERACAO.md`, `docs/DATABASE.md`, scripts de backup/restauração | Confira a classificação dos backups e a sequência de encerramento seguro | O manual orienta backup restrito, restauração em banco isolado, revogação de credenciais e encerramento. A periodicidade e a retenção de backups ainda dependem de decisão da equipe e validação jurídica. |
| Versão e changelog | `CHANGELOG.md`, `api/eventfy_api/config.py`, tag remota `v1.0.0` | Compare a baseline, a versão padrão e o destino da tag | A tag remota `v1.0.0` ainda aponta para `9ce40a8`, não para esta baseline. A preparação da versão e a substituição da tag estão pendentes no PR #149; este documento não declara uma release publicada. |

## Pendências que não fazem parte desta baseline

- O procedimento repetível de implantação em nuvem foi integrado depois desta conferência, pelo [PR #126](https://github.com/dudanegreiro/EventFy/pull/126) (`docs/OPERACAO.md`, seção 8.3). A publicação depende de criar o serviço e os segredos no Render e no GitHub.
- A substituição da tag de release depende do [PR #149](https://github.com/dudanegreiro/EventFy/pull/149). Não use a tag antiga como prova de que a versão atual está publicada.
- A validação do manual por uma pessoa de fora do projeto continua pendente em `docs/OPERACAO.md`, seção 12.2.
- A periodicidade de backup e os prazos de retenção precisam de decisão da equipe e validação jurídica.

O helper [`scripts/conferir-fatos.py`](../scripts/conferir-fatos.py) permite repetir a conferência de commit, migrações, rotas, variáveis e links a partir da raiz do repositório. A aprovação independente desta documentação deve ser registrada na revisão do PR que a entrega.
