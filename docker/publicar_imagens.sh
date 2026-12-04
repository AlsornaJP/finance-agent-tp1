#!/usr/bin/env bash
# Apresentação final — João Pedro Jacob · 26E3_5
# Constrói as três imagens e publica no GHCR com a tag do commit atual e com latest.
# Exige a árvore limpa (a tag precisa corresponder ao código) e login: gh auth token | docker login ghcr.io -u AlsornaJP --password-stdin
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ -n "$(git status --porcelain)" ]]; then
  echo "Há alterações sem commit: faça o commit antes de publicar, para a tag corresponder ao código." >&2
  exit 1
fi

TAG="$(git rev-parse --short HEAD)"
REGISTRO=ghcr.io/alsornajp
COMPOSE=(docker compose -f docker-compose.yml -f docker-compose.build.yml)

echo "Construindo as imagens com a tag $TAG"
TAG_IMAGENS="$TAG" "${COMPOSE[@]}" build

for servico in agent1 agent2 n8n; do
  imagem="$REGISTRO/finance-$servico"
  docker tag "$imagem:$TAG" "$imagem:latest"
  docker push "$imagem:$TAG"
  docker push "$imagem:latest"
  echo "Publicada: https://github.com/users/AlsornaJP/packages/container/package/finance-$servico"
done

echo "Pronto. Na máquina do laboratório: docker compose pull && docker compose up -d"
