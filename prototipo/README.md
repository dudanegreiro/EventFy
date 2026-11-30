# Interface web — EventFy

As telas em HTML, CSS e JavaScript consomem a API REST do EventFy (`docs/API.md`). Autenticação, dados de serviços e eventos, regras de reserva e histórico são fornecidos pelo servidor.

## Como executar

Pré-requisitos: PostgreSQL e API configurados conforme [`docs/DATABASE.md`](../docs/DATABASE.md) e [`docs/API.md`](../docs/API.md).

1. Na raiz do repositório, inicie a API na porta 8000:

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn eventfy_api.main:app --app-dir api --env-file .env
   ```

2. Em outro terminal, sirva a interface na origem permitida pela API:

   ```powershell
   .\.venv\Scripts\python.exe -m http.server 5500 --bind 127.0.0.1 --directory prototipo
   ```

3. Abra <http://127.0.0.1:5500/>. Não abra `index.html` diretamente: a origem `file://` não permite as chamadas à API.

As contas de demonstração estão em [`docs/DATABASE.md`](../docs/DATABASE.md). Para recarregar scripts alterados, use `Ctrl+F5`.

## Fluxo principal

1. Entre como organizador; o catálogo e os detalhes dos serviços são públicos.
2. Em **Meus eventos**, cadastre eventos e gerencie nome, descrição, período e local. Reservas ativas permitem alterações descritivas, mas bloqueiam mudanças de período/local e a exclusão.
3. Pesquise e filtre o catálogo. A lista tem paginação por **Carregar mais** e as categorias são carregadas de todas as páginas da API.
4. Selecione um evento existente ou crie um novo, escolha o período e envie a solicitação.
5. Como prestador, consulte as solicitações, inicie a análise e aprove ou recuse. A recusa exige justificativa de pelo menos 10 caracteres.
6. Como organizador, confirme uma reserva aprovada em até 48 horas.

## Limites

- As regras de autorização e os dados persistentes são responsabilidade da API; os botões mostrados pela interface não substituem as verificações do servidor.
- O prestador não vê o nome do evento, pois a API só permite que o organizador liste eventos.
- Não há telas para cadastro de conta, avaliação, anexos ou administração.
