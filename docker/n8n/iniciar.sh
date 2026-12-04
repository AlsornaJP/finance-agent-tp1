#!/bin/sh
# Apresentação final — João Pedro Jacob · 26E3_5
# A cada subida: cria as credenciais a partir do ambiente, importa os workflows do TP5 e o chat
# de perguntas, publica os quatro e inicia o n8n. Ids fixos: reimportar sobrescreve, não duplica.
set -eu

for variavel in N8N_ENCRYPTION_KEY GEMINI_API_KEY TELEGRAM_BOT_TOKEN; do
  eval "valor=\${$variavel:-}"
  if [ -z "$valor" ]; then
    echo "[iniciar] $variavel vazia: preencha em workflows/n8n.env antes de subir o compose." >&2
    exit 1
  fi
done

CREDENCIAIS=/tmp/credenciais.json
trap 'rm -f "$CREDENCIAIS"' EXIT

echo "[iniciar] gerando credenciais Gemini e Telegram a partir do ambiente"
umask 077
node -e '
const credenciais = [
  { id: "Pv2YvtuZW4RBwTI0", name: "Gemini- TP4", type: "googlePalmApi", data: { apiKey: process.env.GEMINI_API_KEY } },
  { id: "PeH2n4PwJyq06pyn", name: "Telegram - TP5", type: "telegramApi", data: { accessToken: process.env.TELEGRAM_BOT_TOKEN } },
];
require("fs").writeFileSync(process.argv[1], JSON.stringify(credenciais));
' "$CREDENCIAIS"
n8n import:credentials --input="$CREDENCIAIS"
rm -f "$CREDENCIAIS"

for arquivo in tp5_tratamento_de_erros tp5_subworkflow_executar_tarefa tp5_pipeline_principal apresentacao_chat_perguntas; do
  echo "[iniciar] importando $arquivo"
  n8n import:workflow --input="/opt/finance/workflows/$arquivo.json"
done

# No n8n 2.x, um workflow só é executado em produção se estiver publicado, inclusive o sub-workflow
# chamado pelo pipeline e pelo chat e o error workflow.
for id in tp5TratamentoErr tp5SubTarefaAg01 tp5PipelineFin01 apresChatPergunt; do
  echo "[iniciar] publicando $id"
  n8n publish:workflow --id="$id"
done

echo "[iniciar] iniciando o n8n"
exec n8n start
