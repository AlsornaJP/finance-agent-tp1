# Projeto de Bloco — Agentes de IA (TP1–TP5)

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5
**Repositório:** <https://github.com/AlsornaJP/finance-agent-tp1>
**Vídeos:** [TP2](https://youtu.be/fOuFfmOxcTg) · [TP3](https://drive.google.com/drive/folders/14TclvXp9F6-P7GyieWkeyh52sFXjNosH?usp=drive_link) · [TP4](https://drive.google.com/drive/folders/14TclvXp9F6-P7GyieWkeyh52sFXjNosH?usp=drive_link) · [TP5](https://drive.google.com/drive/folders/14TclvXp9F6-P7GyieWkeyh52sFXjNosH?usp=drive_link)
**Estado de cada entrega:** tags `tp3`, `tp4` e `tp5` (`git checkout tags/tp4`)

O projeto tem dois agentes de IA independentes para finanças pessoais, construídos com o **OpenAI Agents SDK**
e expostos como serviços REST (FastAPI):

- **Agente 1 — Finanças Pessoais** (`agent1/`, porta 8001): importa extratos bancários em CSV para um SQLite,
  classifica as transações, responde perguntas sobre os gastos (com tools, memória e RAG) e gera diagnósticos
  mensais em etapas.
- **Agente 2 — Planejador de Metas** (`agent2/`, porta 8002): recebe uma meta de poupança com prazo e os gastos
  de um mês, diz se a meta é viável, propõe cortes por categoria e projeta o acumulado mês a mês.

Os dois **não se conhecem**: não importam código um do outro, não compartilham banco e não se chamam por
HTTP. Quem encadeia os dois é o **n8n**, consumindo os endpoints de cada um.

## Princípio central: o LLM nunca calcula

Toda aritmética (leitura do CSV, somas, percentuais, variações, critério de anomalia, simulação de cortes)
é código Python determinístico, oferecido ao modelo como tools. O LLM só classifica, escolhe e redige.

- Toda saída de agente é um schema Pydantic (`output_type`), nunca texto parseado à mão.
- Todo número citado numa resposta vai em `valores_citados`, junto com a tool que o calculou.
- No agente 2, o plano final (`PlanoDeMeta`) é recalculado em código a partir dos cortes que o LLM propôs.
  Se o modelo errar, a tarefa termina em `error`; o plano nunca sai com um número errado.

A evolução que levou a essa regra está em [`evaluation/avaliacao_final.md`](evaluation/avaliacao_final.md).
No TP1, sem tools, o LLM errava totais em até R$ 1.128,00. Com tools e SQL, a precisão numérica foi 1,00 em
6 de 6 execuções.

## Arquitetura

```text
                         ┌────────────────────────── n8n (Docker) ──────────────────────────┐
                         │  POST /run → aguarda → GET /status/{id} → repete até sair de      │
                         │  pending → usa o resultado                                        │
                         └───────────────┬──────────────────────────────┬────────────────────┘
                                         │ HTTP                         │ HTTP
                         ┌───────────────▼──────────────┐ ┌─────────────▼────────────────────┐
                         │ Agente 1 — Finanças (:8001)  │ │ Agente 2 — Planejador (:8002)    │
                         │ importar · perguntar ·       │ │ planejar meta de poupança        │
                         │ diagnosticar                 │ │                                  │
                         │ SQLite · RAG · SQLiteSession │ │ simulação determinística         │
                         └───────────────┬──────────────┘ └─────────────┬────────────────────┘
                                         │                              │
                                  Gemini (Google AI Studio) · Gemma (OpenRouter, fallback)
```

O `diagnosticar` do agente 1 devolve `total_mes` e `gastos_por_categoria` já no formato aceito pelo
`POST /run` do agente 2. Assim, o n8n pode repassar esses dados sem transformá-los: diagnóstico → plano.

## Estrutura do repositório

| Pasta | Conteúdo |
|---|---|
| [`agent1/`](agent1/) | Agente de finanças pessoais (TP1–TP5): CLI, API, tools, RAG, servidor MCP ([`mcp_server/`](agent1/mcp_server/)), avaliação A/B e PRRR. Contratos: [AGENTS.md](agent1/AGENTS.md), [TASK.md](agent1/TASK.md), [TOOLS.md](agent1/TOOLS.md); guia: [CLAUDE.md](agent1/CLAUDE.md) |
| [`agent2/`](agent2/) | Planejador de metas (TP3–TP5): simulação, tools, agente e API. Contratos: [AGENTS.md](agent2/AGENTS.md), [TASK.md](agent2/TASK.md), [TOOLS.md](agent2/TOOLS.md); guia: [CLAUDE.md](agent2/CLAUDE.md) |
| [`integration/`](integration/) | [Contrato de API](integration/contrato_api.md) dos dois agentes e exemplos reais de requisição e resposta |
| [`workflows/`](workflows/) | Workflows do n8n em JSON: TP3 (só agente 1), TP4 (pipeline principal e sub-workflow) e TP5 (cópias com configuração por ambiente + error workflow), gerador do TP5 e script do container |
| [`tests/`](tests/) | [Testes regressivos](tests/testes_regressivos.md) do pipeline TP5 pelo n8n e as rodadas registradas |
| [`evaluation/`](evaluation/) | [Avaliação final](evaluation/avaliacao_final.md) do pipeline de prompts, do TP1 ao TP5 |
| [`docs/`](docs/) | Especificações, planos e entregáveis de arquitetura (diagrama do TP2 em `docs/tp2/`) |
| [`entrega/`](entrega/) | Relatórios dos TPs, roteiros dos vídeos, capturas e scripts que geram o PDF e o ZIP |

Cada agente é um projeto Python separado, com `pyproject.toml`, `uv.lock`, `.venv` e `.env` próprios.

## Pré-requisitos

- Python 3.12 e [uv](https://docs.astral.sh/uv/)
- Chave do **Google AI Studio** (modelos Gemini e embeddings). É obrigatória nos dois agentes.
- Chaves do **OpenRouter**, opcionais: só o agente 1 usa, como fallback Gemma dos agentes sem tools
- Docker, para rodar o n8n
- `curl` e `jq`, para os exemplos de linha de comando

## Configuração

```bash
cd agent1 && uv sync && cp .env.example .env    # preencha as chaves
cd ../agent2 && uv sync && cp .env.example .env
```

| Variável | Agente | Uso |
|---|---|---|
| `GOOGLE_API_KEY` | 1 e 2 | Google AI Studio |
| `GOOGLE_BASE_URL` | 1 e 2 | Endpoint compatível com OpenAI do Google (`https://generativelanguage.googleapis.com/v1beta/openai/`) |
| `GEMINI_MODELS` | 1 e 2 | Lista de modelos Gemini, em ordem de preferência, ex.: `gemini-3.5-flash-lite,gemini-3.1-flash-lite` |
| `GOOGLE_EMBEDDING_MODEL` | 1 | Embeddings do RAG (`gemini-embedding-001`) |
| `OPENAI_API_KEY`, `OPENAI_SECOND_API_KEY`, `OPENAI_THIRD_API_KEY` | 1 | Chaves do OpenRouter, usadas em rotação |
| `OPENAI_BASE_URL` | 1 | `https://openrouter.ai/api/v1` |
| `OPENAI_DEFAULT_MODEL`, `OPENAI_FALLBACK_MODEL` | 1 | Modelos Gemma de fallback |
| `OPENAI_AGENTS_DISABLE_TRACING` | 1 e 2 | `1` desativa o tracing nativo do SDK |

O Gemini vem primeiro porque os modelos Gemma deixam de chamar tools quando recebem `output_type`. Os agentes
com tools (assistente do agente 1 e planejador do agente 2) usam só Gemini. Os detalhes estão em
[`docs/tp2/problemas_resolvidos.md`](docs/tp2/problemas_resolvidos.md).

## Como subir os serviços

Em dois terminais:

```bash
cd agent1 && .venv/bin/uvicorn api.main:app --host 0.0.0.0 --port 8001
cd agent2 && .venv/bin/uvicorn api.main:app --host 0.0.0.0 --port 8002
```

Os serviços escutam em `0.0.0.0` para que o container do n8n consiga alcançá-los. Para conferir:

```bash
curl -s http://localhost:8001/health   # {"status":"ok","agente":"agent1-financas"}
curl -s http://localhost:8002/health   # {"status":"ok","agente":"agent2-planejador"}
```

## Rodar com Docker Compose (apresentação final)

Sobe os dois agentes e o n8n já provisionado (credenciais, workflows do TP5 e chat de perguntas) a partir das imagens
públicas `ghcr.io/alsornajp/finance-{agent1,agent2,n8n}`, sem instalar Python nem importar nada à mão.

1. Docker funcionando sem `sudo`: `docker run --rm hello-world`.
2. Crie a pasta das notificações **antes** do primeiro `up` (senão o Docker a cria com dono root e o n8n não grava):
   `mkdir -p ~/.n8n-files`.
3. Copie `agent1/.env`, `agent2/.env` e `workflows/n8n.env` a partir dos `.env.example` e preencha. No `n8n.env`,
   além do `N8N_ENCRYPTION_KEY`, preencha `GEMINI_API_KEY` e `TELEGRAM_BOT_TOKEN` (o n8n cria as credenciais com eles).
4. Deixe livres as portas 8001, 8002 e 5678 (pare o `n8n-dev` e os uvicorn locais).
5. Suba e carregue os extratos de exemplo (2024-03 a 2024-06; usa o LLM, leva 1 a 2 minutos):

```bash
docker compose pull
docker compose up -d
bash docker/carregar_exemplos.sh
```

6. Abra o chat de perguntas em <http://localhost:5678/webhook/perguntas-financas/chat> e o editor em
   <http://localhost:5678> (no primeiro acesso, crie a conta de dono). Para conferir o pipeline:
   `python3 tests/regressivos.py`.

Para publicar novas imagens depois de mudar código, prompts, conhecimento ou workflows (exige a árvore limpa e
`gh auth token | docker login ghcr.io -u AlsornaJP --password-stdin`): `bash docker/publicar_imagens.sh`. Para
construir localmente sem publicar: `docker compose -f docker-compose.yml -f docker-compose.build.yml up -d --build`.

## API

Os dois serviços seguem o mesmo padrão assíncrono: o `POST /run` responde na hora com um `task_id`, e quem
chamou consulta `GET /status/{task_id}` até o status sair de `pending`.

| Método | Rota | Resposta |
|---|---|---|
| `POST` | `/run` | **202** `{"task_id", "status": "pending"}`; **422** se o corpo for inválido |
| `GET` | `/status/{task_id}` | **200** `{"task_id", "status", "resultado", "erro"}`; **404** se o id não existir |
| `GET` | `/health` | **200** `{"status": "ok", "agente": "<nome>"}` |

Estados possíveis: `pending` → `done` (com `resultado`) ou `error` (com `erro` no formato
`"<TipoDoErro>: <mensagem>"`). As tarefas ficam em memória, então reiniciar o serviço apaga os ids. Cada
serviço executa uma tarefa por vez.

### Agente 1 — ações do `POST /run`

| `acao` | Campos | `resultado` |
|---|---|---|
| `importar` | `csv` (conteúdo do arquivo, colunas `data`, `descrição`, `valor`, `tipo` opcional) | `{log, meses_disponiveis}` |
| `perguntar` | `pergunta`, `sessao_id` (opcional, padrão `"api"`) | `{resposta: {resposta, valores_citados, fontes_conhecimento}, log}` |
| `diagnosticar` | `mes` (`AAAA-MM`) | `{diagnostico, total_mes, gastos_por_categoria, log}` |

```bash
# importar um extrato de exemplo
jq -Rs '{acao: "importar", csv: .}' agent1/samples/extrato_2_meses.csv \
  | curl -s -X POST http://localhost:8001/run -H 'Content-Type: application/json' --data-binary @-

# fazer uma pergunta
curl -s -X POST http://localhost:8001/run -H 'Content-Type: application/json' \
  -d '{"acao": "perguntar", "pergunta": "Quanto gastei com Alimentação em 2024-04?", "sessao_id": "demo"}'

# consultar o resultado
curl -s http://localhost:8001/status/<task_id>
```

Resposta real (resumida):

```json
{
  "status": "done",
  "resultado": {
    "resposta": {
      "resposta": "Em abril de 2024 você gastou R$ 2853,25 com Alimentação, em 3 transações.",
      "valores_citados": [
        {"descricao": "Gasto com Alimentação em 2024-04", "valor": 2853.25, "ferramenta": "gastos_por_categoria"}
      ],
      "fontes_conhecimento": []
    }
  }
}
```

### Agente 2 — `POST /run`

O corpo é um `PedidoPlano` com `meta {valor, prazo}`, `mes_referencia`, `total_mes {renda, total_gasto, saldo}`
e `gastos_por_categoria [{categoria, valor_total}]`. Campos extras são ignorados, então a saída do
`diagnosticar` serve sem transformação.

```bash
curl -s -X POST http://localhost:8002/run -H 'Content-Type: application/json' \
  --data-binary @integration/exemplos/agent2_run_request.json
```

Nesse exemplo real, a meta é R$ 1.200,00 até 2024-12, e o mês de referência tem saldo de −R$ 1.073,35. O
plano conclui que a meta é viável em 8 meses, com R$ 150,00 por mês. Para isso, os cortes cobrem
R$ 1.223,35: corte total de Lazer, Compras e Serviços/Assinaturas e redução de R$ 959,65 em Alimentação. A
diferença para a meta fica em R$ 0,00. A resposta completa está em
[`integration/exemplos/agent2_status_done_v2.json`](integration/exemplos/agent2_status_done_v2.json).

O contrato completo, com todos os campos, regras de validação e casos de erro, está em
[`integration/contrato_api.md`](integration/contrato_api.md).
[`integration/exemplos/curl_agent1.sh`](integration/exemplos/curl_agent1.sh) dispara as três ações do
agente 1.

## Workflow n8n

O workflow em [`workflows/tp3_diagnostico_agent1.json`](workflows/tp3_diagnostico_agent1.json) chama o
`diagnosticar` do agente 1 e faz polling até o resultado ficar pronto:

```text
Iniciar (manual) → POST run (diagnosticar 2024-04) → Aguardar 15 s → GET status
                        ↑                                              │
                        └──────────── Ainda pendente? ── sim ──────────┘
                                             │ não
                                             ▼
                                   Resultado do agente 1 (status, resultado, erro)
```

O n8n roda em Docker. Para que ele enxergue os agentes na máquina host, crie o container com
`--add-host=local:host-gateway` e use as URLs `http://local:8001` e `http://local:8002`. Sem essa opção, use
`http://172.17.0.1:<porta>`. Para usar o workflow, importe o JSON no n8n (*Import from File*).

No TP4, [`workflows/tp4_pipeline_principal.json`](workflows/tp4_pipeline_principal.json) orquestra os dois
agentes e usa o sub-workflow [`workflows/tp4_subworkflow_executar_tarefa.json`](workflows/tp4_subworkflow_executar_tarefa.json):

```text
Entrada {mes, meta?, csv?} ─(csv?)→ Importar (sub-workflow) ─→ Diagnosticar agente 1 ⟲ polling
                                                                     │
                     Roteamento: erro → Falha │ sem meta → Contexto │ com meta ↓
                     Diagnóstico ─────────────────────────────┐
                     Pedido do agente 2 → Planejar agente 2 ⟲ polling ─→ Merge → Contexto
                                                                                   ↓
                         Redator do relatório (Agent node + Gemini + tool consultar_agente_financas) → Relatório final
```

Importe os dois JSON no n8n (primeiro o sub-workflow, depois o principal) e crie a credencial do Gemini
(*Google Gemini(PaLM) Api*) para o nó "Gemini (modelo do redator)". Fluxo e mapeamento de campos em
[`integration/contrato_api.md`](integration/contrato_api.md).

### TP5: configuração por ambiente, error workflow e testes regressivos

Os workflows do TP5 (`workflows/tp5_*.json`) são gerados por `python3 workflows/gerar_tp5.py` a partir dos do
TP4, que não mudam. Eles leem a configuração do ambiente do container (`$env`):

```bash
cp workflows/n8n.env.example workflows/n8n.env   # preencha TELEGRAM_CHAT_ID e N8N_ENCRYPTION_KEY
bash workflows/n8n_container.sh                   # recria o n8n-dev com essas variáveis
```

Crie no n8n a credencial *Telegram API* `Telegram - TP5` (token do bot). Importe os três workflows nesta
ordem: tratamento de erros, sub-workflow, principal. O pipeline responde em `POST /webhook/tp5-pipeline`.
Falhas operacionais (agente fora do ar, tempo esgotado, erro interno) acionam o `TP5 — Tratamento de erros`,
que avisa no Telegram e grava em `~/.n8n-files/notificacoes.jsonl`. Erros do pedido (mês sem dados, meta
inválida) não notificam.

```bash
python3 tests/regressivos.py                          # 4 cenários, agentes no ar
python3 tests/regressivos.py --cenario agente2_fora   # com o agente 2 desligado
```

## Servidor MCP (agente 1)

`agent1/mcp_server/` expõe, por FastMCP (stdio), cinco consultas somente leitura do agente 1:
`meses_disponiveis`, `gasto_total_mes`, `gastos_por_categoria`, `comparar_meses` e `transacoes_atipicas`,
com entrada e saída em Pydantic. Aberto em `agent1/`, o Claude Code o carrega por `.mcp.json`. Para rodar à
mão: `cd agent1 && .venv/bin/python -m mcp_server`. Contrato em [`agent1/TOOLS.md`](agent1/TOOLS.md).

## Uso pela linha de comando (agente 1)

O agente 1 também pode ser usado sem a API:

```bash
cd agent1
.venv/bin/python main.py importar samples/extrato_2_meses.csv
.venv/bin/python main.py perguntar --sessao joao "Quanto gastei com Alimentação em abril de 2024?"
.venv/bin/python main.py diagnosticar --mes 2024-04
```

Mais exemplos, inclusive de memória entre sessões, estão no [README do agente 1](agent1/README.md#uso).

## Testes

A parte determinística e as APIs têm testes `pytest`. Nos testes da API, os fluxos de LLM são substituídos
por funções falsas (`criar_app(executar)`), então os testes não usam rede nem chaves:

```bash
cd agent1 && .venv/bin/pytest -q
cd agent2 && .venv/bin/pytest -q
```

Execuções reais de LLM ficam fora do ciclo de desenvolvimento. Um diagnóstico leva cerca de 15 s com o
Gemini, mas sob rate limit o fallback pode levar vários minutos. Cada execução real grava um log em Markdown
em `prompts/outputs/` do agente, com instructions, entrada, chamadas de tool e saída validada.

## Avaliação de prompts

| Etapa | O que foi comparado | Documento |
|---|---|---|
| TP1 | instructions livres × anatomia de 4 componentes × `output_type` | [`agent1/prompts/analise_resultados.md`](agent1/prompts/analise_resultados.md) |
| TP2 | A/B: CSV no prompt (sem tools) × classificador + SQL (com tools) | [`agent1/evaluation/resultado_ab.md`](agent1/evaluation/resultado_ab.md) |
| TP2 | ciclo PRRR do assistente (v1 → v2) | [`agent1/evaluation/prrr.md`](agent1/evaluation/prrr.md) |
| TP3 | planejador v1 → v2 (valores em reais no resumo) | [`evaluation/avaliacao_final.md`](evaluation/avaliacao_final.md) |
| TP5 | diagnóstico v1 → v2 (reais, critérios da etapa 2 e 3); planejador v2 → v3 (mês em que a meta é atingida) | [`evaluation/avaliacao_final.md`](evaluation/avaliacao_final.md) |

## Documentação das entregas

Para entender o sistema de ponta a ponta, comece por [`docs/funcionamento_passo_a_passo.md`](docs/funcionamento_passo_a_passo.md).
O resumo do que foi feito em cada TP está em [`docs/historico_por_tp.md`](docs/historico_por_tp.md).

| TP | Relatório | Outros documentos |
|---|---|---|
| TP1 | [`entrega/TP1_26E3_5_Joao_Pedro_Jacob.md`](entrega/TP1_26E3_5_Joao_Pedro_Jacob.md) | `agent1/spec/` |
| TP2 | [`entrega/joao_jacob_PB_TP2.md`](entrega/joao_jacob_PB_TP2.md) | [`docs/tp2/entregaveis.md`](docs/tp2/entregaveis.md), [`docs/tp2/problemas_resolvidos.md`](docs/tp2/problemas_resolvidos.md) |
| TP3 | [`entrega/joao_jacob_PB_TP3.md`](entrega/joao_jacob_PB_TP3.md) | [`integration/contrato_api.md`](integration/contrato_api.md), [`docs/superpowers/specs/2026-10-19-tp3-design.md`](docs/superpowers/specs/2026-10-19-tp3-design.md) |
| TP4 | [`entrega/joao_jacob_PB_TP4.md`](entrega/joao_jacob_PB_TP4.md) | [`integration/contrato_api.md`](integration/contrato_api.md) (orquestração), [`docs/superpowers/specs/2026-11-12-tp4-design.md`](docs/superpowers/specs/2026-11-12-tp4-design.md) |
| TP5 | [`entrega/joao_jacob_PB_TP5.md`](entrega/joao_jacob_PB_TP5.md) | [`tests/testes_regressivos.md`](tests/testes_regressivos.md), [`docs/tp5/`](docs/tp5/) (revisões e auditorias), [`docs/superpowers/specs/2026-11-22-tp5-design.md`](docs/superpowers/specs/2026-11-22-tp5-design.md) |

## Stack

Python 3.12 · OpenAI Agents SDK · Pydantic 2 · FastAPI · Uvicorn · SQLite · uv · pytest · n8n (Docker) ·
Gemini (Google AI Studio) · Gemma (OpenRouter)
