#!/usr/bin/env bash
# Apresentação final — João Pedro Jacob · 26E3_5
# Importa os extratos de exemplo no agente 1 (2024-03 a 2024-06), pela API.
# Usa o LLM real para classificar as transações: leva de 1 a 2 minutos.
# Uso: bash docker/carregar_exemplos.sh [URL_DO_AGENTE_1]   (padrão http://localhost:8001)
set -euo pipefail

URL="${1:-http://localhost:8001}"
AMOSTRAS="$(cd "$(dirname "$0")/../agent1/samples" && pwd)"
INTERVALO_S=3
TENTATIVAS=100

for comando in curl jq; do
  if ! command -v "$comando" >/dev/null; then
    echo "Falta o comando $comando (no Ubuntu/WSL: sudo apt install $comando)." >&2
    exit 1
  fi
done

if ! curl -sf -m 5 "$URL/health" >/dev/null; then
  echo "O agente 1 não responde em $URL/health. Ele está no ar? (docker compose ps)" >&2
  exit 1
fi

importar() {
  local arquivo="$1" resposta task_id tarefa status
  resposta="$(jq -Rs '{acao: "importar", csv: .}' "$AMOSTRAS/$arquivo" \
    | curl -s -m 30 -X POST "$URL/run" -H 'Content-Type: application/json' -d @-)" || {
    echo "$arquivo: falha de conexão ao enviar" >&2; return 1; }
  task_id="$(jq -r '.task_id // empty' <<<"$resposta")"
  if [[ -z "$task_id" ]]; then
    echo "$arquivo: pedido recusado: $resposta" >&2; return 1
  fi
  for ((tentativa = 1; tentativa <= TENTATIVAS; tentativa++)); do
    sleep "$INTERVALO_S"
    tarefa="$(curl -s -m 10 "$URL/status/$task_id")" || {
      echo "$arquivo: falha de conexão ao consultar o status" >&2; return 1; }
    status="$(jq -r '.status' <<<"$tarefa")"
    case "$status" in
      done)
        echo "$arquivo: done (meses disponíveis: $(jq -r '.resultado.meses_disponiveis | join(", ")' <<<"$tarefa"))"
        return 0 ;;
      error)
        echo "$arquivo: error: $(jq -r '.erro' <<<"$tarefa")" >&2; return 1 ;;
    esac
  done
  echo "$arquivo: tempo esgotado depois de $((INTERVALO_S * TENTATIVAS)) s" >&2
  return 1
}

for arquivo in extrato_2_meses.csv extrato_2024_05.csv extrato_2024_06.csv; do
  importar "$arquivo"
done
