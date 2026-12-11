# 0003 — Demonstração da apresentação final por capturas nos slides

- **Data:** 2026-12-11
- **Status:** aceita

## Contexto

A apresentação final pede mostrar o gatilho do n8n em execução e responder duas perguntas, uma estruturada e uma não
estruturada. O ADR 0001 escolheu o chat público do n8n como gatilho, pensando numa demonstração ao vivo na máquina
do laboratório. A apresentação deve acontecer no computador do professor, onde não há garantia de Docker, das imagens
baixadas, das chaves de API nem de rede para o Gemini.

## Decisão

O deck mostra a demonstração com capturas de uma execução real, feita em 2026-12-11 com o sistema rodando pelo
Docker Compose (imagens do GHCR):

- a execução bem-sucedida do workflow `apresChatPergunt` no n8n, com o caminho de sucesso concluído;
- o chat do n8n com a pergunta estruturada "Quanto gastei por categoria em junho de 2024?" e a não estruturada
  "Meus gastos com alimentação estão altos? O que o guia de orçamento recomenda?".

Os valores da resposta estruturada foram conferidos com o SQLite do agente 1, e a faixa de 10% a 15% citada na não
estruturada está em `agent1/knowledge/guia_orcamento.md`. As capturas foram tiradas com Playwright (Chromium headless).
Para abrir o editor do n8n do Compose, foi criada uma conta de administrador local e descartável no volume `n8n-dados`.

O ADR 0001 continua valendo: o chat do n8n segue sendo o gatilho, e a demonstração ao vivo fica como opção caso a
máquina permita.

## Alternativas consideradas

- **Demonstração ao vivo no computador do professor:** depende de Docker, das imagens, das chaves e da rede; qualquer
  falha consome o tempo curto da apresentação.
- **Gravar um vídeo da demonstração:** funciona offline, mas é menos legível para perguntas sobre detalhes e exige
  reprodutor de vídeo.
- **Capturas feitas à mão:** possíveis, mas as automatizadas são reproduzíveis e saem no mesmo tamanho.

## Consequências

- A apresentação não depende de nada além de abrir o deck.
- As perguntas mostradas não são novas para o professor; se ele quiser outras ao vivo, é preciso subir o Compose numa
  máquina preparada.
- Uma resposta do LLM pode variar entre execuções; o deck mostra a desta data.
