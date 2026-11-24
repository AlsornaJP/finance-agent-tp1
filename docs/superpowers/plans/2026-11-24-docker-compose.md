# Docker Compose para a apresentação final — plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Três imagens públicas no GHCR (agente 1, agente 2, n8n provisionado) e um `docker-compose.yml` que, na máquina
do laboratório, sobe o sistema só com `pull` + `up`.

**Architecture:** Cada agente vira uma imagem `python:3.12-slim` com `uv sync --frozen --no-dev`. A imagem do n8n parte
da oficial 2.43.8 e traz um entrypoint que, a cada subida, importa as credenciais (geradas do ambiente) e os três
workflows do TP5, publica o pipeline e inicia o n8n. O compose principal só referencia imagens; um override acrescenta
o `build:`.

**Tech Stack:** Docker, Docker Compose v5, n8n 2.43.8 (CLI `import:credentials`, `import:workflow`,
`publish:workflow`), uv 0.11.31, GHCR.

**Spec:** `docs/superpowers/specs/2026-11-24-docker-compose-design.md`

## Global Constraints

- Imagens: `ghcr.io/alsornajp/finance-agent1`, `ghcr.io/alsornajp/finance-agent2`, `ghcr.io/alsornajp/finance-n8n`; tag por `TAG_IMAGENS`, padrão `latest`.
- n8n base fixa: `docker.n8n.io/n8nio/n8n:2.43.8`. uv fixo: `ghcr.io/astral-sh/uv:0.11.31`.
- Credenciais com os ids que os workflows referenciam: `Pv2YvtuZW4RBwTI0` · `Gemini- TP4` · `googlePalmApi` · `data: {"apiKey": $GEMINI_API_KEY}`; `PeH2n4PwJyq06pyn` · `Telegram - TP5` · `telegramApi` · `data: {"accessToken": $TELEGRAM_BOT_TOKEN}` (campos conferidos por export `--decrypted` do `n8n-dev`).
- Workflows importados, nesta ordem: `tp5_tratamento_de_erros.json`, `tp5_subworkflow_executar_tarefa.json`, `tp5_pipeline_principal.json`; publicar `tp5PipelineFin01`.
- No compose, `AGENT1_URL=http://agent1:8001` e `AGENT2_URL=http://agent2:8002` em `environment:` (sobrescreve o `n8n.env`).
- Nenhum `.env` nem `data/` em imagem; segredos só via `env_file` (`agent1/.env`, `agent2/.env`, `workflows/n8n.env`).
- Não alterar `agent1/agent`, `agent1/api`, `agent2/planner`, `agent2/api` nem os JSON de `workflows/`. O `n8n-dev` e o `n8n_container.sh` continuam funcionando.
- Execução real de LLM só nas verificações finais das Tasks 3 e 4, em segundo plano.
- Arquivos novos começam com o cabeçalho de autoria usado no projeto (`TP5 — João Pedro Jacob · 26E3_5` → aqui `Apresentação final — João Pedro Jacob · 26E3_5`).

## Review Focus

- `GEMINI_API_KEY` ou `TELEGRAM_BOT_TOKEN` vazios no `n8n.env`: o `iniciar.sh` deve parar com mensagem clara citando a variável, não subir um n8n com credencial vazia (Task 2, passo 4).
- Segunda subida sobre o mesmo volume: credenciais e workflows não podem duplicar (Task 2, passo 5).
- `N8N_ENCRYPTION_KEY` vazia: as credenciais ficariam ilegíveis numa recriação; o `iniciar.sh` recusa subir (Task 2, passo 4).
- Arquivo temporário de credenciais com a chave em texto puro: precisa ser apagado mesmo se o import falhar (`trap`) (Task 2, passo 3).
- `~/.n8n-files` inexistente no primeiro `up`: o Docker cria a pasta como root e o error workflow não grava; o README manda criar antes, e o `publicar`/`carregar` não resolvem isso (Task 4, passo 2).
- `docker/carregar_exemplos.sh` com o agente 1 fora do ar ou tarefa em `error`: sai com código ≠ 0 e diz qual extrato falhou (Task 3, passo 3).

