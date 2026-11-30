# Interface web — EventFy

As telas em HTML, CSS e JavaScript consomem a API REST do EventFy (`docs/API.md`). Configure PostgreSQL e API conforme [`docs/DATABASE.md`](../docs/DATABASE.md) e [`docs/API.md`](../docs/API.md).

## Como executar

Na raiz do repositório, inicie a API:

```powershell
.\.venv\Scripts\python.exe -m uvicorn eventfy_api.main:app --app-dir api --env-file .env
```

Em outro terminal, sirva a interface:

```powershell
.\.venv\Scripts\python.exe -m http.server 5500 --bind 127.0.0.1 --directory prototipo
```

Abra <http://127.0.0.1:5500/>. Não abra `index.html` diretamente: chamadas à API não funcionam na origem `file://`. As contas de demonstração estão em [`docs/DATABASE.md`](../docs/DATABASE.md).

## Fluxo principal

1. Entre como organizador; o catálogo e os detalhes dos serviços são públicos.
2. Selecione um evento existente ou crie um novo no formulário, escolha o período e envie a solicitação.
3. Como prestador, consulte as solicitações, inicie a análise e aprove ou recuse. A recusa exige justificativa de pelo menos 10 caracteres.
4. Como organizador, confirme uma reserva aprovada em até 48 horas.

## Histórico e cancelamento

- **Ver histórico** está disponível nas telas de solicitação, análise, aprovação, recusa, confirmação e cancelamento. A trilha exibe estado anterior e novo, data/hora, ator e justificativa quando aplicável.
- O organizador pode cancelar nos estados `SOLICITADA`, `EM_ANALISE`, `APROVADA` e `CONFIRMADA`, antes do início do evento.
- O prestador pode cancelar somente uma reserva `CONFIRMADA`, também antes do início do evento.
- O cancelamento exige justificativa e termina em `CANCELADA`. Recusas e cancelamentos encerram o fluxo; `CONFIRMADA` antecede a finalização do evento, que não é simulada neste protótipo.
- A política implementada segue RF14/RN09; não há decisão de equipe pendente para as permissões e condições aqui demonstradas.

## Limites da demonstração

Os dados, regras de autorização e histórico são fornecidos pelo servidor; a interface não substitui as validações da API.

Use os links da própria navegação para manter o contexto de serviço e solicitação. Abrir diretamente uma tela de estado sem os parâmetros do fluxo exibe uma mensagem de dados indisponíveis.
