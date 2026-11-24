# Docker Compose para a apresentação final — desenho

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5 · **Data:** 2026-11-24

## Intenção

O primeiro pré-requisito da apresentação final (slide 158 do curso) é "instalar e configurar o sistema agêntico
na máquina do laboratório". Essa máquina tem Docker dentro do WSL e internet, mas o aluno não tem acesso de
administrador. O objetivo é que, nela, o sistema inteiro (n8n + agente 1 + agente 2) suba com
`git clone` → preencher três arquivos `.env` → `docker compose pull` → `docker compose up`, **sem construir imagem
nenhuma na faculdade** e sem configurar nada à mão no n8n.

O critério de sucesso é este: numa máquina limpa, só com `pull` e `up`, o webhook
`tp5-pipeline` responde e `python3 tests/regressivos.py` passa nos 4 cenários.

## Metas, não-metas e anti-metas

- **Metas:** subir os três serviços com um comando; importar os workflows do TP5 e criar as credenciais
  automaticamente; persistir os bancos entre reinícios; carregar os extratos de exemplo com um comando.
- **Não-metas:** importar os workflows do TP3 e do TP4 (têm `http://local:<porta>` escrito no JSON, e um único
  apelido de rede não aponta para dois containers); CI para construir as imagens; bot do Telegram para perguntas
  (próxima etapa, com um túnel como mais um serviço); uso em produção.
- **Anti-metas:** nenhum segredo versionado nem embutido na imagem; não mudar o código dos agentes nem os
  workflows do TP3/TP4/TP5; não quebrar o ambiente de desenvolvimento atual (`n8n-dev` + uvicorn local).

## Abordagens consideradas

| | Abordagem | Troca | Decisão |
|---|---|---|---|
| A | Compose que **constrói** as imagens na máquina do laboratório | Nada é publicado, mas a faculdade precisa construir as imagens | Escolhida primeiro e trocada pela B: o aluno não quer construir imagens na faculdade |
| B | Imagens prontas no **GitHub Container Registry, públicas**, construídas e enviadas da máquina do aluno | No laboratório só há `pull`; cada correção exige construir e enviar de novo | **Escolhida pelo aluno** |
| B′ | Imagens levadas num `.tar` (`docker save`/`docker load`) | Nada é publicado, mas o arquivo tem alguns GB e precisa ser levado à mão a cada versão | Descartada |
| C | Copiar o `~/.n8n-dev` atual para a outra máquina | Leva o estado exato, mas carrega credenciais cifradas e histórico, e quebra com outra versão do n8n | Descartada |

Uma imagem única com os três serviços foi descartada: o n8n tem imagem oficial, e misturar Python dentro dela só
complicaria.

## Desenho

### Serviços (`docker-compose.yml` na raiz)

| Serviço | Imagem | Porta no host | Persistência |
|---|---|---|---|
| `agent1` | `ghcr.io/alsornajp/finance-agent1:<tag>`, construída de `agent1/Dockerfile` | 8001 | volume `agent1-dados` em `/app/data` (SQLite e CSVs recebidos) |
| `agent2` | `ghcr.io/alsornajp/finance-agent2:<tag>`, construída de `agent2/Dockerfile` | 8002 | nenhuma (não tem banco) |
| `n8n` | `ghcr.io/alsornajp/finance-n8n:<tag>`, construída de `docker/n8n/Dockerfile` sobre `docker.n8n.io/n8nio/n8n:2.43.8` (a mesma versão do `n8n-dev`), com `iniciar.sh` e os três JSON do TP5 copiados para dentro | 5678 | volume `n8n-dados` em `/home/node/.n8n`; `${HOME}/.n8n-files` montado em `/home/node/.n8n-files` (os testes regressivos leem as notificações dali) |

- Rede padrão do compose: o n8n chama `http://agent1:8001` e `http://agent2:8002`. O `environment:` do compose
  sobrescreve `AGENT1_URL`/`AGENT2_URL` do `n8n.env`, então o mesmo arquivo serve para o container de
  desenvolvimento e para o compose.
- `agent1` e `agent2` têm `healthcheck` em `/health`. O `n8n` sobe com `depends_on: condition: service_healthy`.
- `restart: unless-stopped` nos três.
- Os logs dos agentes (`prompts/outputs/`) ficam dentro do container. Não são montados no repositório, para não
  criar arquivos com dono `root` no WSL. *(Decisão minha.)*

### Imagens dos agentes (uma por agente)

- Base `python:3.12-slim`; o `uv` copiado da imagem oficial `ghcr.io/astral-sh/uv` (versão fixa).
- `uv sync --frozen --no-dev` a partir de `pyproject.toml` + `uv.lock`, na camada de dependências, antes de copiar o
  código (cache de build).
- Copia só o que o serviço usa. Agente 1: `agent/`, `api/`, `knowledge/`, `samples/`, `main.py`. Agente 2:
  `planner/`, `api/`, `prompts/`. Um `.dockerignore` por agente exclui `.venv`, `data/`, `.env`, `tests/`,
  `evaluation/` e `prompts/outputs/`.