---

### Task 1: Imagens dos agentes

**Files:**
- Create: `agent1/Dockerfile`, `agent1/.dockerignore`, `agent2/Dockerfile`, `agent2/.dockerignore`

**Interfaces:**
- Produces: imagens que escutam em `0.0.0.0:8001` (agente 1) e `0.0.0.0:8002` (agente 2), `WORKDIR /app`, banco do agente 1 em `/app/data`.

- [ ] **Step 1:** Escrever os Dockerfiles: `FROM python:3.12-slim`; `COPY --from=ghcr.io/astral-sh/uv:0.11.31 /uv /bin/uv`; `ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH=/app/.venv/bin:$PATH`; copiar `pyproject.toml uv.lock` e `uv sync --frozen --no-dev --no-install-project`; depois copiar o código. Agente 1: `agent/ api/ knowledge/ samples/ main.py`. Agente 2: `planner/ api/ prompts/planejador_v3.md` (em `prompts/`). `CMD ["uvicorn","api.main:app","--host","0.0.0.0","--port","800X"]`. Rodar como usuário não root criado na imagem (uid 1000), dono de `/app`.
- [ ] **Step 2:** `.dockerignore` em cada agente: `.venv`, `data/`, `.env`, `.env.*`, `tests/`, `evaluation/`, `prompts/outputs/`, `.claude/`, `__pycache__/`, `*.md` (exceto `knowledge/*.md` e `prompts/planejador_v3.md`, com `!`).
- [ ] **Step 3:** `docker build -t finance-agent1:teste agent1 && docker build -t finance-agent2:teste agent2` → sucesso.
- [ ] **Step 4:** Verificar que não há segredos: `docker run --rm finance-agent1:teste sh -c 'ls -a /app; test ! -e /app/.env'` → código 0 e sem `.env`/`data`; idem para o agente 2.
- [ ] **Step 5:** Smoke test com as portas locais livres (parar os uvicorn locais): `docker run -d --rm --name t1 --env-file agent1/.env -p 8001:8001 finance-agent1:teste`, `curl -s localhost:8001/health` → `{"status":"ok","agente":"agent1-financas"}`; idem agente 2 na 8002 → `agent2-planejador`. Parar os containers.
- [ ] **Step 6:** Commit `Cria as imagens Docker dos dois agentes`.

### Task 2: Imagem do n8n com provisionamento

**Files:**
- Create: `docker/n8n/Dockerfile`, `docker/n8n/iniciar.sh`
- Modify: `workflows/n8n.env.example` (acrescentar `GEMINI_API_KEY=` e `TELEGRAM_BOT_TOKEN=`, com comentário de que só o compose os usa)

