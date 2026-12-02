# Inventário de dados pessoais e política de tratamento

> Documento de referência do EventFy para desenvolvimento, homologação e revisão de requisitos. Não substitui a validação jurídica da base legal nem uma política externa de privacidade publicada para titulares.

## 1. Objetivo e escopo

Este documento atende à EVT-32 (#52) e ao princípio da necessidade da LGPD (art. 6º, III). O inventário cobre o banco PostgreSQL, os metadados de arquivos, as sessões de autenticação e os dados usados no ciclo de vida da reserva descrito no capítulo 13 de [`docs/PROJETO.md`](./docs/PROJETO.md).

O sistema não deve receber dados pessoais sensíveis, documentos de identidade, dados financeiros, dados de cartão, dados de crianças ou informações de saúde. Se algum fluxo futuro exigir um desses dados, ele deve passar por revisão de requisitos, segurança e privacidade antes da implementação.

## 2. Classificação e inventário

| Origem / campo | Classificação e finalidade | Base legal operacional a validar | Acesso | Retenção e exclusão |
|---|---|---|---|---|
| `usuario.nome` | Pessoal cadastral; identificar a parte da contratação e exibir o titular do recurso. | Execução de contrato ou procedimentos preliminares (art. 7º, V). | Próprio titular; partes somente quando necessário ao evento, serviço ou reserva; administrador para suporte e gestão de conta. | Enquanto a conta estiver ativa e pelo período necessário à prestação; desativar logicamente (`ativo = false`) e restringir a exibição. Purga física depende de análise de vínculos e obrigação legal. |
| `usuario.email` | Pessoal cadastral e de contato; autenticar, comunicar e evitar duplicidade de conta. | Execução de contrato (art. 7º, V). | Autenticação e serviços internos; não exibir para terceiros sem necessidade. | Enquanto a conta e as obrigações relacionadas existirem; desativar logicamente e proteger contra reutilização indevida. |
| `usuario.senha_hash` | Credencial; somente prova de autenticação, nunca é dado de resposta ou exportação. | Segurança e execução de contrato (arts. 7º, V e VII). | Somente o componente de autenticação; nunca administrador, API pública ou exportação. | Enquanto a conta existir; eliminar na desativação definitiva conforme política operacional. Nunca armazenar senha em texto puro. |
| `usuario.tipo_usuario` | Perfil de autorização; separar organizador, prestador e administrador. | Execução de contrato (art. 7º, V). | Backend de autorização e telas compatíveis com o papel. | Enquanto a conta existir; exclusão lógica com a conta. |
| `evento.id_organizador`, `evento.nome`, `evento.descricao`, `evento.data_inicio`, `evento.data_fim`, `evento.local` | Dados do evento; criar, divulgar e agendar a contratação. O local pode identificar a rotina ou endereço de uma pessoa e deve ser tratado como pessoal quando aplicável. | Execução de contrato ou procedimentos preliminares (art. 7º, V). | Organizador titular; prestador somente no contexto de uma solicitação; público apenas no catálogo quando o fluxo permitir e sem dados desnecessários. | Enquanto o evento estiver ativo e enquanto houver reservas vinculadas; depois, exclusão lógica e retenção do mínimo necessário para histórico. |
| `servico.id_prestador`, `servico.nome`, `servico.categoria`, `servico.descricao`, `servico.preco`, `servico.localizacao` | Dados de oferta e vínculo profissional; publicar e contratar um serviço. São dados pessoais quando vinculados a prestador autônomo ou identificável. | Execução de contrato (art. 7º, V); legítimo interesse somente após validação e teste de balanceamento. | Prestador titular para alteração; catálogo somente com os campos necessários; administrador para moderação. | Enquanto publicado ou contratado; desativar logicamente e preservar somente o necessário para reservas e auditoria. |
| `disponibilidade_servico.data_inicio`, `data_fim`, `tipo`, `motivo`, `id_reserva` | Metadados operacionais; verificar agenda, bloqueios e disponibilidade contratada. `motivo` não deve conter dados pessoais desnecessários. | Execução de contrato (art. 7º, V). | Prestador titular e participantes da reserva conforme o intervalo contratado; não expor bloqueios internos no catálogo. | Enquanto necessário à agenda e ao histórico da contratação; desativação lógica. |
| `arquivo.nome_original`, `arquivo.url`, `arquivo.tipo_mime`, `arquivo.tamanho` | Metadados de anexo; localizar e validar mídia do serviço. O arquivo externo pode conter dado pessoal e deve ser tratado com o mesmo nível de proteção. | Execução de contrato (art. 7º, V). | Prestador titular para gestão; organizador somente quando autorizado pela contratação; acesso protegido e sem enumeração pública. | Enquanto o anexo estiver ativo ou vinculado a uma contratação; remoção lógica no banco e remoção do storage quando não houver obrigação de preservação. |
| `reserva.id_solicitante`, `reserva.id_evento`, `reserva.id_servico`, `reserva.status`, `reserva.data_inicio`, `reserva.data_fim`, `reserva.observacao`, `reserva.motivo_recusa` | Dados da contratação e comunicações entre as partes; executar e comprovar o ciclo de vida da reserva. Textos livres devem conter somente o necessário. | Execução de contrato (art. 7º, V) e exercício regular de direitos (art. 7º, VI), quando aplicável. | Organizador titular, prestador titular do serviço e administrador restrito ao suporte; negar acesso a reservas de terceiros. | Durante a contratação e pelo prazo necessário à defesa de direitos e obrigações; não apagar fisicamente registros com histórico, usando exclusão lógica quando disponível. |
| `historico_reserva.id_usuario`, estados, `data_hora`, `observacao`, `motivo` | Metadados de auditoria; provar transições e responsabilização. | Exercício regular de direitos (art. 7º, VI) e cumprimento de obrigação legal/regulatória (art. 7º, II), se aplicável. | Participantes autorizados da reserva e administrador conforme necessidade; acesso somente leitura. | Pelo prazo de auditoria e defesa de direitos; histórico é imutável e não deve ser atualizado ou apagado por operação comum. |
| `avaliacao.id_avaliador`, `nota`, `criado_em` | Pessoal vinculado à reputação do serviço; registrar uma nota após reserva finalizada. | Execução de contrato (art. 7º, V). | Organizador titular e visualização agregada no catálogo; não expor além do necessário a identidade do avaliador. | Enquanto a avaliação e a relação contratual forem necessárias; remoção lógica ou anonimização somente se compatível com o histórico. |
| `sessao_autenticacao.token_id`, `id_usuario`, `expira_em`, `revogada_em`, `criada_em` | Metadados de autenticação; manter sessão, expiração e revogação. O token é segredo técnico e não deve ser logado. | Segurança e execução de contrato (arts. 7º, V e VII). | Serviço de autenticação e sessão; nenhum cliente acessa a tabela. | Até expiração/revogação e janela operacional de auditoria; revogar imediatamente no logout e purgar conforme rotina segura. |
| IDs técnicos, `ativo`, `criado_em`, `atualizado_em` e timestamps de disponibilidade | Metadados de integridade, estado e rastreabilidade; relacionar entidades e aplicar exclusão lógica. Podem se tornar pessoais quando associados a um titular. | Execução de contrato, segurança e exercício regular de direitos, conforme a entidade relacionada. | Serviços internos; resposta externa somente quando necessário ao caso de uso. | Junto da entidade relacionada; manter o mínimo necessário para integridade e auditoria. |

### 2.1 Regras para textos livres e anexos

- `descricao`, `observacao`, `motivo`, `motivo_recusa` e `motivo` de bloqueio não são campos para documentos, senhas, dados de saúde, dados financeiros ou dados de terceiros.
- O upload deve conter somente material necessário para apresentar o serviço. O nome do arquivo e a URL também são metadados pessoais em potencial.
- Exportações futuras devem aplicar uma lista explícita de campos permitidos por finalidade; nunca exportar `senha_hash`, tokens de sessão, URLs internas ou dados de terceiros.

## 3. Acesso, minimização e segregação

1. O backend aplica autenticação e autorização por papel e titularidade. Organizador e prestador acessam somente os eventos, serviços, reservas e anexos permitidos pelo vínculo; administrador não opera reservas em nome das partes.
2. O catálogo público contém somente dados de oferta necessários à descoberta. Contatos e detalhes internos não devem ser incluídos por conveniência.
3. Respostas, logs, mensagens de erro, testes e screenshots devem usar IDs fictícios, e-mails `*.local`/`*.test` ou valores anonimizados. Segredos, senha em texto puro e tokens são proibidos.
4. O princípio da necessidade deve ser revisado quando um novo campo, endpoint, exportação ou integração for adicionado.

## 4. Homologação e dados fictícios

A homologação usa exclusivamente a seed [`db/migrations/V2__seed_demo_data.sql`](./db/migrations/V2__seed_demo_data.sql). Ela contém contas e eventos de demonstração, e-mails `@eventfy.local`, senha conhecida somente para uso local e URL `example.invalid`; não representa pessoas reais. As senhas são persistidas como hash bcrypt por `pgcrypto`.

É proibido copiar produção para desenvolvimento, homologação, testes automatizados, exemplos de API ou protótipos. Para criar cenários, usar a seed, factories e valores sintéticos. Antes de compartilhar um banco ou log, remover ou substituir identificadores, contatos, arquivos e tokens.

## 5. Exportação, remoção e solicitações de titulares

O sistema atual não oferece uma rota genérica de exportação ou remoção de conta. Até que esses fluxos sejam implementados, solicitações devem ser tratadas por procedimento controlado, com verificação de identidade, escopo, registro da decisão e revisão do responsável por privacidade.

Quando uma exportação for implementada:

- incluir somente dados do titular e metadados necessários, em formato estruturado;
- excluir dados de outros usuários, hashes de senha, tokens, segredos e dados internos sem finalidade para o titular;
- filtrar por `id_usuario` e pelos vínculos autorizados, nunca por um campo recebido sem autorização;
- registrar a operação sem registrar o conteúdo exportado.

Quando uma remoção for implementada:

- aplicar exclusão lógica onde houver histórico ou integridade referencial;
- remover ou desvincular anexos e sessões conforme a retenção definida;
- preservar somente o que for necessário para obrigação legal, auditoria ou exercício regular de direitos, com acesso restrito;
- confirmar o resultado sem revelar dados de terceiros.

## 6. Retenção, incidentes e governança

Os prazos exatos de retenção devem ser definidos pela equipe responsável pelo negócio e validados juridicamente antes de produção. Até essa definição, vale a menor retenção compatível com a finalidade, sem eliminar históricos necessários à integridade das reservas.

Qualquer suspeita de exposição, uso indevido, dado real em ambiente de homologação ou acesso fora do escopo deve ser registrada como incidente, conter a evidência sem redistribuí-la e ser encaminhada aos responsáveis pelo projeto. Alterações neste inventário devem acompanhar a migração, endpoint ou requisito que introduzir o novo tratamento.

## 7. Checklist de revisão

- [x] Dados pessoais e metadados inventariados por origem.
- [x] Finalidade, base legal operacional, acesso, retenção e exclusão descritos para cada grupo.
- [x] Seed de homologação identificada como exclusivamente fictícia.
- [x] Exportação e remoção definidas para não expor dados de terceiros.
- [x] Princípio da necessidade conferido contra os requisitos atuais.
- [ ] Prazos legais de retenção validados pelo responsável jurídico/privacidade antes da produção.
