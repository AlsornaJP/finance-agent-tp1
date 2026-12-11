# 0002 — Vídeos do TP3, do TP4 e do TP5 no YouTube, com roteiros curtos

- **Data:** 2026-12-11
- **Status:** aceita

## Contexto

Os vídeos do TP3, do TP4 e do TP5 ficaram para a entrega final, combinados com o professor. Os relatórios e o README
apontavam para uma pasta do Google Drive, enquanto o vídeo do TP2 já estava no YouTube. A entrega final pede um vídeo
no YouTube por TP. Os roteiros originais tinham até 5 minutos, com execuções ao vivo do LLM e edições nos workflows
durante a gravação, e o tempo para gravar era curto.

## Decisão

- Gravar cada vídeo com um roteiro curto (cerca de 3 minutos, 5 cenas com "Tela" e "Fala"), mostrando execuções já
  concluídas no n8n em vez de rodar o pipeline completo ao vivo. Cada TP foi gravado com o código da tag dele
  (`tp3`, `tp4`, `tp5`).
- Publicar os três vídeos no YouTube e trocar os links da pasta do Drive pelos links de cada vídeo no README, nos
  relatórios do TP3, do TP4 e do TP5 e nos roteiros: TP3 <https://youtu.be/iV3jK6Ob0gc>, TP4
  <https://youtu.be/LBNr-_s3pUw>, TP5 <https://youtu.be/qAR9w9Nw2ws>.
- O vídeo do TP5 saiu com 5 min 52 s e foi acelerado para 1,2x (4 min 53 s), mantendo o tom da voz, para ficar
  dentro do limite de 5 minutos.

## Alternativas consideradas

- **Manter a pasta do Drive:** destoaria do TP2 e do que a entrega final pede.
- **Roteiros originais:** mais longos e dependentes do Gemini respondendo durante a gravação.
- **Cortar trechos do vídeo do TP5 em vez de acelerar:** exigiria escolher os cortes; acelerar resolveu sem perder
  nenhuma cena.
- **Gravar com o relógio do sistema na data de entrega de cada TP:** descartada, porque daria a entender que os vídeos
  foram gravados na época de cada entrega, e o relógio atrasado quebraria a licença do n8n e as conexões HTTPS.

## Consequências

- Cada TP passa a ter seu próprio link, no mesmo formato do vídeo do TP2.
- Os relatórios das tags `tp3`, `tp4` e `tp5` e os ZIPs gerados naquelas entregas continuam com o link do Drive; os
  links atualizados ficam na branch `apresentacao-final`.
- A fala do vídeo do TP5 fica um pouco mais rápida que a dos outros.