**Interfaces:**
- Consumes: os três JSON de `workflows/tp5_*.json` (copiados no build, contexto = raiz do repositório).
- Produces: imagem cujo entrypoint é `/iniciar.sh`; exige `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `N8N_ENCRYPTION_KEY`; workflows em `/opt/finance/workflows/`.

- [ ] **Step 1:** `docker/n8n/Dockerfile`: `FROM docker.n8n.io/n8nio/n8n:2.43.8`; `COPY workflows/tp5_*.json /opt/finance/workflows/`; `COPY docker/n8n/iniciar.sh /iniciar.sh` com `--chmod=755`; `ENTRYPOINT ["/iniciar.sh"]`; mantém `USER node`.
- [ ] **Step 2:** `iniciar.sh` (`#!/bin/sh`, `set -eu`): valida as três variáveis (Review Focus) → gera `/tmp/credenciais.json` com `node -e` e `JSON.stringify` (as chaves podem ter caracteres que quebrariam um `printf`), um array com os dois objetos `{id, name, type, data}` das Global Constraints → `n8n import:credentials --input=/tmp/credenciais.json` → `n8n import:workflow --input=<arquivo>` para cada JSON na ordem fixada → `n8n publish:workflow --id=tp5PipelineFin01` → `exec n8n start`. Cada etapa imprime uma linha `[iniciar] ...`.
- [ ] **Step 3:** `trap 'rm -f /tmp/credenciais.json' EXIT` antes de gerar o arquivo, e `rm -f` explícito logo após o import (o `exec` substitui o shell, e o trap não roda depois dele).
- [ ] **Step 4:** Build `docker build -f docker/n8n/Dockerfile -t finance-n8n:teste .`. Testar a validação: `docker run --rm -e N8N_ENCRYPTION_KEY=x -e TELEGRAM_BOT_TOKEN=y finance-n8n:teste` → sai com código ≠ 0 e a mensagem cita `GEMINI_API_KEY`; repetir sem `N8N_ENCRYPTION_KEY` → mensagem cita essa variável.
- [ ] **Step 5:** Testar o provisionamento num volume novo, com chaves falsas e o `n8n-dev` parado: `docker volume create n8n-teste`; `docker run -d --name tn -v n8n-teste:/home/node/.n8n -e N8N_ENCRYPTION_KEY=teste -e GEMINI_API_KEY=falsa -e TELEGRAM_BOT_TOKEN=falso -p 5678:5678 finance-n8n:teste`; esperar `curl localhost:5678/healthz` → ok; `docker exec tn n8n list:workflow` → os três ids, cada um uma vez; `docker exec tn n8n export:credentials --all --decrypted --output=/tmp/c.json` + leitura de `id`, `type` e chaves de `data` (não imprimir valores) → os dois ids com `apiKey`/`accessToken` e o valor `falsa`/`falso` conferido por igualdade; `curl -s -m 60 -X POST localhost:5678/webhook/tp5-pipeline -H 'Content-Type: application/json' -d '{"mes":"2024-05"}'` → resposta HTTP do n8n (não 404 "webhook not registered"). `docker restart tn` e repetir `list:workflow` e a contagem de credenciais → sem duplicatas. Remover `tn` e `n8n-teste`.
- [ ] **Step 6:** Commit `Cria a imagem do n8n que importa credenciais e workflows do TP5 na subida`.

### Task 3: Compose e carga dos extratos

**Files:**
- Create: `docker-compose.yml`, `docker-compose.build.yml`, `docker/carregar_exemplos.sh`

**Interfaces:**
- Consumes: imagens das Tasks 1 e 2.
- Produces: serviços `agent1`, `agent2`, `n8n`; volumes `agent1-dados`, `n8n-dados`; `docker/carregar_exemplos.sh [URL_AGENTE_1]` (padrão `http://localhost:8001`).

