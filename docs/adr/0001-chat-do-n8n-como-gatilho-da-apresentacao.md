# 0001 — Chat público do n8n como gatilho de perguntas da apresentação

- **Data:** 2026-12-03
- **Status:** aceita

## Contexto

A preparação da apresentação final exige mostrar o workflow do n8n com um gatilho em execução (Telegram, chatbot web
etc.) e responder ao vivo duas perguntas novas do professor, uma estruturada e uma não estruturada. Até aqui, perguntas
livres só chegavam ao agente 1 pela CLI `perguntar` ou por `POST /run`; o Telegram era usado apenas para alertas de erro
e o webhook `tp5-pipeline` não aceita pergunta livre. A demonstração roda na máquina do laboratório, numa rede que não
controlamos.

## Decisão

Criar o workflow novo `workflows/apresentacao_chat_perguntas.json` (id `apresChatPergunt`): Chat Trigger público em modo
hosted chat (`/webhook/perguntas-financas/chat`) → sub-workflow existente `tp5SubTarefaAg01` com
`{acao: "perguntar", pergunta, sessao_id: "chat-<sessionId>"}` no agente 1 → nó Set com `output` (resposta + fontes do
guia) ou mensagem de falha. A imagem do n8n importa e publica esse workflow na subida (`docker/n8n/iniciar.sh`).
Os workflows dos TPs não mudam.

## Alternativas consideradas

- **Bot do Telegram (Telegram Trigger):** era a preferência inicial, mas o Telegram exige um webhook HTTPS público;
  na rede do laboratório isso depende de túnel (ngrok/cloudflared) e de liberação de saída, um ponto de falha a mais
  numa demonstração ao vivo.
- **Chamar o agente direto pela CLI ou por `curl`:** não cumpre o requisito de mostrar o gatilho do n8n em execução.
- **Nó AI Agent do n8n ligado ao chat:** duplicaria a lógica que já está no agente 1 (tools SQL, RAG, memória) e
  fugiria da arquitetura dos TPs.

## Consequências

- Funciona só com `localhost`, sem túnel nem conta externa; basta abrir a URL do chat no navegador.
- O `sessionId` do chat vira `sessao_id` do agente: a conversa mantém contexto entre perguntas.
- Falhas operacionais do agente aparecem no chat como mensagem amigável; o error workflow do TP5 continua
  configurado para falhas do próprio workflow.
- O chat é público (sem autenticação): aceitável para uma instância local de demonstração, não para produção.
- O Telegram como canal de perguntas fica como evolução futura, reaproveitando o mesmo sub-workflow.