- `CMD uvicorn api.main:app --host 0.0.0.0 --port 800X`.
- Segredos via `env_file: agent1/.env` e `agent2/.env`: os mesmos arquivos que o aluno já usa, cada agente com o
  seu.

### Provisionamento do n8n (`docker/n8n/iniciar.sh`, entrypoint do serviço)

A cada subida, antes de `n8n start`:

1. Gera em `/tmp` o JSON das duas credenciais **com os mesmos ids que os workflows referenciam**, lendo as chaves
   do ambiente:
   - `Pv2YvtuZW4RBwTI0` · "Gemini- TP4" · `googlePalmApi` ← `GEMINI_API_KEY`
   - `PeH2n4PwJyq06pyn` · "Telegram - TP5" · `telegramApi` ← `TELEGRAM_BOT_TOKEN`
2. `n8n import:credentials --input=<arquivo>` e apaga o arquivo.
3. `n8n import:workflow` dos três JSON do TP5, nesta ordem: tratamento de erros, sub-workflow, principal (copiados
   para a imagem no build, para que os workflows andem junto com a versão das imagens).
4. `n8n publish:workflow` no pipeline principal, para o webhook ficar ativo.
5. `exec n8n start`.

Reimportar a cada subida mantém o n8n igual à imagem. Como os ids são fixos, a importação sobrescreve e não
duplica. *(Decisão minha.)*

`workflows/n8n.env` ganha duas variáveis, `GEMINI_API_KEY` e `TELEGRAM_BOT_TOKEN`, com os nomes documentados no
`n8n.env.example`. O `n8n_container.sh` atual continua funcionando e ignora as duas.

### Construção e publicação (na máquina do aluno)

- O `docker-compose.yml` usa só `image:`. Um `docker-compose.build.yml` acrescenta o `build:` de cada serviço, para
  construir localmente com `docker compose -f docker-compose.yml -f docker-compose.build.yml build`.
- A tag das imagens vem de `TAG_IMAGENS`, com padrão `latest` no compose. O script de publicação envia o hash curto
  do commit **e** `latest`, para que dê para voltar a uma versão anterior. *(Decisão minha.)*
- `docker/publicar_imagens.sh` recusa rodar com a árvore suja, porque a imagem precisa corresponder a um commit.
  Ele constrói as três imagens, envia as duas tags ao GHCR e imprime o comando de `pull`.
- Pré-requisito, feito uma vez pelo aluno: `gh auth refresh -s write:packages` e
  `gh auth token | docker login ghcr.io -u AlsornaJP --password-stdin`. Depois do primeiro envio, o aluno marca
  os três pacotes como **públicos** nas configurações do GitHub, porque isso muda a visibilidade.
- As imagens não contêm segredos: os `.env` ficam de fora pelo `.dockerignore` e só entram no
  `docker compose up`, via `env_file`.

### Carga dos extratos de exemplo (`docker/carregar_exemplos.sh`)

Comando explícito, rodado uma vez depois da subida: envia `extrato_2_meses.csv` (2024-03/04), `extrato_2024_05.csv`
e `extrato_2024_06.csv` para `POST :8001/run {"acao": "importar"}` e espera cada tarefa pelo `GET /status`. Usa o LLM
real para classificar (~1–2 min). O `extrato_injecao.csv` fica de fora. Fica fora da subida automática para não
esconder uma espera de LLM dentro do `up`. *(Decisão minha.)*

### Documentação

Nova seção "Rodar com Docker Compose" no README, com o passo a passo para o laboratório: testar
`docker run --rm hello-world`; parar o `n8n-dev` e os uvicorn locais se estiverem nas mesmas portas; copiar os três
`.env`; rodar `docker compose pull` e `docker compose up -d`; rodar `docker/carregar_exemplos.sh`; abrir `http://localhost:5678`.

## Verificação

Na máquina de desenvolvimento, com o `n8n-dev` e os uvicorn locais parados: publicar as imagens; apagar as cópias
locais (`docker image rm`) e os volumes do compose, para simular a máquina limpa; e então `docker compose pull`,
`docker compose up -d`, depois
`carregar_exemplos.sh` e `tests/regressivos.py`, que devem passar nos 4 cenários; em seguida, `docker compose down`
seguido de `up`, para confirmar que os dados persistem e que a reimportação não duplica nada.

## Riscos e o que fica para quem implementar

- O formato do JSON aceito por `import:credentials` com os dados em texto puro e o nome exato do campo da
  credencial `googlePalmApi` (`apiKey` e `host`) precisam ser conferidos na versão 2.43.8, exportando a credencial
  atual com `--decrypted` (sem gravar a saída no repositório).
- `${HOME}/.n8n-files` precisa existir e ter dono uid 1000 (o usuário `node` da imagem). O script deve criar a pasta
  antes, se faltar.
- Se, no laboratório, `docker` só funcionar com `sudo`, não há como contornar sem administrador: é preciso testar
  antes do dia.