- [ ] **Step 1:** `docker-compose.yml` conforme o spec: `image: ghcr.io/alsornajp/finance-<x>:${TAG_IMAGENS:-latest}`; `env_file` de cada serviço; portas `8001`, `8002`, `5678`; `healthcheck` dos agentes com `python -c` + `urllib` em `/health` (a imagem slim não tem `curl`), intervalo de 5 s; `n8n` com `depends_on: {agent1: {condition: service_healthy}, agent2: {condition: service_healthy}}`; volumes `agent1-dados:/app/data`, `n8n-dados:/home/node/.n8n`, `${HOME}/.n8n-files:/home/node/.n8n-files`; `restart: unless-stopped`.
- [ ] **Step 2:** `docker-compose.build.yml` só com `build:` dos três (contextos `agent1`, `agent2` e `.` com `dockerfile: docker/n8n/Dockerfile`). Verificar: `docker compose -f docker-compose.yml -f docker-compose.build.yml config -q` → código 0.
- [ ] **Step 3:** `docker/carregar_exemplos.sh` (`bash`, `set -euo pipefail`): para cada um de `extrato_2_meses.csv`, `extrato_2024_05.csv`, `extrato_2024_06.csv` em `agent1/samples/`, faz `POST /run` com `jq -Rs '{acao:"importar", csv:.}'`, consulta `GET /status/{id}` a cada 3 s até 100 vezes, imprime `<arquivo>: done (<meses_disponiveis>)`; em `error`, tempo esgotado ou falha de conexão, imprime `<arquivo>: <motivo>` e sai com código 1. Checagem inicial de `jq` e `curl`, com mensagem se faltarem.
- [ ] **Step 4:** Verificação real (parar o `n8n-dev` e os uvicorn locais; agora sim o LLM roda): `docker compose -f docker-compose.yml -f docker-compose.build.yml up -d --build` → os três `healthy`/`running`; `bash docker/carregar_exemplos.sh` em segundo plano → três `done`; `python3 tests/regressivos.py` em segundo plano → 4 cenários `passou`.
- [ ] **Step 5:** Commit `Sobe os três serviços com Docker Compose e carrega os extratos de exemplo`, incluindo o registro novo em `tests/resultados/`.

### Task 4: Publicação, README e teste de máquina limpa

**Files:**
- Create: `docker/publicar_imagens.sh`
- Modify: `README.md` (nova seção "Rodar com Docker Compose (apresentação final)" depois de "Como subir os serviços"), `docs/funcionamento_passo_a_passo.md` (uma linha em "As peças" apontando para a seção)

- [ ] **Step 1:** `publicar_imagens.sh` (`bash`, `set -euo pipefail`): aborta se `git status --porcelain` não estiver vazio; `TAG=$(git rev-parse --short HEAD)`; constrói com o override, usando `TAG_IMAGENS=$TAG`; marca também `latest`; `docker push` das seis referências; imprime as URLs e `docker compose pull`.
- [ ] **Step 2:** Seção do README: pré-requisito (`docker run --rm hello-world` sem `sudo`), `mkdir -p ~/.n8n-files` **antes** do primeiro `up` (senão o Docker cria a pasta com dono root e o n8n não grava as notificações), copiar os três `.env` a partir dos `.env.example` (com as duas variáveis novas do `n8n.env`), portas livres (parar `n8n-dev`/uvicorn), `docker compose pull`, `docker compose up -d`, `bash docker/carregar_exemplos.sh`, abrir `http://localhost:5678` e criar a conta de dono no primeiro acesso, `python3 tests/regressivos.py`. Para o aluno: `bash docker/publicar_imagens.sh` e a visibilidade pública dos pacotes.
- [ ] **Step 3:** Commit `Publica as imagens no GHCR e documenta a execução com Docker Compose`; `git push -u origin apresentacao-final`. **Perguntar ao aluno antes do push.**
- [ ] **Step 4:** `bash docker/publicar_imagens.sh` → seis pushes concluídos. **Pedir ao aluno** que marque `finance-agent1`, `finance-agent2` e `finance-n8n` como públicos (github.com/AlsornaJP?tab=packages → Package settings → Change visibility).
- [ ] **Step 5:** Máquina limpa: `docker compose down -v`; `docker image rm` das imagens `ghcr.io/alsornajp/*` e `finance-*:teste`; `docker logout ghcr.io`; `docker compose pull` → baixa sem login (prova que estão públicas); `up -d`; `carregar_exemplos.sh`; `regressivos.py` → 4 `passou`. Em seguida, `docker compose down` + `up -d` (sem `-v`) e `regressivos.py` de novo, para confirmar a persistência. Depois, `gh auth token | docker login ghcr.io -u AlsornaJP --password-stdin` para restaurar o login.
- [ ] **Step 6:** Commit dos registros de `tests/resultados/`; voltar o ambiente de desenvolvimento (`docker compose down`, `docker start n8n-dev`).
