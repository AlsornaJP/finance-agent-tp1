#!/usr/bin/env bash
# TP5 — João Pedro Jacob · 26E3_5
# Recria o container n8n-dev com a configuração de workflows/n8n.env.
# Workflows e credenciais ficam em ~/.n8n-dev (bind mount) e sobrevivem à recriação,
# desde que N8N_ENCRYPTION_KEY seja a mesma usada antes.
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -f n8n.env ]]; then
  echo "Falta workflows/n8n.env: copie n8n.env.example e preencha." >&2
  exit 1
fi
if ! grep -Eq '^N8N_ENCRYPTION_KEY=.+' n8n.env; then
  echo "N8N_ENCRYPTION_KEY vazia em workflows/n8n.env: sem ela as credenciais salvas ficam ilegíveis." >&2
  exit 1
fi
docker rm -f n8n-dev >/dev/null 2>&1 || true
docker run -d --name n8n-dev \
  -p 5678:5678 \
  --add-host local:host-gateway \
  --env-file n8n.env \
  -v "$HOME/.n8n-dev:/home/node/.n8n" \
  -v "$HOME/.n8n-files:/home/node/.n8n-files" \
  docker.n8n.io/n8nio/n8n
echo "n8n-dev recriado. Variáveis do TP5:"
docker exec n8n-dev sh -c 'printenv | grep -E "^(AGENT[12]_URL|POLLING_[A-Z_]+|TELEGRAM_CHAT_ID)="'
