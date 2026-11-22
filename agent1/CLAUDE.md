# CLAUDE.md — Agente 1: Finanças Pessoais

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

## Responsabilidade
Importa extratos bancários em CSV para um SQLite, classifica as transações, responde perguntas sobre os gastos com tools e memória, e gera diagnósticos mensais em etapas. Exposto como serviço REST (FastAPI, porta 8001). Projeto de Bloco — Agentes de IA (TP1 a TP5), OpenAI Agents SDK.

**Contratos formais deste agente:** [AGENTS.md](AGENTS.md) (papel, comportamento, restrições, segurança), [TASK.md](TASK.md) (tarefas com input/output) e [TOOLS.md](TOOLS.md) (contrato de cada tool e do servidor MCP). Este arquivo é o guia de desenvolvimento e não repete o que está neles.

## Invariantes (não mudar sem discutir)
- O LLM nunca calcula: toda aritmética fica em `agent/database.py` e chega ao LLM por tools (`agent/tools.py`). Única exceção, deliberada: `construir_variante_sem_tools` (`INSTRUCTIONS_PARTE_5`), o braço de controle do TP1 usado só por `evaluation/avaliar_ab.py` para medir o erro do LLM somando; não usar em fluxos nem na API
- Todo número citado em resposta deve ser rastreável à tool de origem (`valores_citados`)
- Leitura de CSV é determinística (Python); o LLM só classifica as transações
- Fluxos orquestrados por código, sem handoffs entre agentes
- Saída final de agente usa `output_type` (schema Pydantic), nunca string parseada manualmente
- A API só adapta HTTP para os fluxos existentes: lógica de negócio fica em `agent/`, nunca em `api/`

## Fora do escopo deste projeto
- O planejador de metas (agente 2) e a orquestração entre agentes não são assunto daqui
- Este projeto não importa código de outro agente, não chama outro agente e não expõe seu banco a ninguém
- A integração acontece só pelo n8n, consumindo os endpoints HTTP abaixo

## Estrutura
- `agent/` — agentes (`agents.py`), runner com fallback de provedores (`runner.py`), tools, banco, RAG, logs e fluxos (`importacao.py`, `consulta.py`, `diagnostico.py`)
- `mcp_server/` — servidor MCP (FastMCP, stdio) somente leitura sobre as consultas de `agent/database.py`; registro em `.mcp.json`
- `api/` — FastAPI: `main.py` (rotas), `schemas.py` (pedidos do `/run`), `fluxos.py` (pedido → fluxo), `tarefas.py` (registro de tarefas)
- `knowledge/` — documento do RAG (guia de orçamento)
- `data/` — banco SQLite local e CSVs recebidos pela API (não versionado)
- `evaluation/` — gabarito, métricas, avaliação A/B e ciclo PRRR
- `prompts/` — instructions estruturadas (anatomia de 4 componentes) e logs de execução em `prompts/outputs/`
- `spec/` — especificação do TP1 (requisitos iniciais RF1–RF4)
- `samples/` — extratos de exemplo: `extrato_2_meses.csv` (2024-03/04, base dos testes), `extrato_2024_05.csv` (sobra, com renda extra), `extrato_2024_06.csv` (déficit por compra grande) e `extrato_injecao.csv` (linha com tentativa de prompt injection, usada nos testes de segurança)
- `.claude/` — configuração do Claude Code deste projeto (ver seção abaixo)
- `tests/` — testes `pytest` da parte determinística, da API, do servidor MCP, de segurança, dos hooks e da configuração do Claude Code

## Tools do assistente
`gasto_total_mes`, `gastos_por_categoria`, `comparar_meses`, `transacoes_atipicas`, `listar_transacoes`, `buscar_conhecimento` — todas em `agent/tools.py`, todas devolvem JSON calculado em Python. Mês sem dados ou em formato inválido volta como aviso com os meses disponíveis (`aviso_mes_sem_dados`).

**Servidor MCP `agent1-financas`:** `meses_disponiveis`, `gasto_total_mes`, `gastos_por_categoria`, `comparar_meses`, `transacoes_atipicas`, com entrada e saída em Pydantic (`mcp_server/schemas.py`). Fica de fora `listar_transacoes` (descrições individuais) e `buscar_conhecimento` (embeddings e memórias). Contrato em [TOOLS.md](TOOLS.md).

## API
| Método | Rota | Resposta |
|---|---|---|
| `POST` | `/run` | 202 `{task_id, status: "pending"}`; 422 se o corpo for inválido |
| `GET` | `/status/{task_id}` | 200 `{task_id, status, resultado, erro}`; 404 se o id não existir |
| `GET` | `/health` | `{"status": "ok", "agente": "agent1-financas"}` |

Estados: `pending` → `done` | `error`. Tarefas ficam em memória (reiniciar o serviço apaga) e executam uma por vez.

Corpo do `/run` (união discriminada por `acao`, ver `api/schemas.py`):
- `importar` — `csv` (conteúdo do arquivo) → `{log, meses_disponiveis}`
- `perguntar` — `pergunta`, `sessao_id` (padrão `"api"`) → `{resposta: RespostaFinanceira, log}`
- `diagnosticar` — `mes` (`AAAA-MM`) → `{diagnostico: DiagnosticoMensal, total_mes, gastos_por_categoria, log}`

Schemas de saída: `agent/schema.py`. Contrato completo: `../integration/contrato_api.md`.

## Stack e ambiente
- Python 3.12 + OpenAI Agents SDK, FastAPI, Uvicorn, uv
- Modelos: Gemini (Google AI Studio) é a primeira opção de todos os agentes e a única dos agentes com tools (os Gemma ignoram tools quando há `output_type`); Gemma via OpenRouter é fallback dos agentes sem tools
- Variáveis em `.env` (nunca commitado; nomes em `.env.example`): `OPENAI_API_KEY`, `OPENAI_SECOND_API_KEY`, `OPENAI_THIRD_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_DEFAULT_MODEL`, `OPENAI_FALLBACK_MODEL`, `GOOGLE_API_KEY`, `GOOGLE_EMBEDDING_MODEL`, `GEMINI_MODELS`, `OPENAI_AGENTS_DISABLE_TRACING=1`
- Na API, os fluxos recebem `Settings` com `interativo=False` (`api/fluxos.py`): o runner nunca chama `input()` para pedir a próxima chave do OpenRouter, e a tarefa vira `error`

## Comandos (sempre de dentro de `agent1/`)
- `uv sync`
- `.venv/bin/pytest -q`
- `.venv/bin/uvicorn api.main:app --host 0.0.0.0 --port 8001`
- Servidor MCP: `.venv/bin/python -m mcp_server` (o Claude Code aberto aqui o carrega por `.mcp.json`)
- CLI: `.venv/bin/python main.py importar samples/extrato_2_meses.csv`, `... perguntar --sessao <id> "<pergunta>"`, `... diagnosticar --mes 2024-04`

## Domínio — categorias fixas
`Alimentação`, `Transporte`, `Moradia`, `Saúde`, `Educação`, `Lazer`, `Compras`, `Serviços/Assinaturas`, `Não identificado`

## Convenções
- Evite comentários no código; use nomes de variáveis e funções claros, em português
- Toda execução gera log salvo em arquivo (`prompts/outputs/`), evidência para o relatório
- Testes da parte determinística e da API com `pytest`; na API, os fluxos de LLM são substituídos por funções falsas via `criar_app(executar)`
- Execuções reais de LLM não entram no ciclo de desenvolvimento: o diagnóstico leva ~15 s com o Gemini, mas sob rate limit o fallback pode levar vários minutos; rodar uma vez por entrega e em segundo plano

## Configuração do Claude Code (`.claude/`)
Vale quando o Claude Code é aberto **de dentro de `agent1/`** (no terminal do Antigravity: `cd agent1 && claude`). Aberto na raiz do repositório, nada disto é carregado.

**Permissões (`.claude/settings.json`)**
| Regra | Itens | Por quê |
|---|---|---|
| `allow` | `pytest`, `uv sync`, `git status/diff/log`, leitura do projeto, edição de `agent/`, `api/`, `tests/`, `prompts/`; tools do servidor MCP `agent1-financas` (`mcp__agent1-financas`) | o ciclo normal de desenvolvimento não deve pedir confirmação |
| `ask` | `git commit`, `git push`, `uvicorn`, `uv add`, edição de `CLAUDE.md`, `knowledge/`, `evaluation/` | mudam contrato, base do RAG, avaliação registrada ou o que sai do repositório |
| `deny` | ler/editar `.env`, ler/editar `data/`, editar `uv.lock`, ler/editar `../agent2/**`, `rm -rf`, `git push --force` | segredos, banco com dados pessoais, lock gerado pelo `uv`, independência entre agentes, ações irreversíveis |

**Hooks** (scripts Python em `.claude/hooks/`, testados em `tests/test_hooks.py`)
| Evento | Script | Gatilho | Comportamento |
|---|---|---|---|
| `PreToolUse` (`Bash`) | `confirmar_llm_real.py` | comando com `main.py importar/perguntar/diagnosticar`, `evaluation/avaliar_*` ou `curl … /run` | devolve `permissionDecision: "ask"` com o motivo (invariante "execução real de LLM fora do ciclo de desenvolvimento"); qualquer outro comando passa em silêncio |
| `PostToolUse` (`Edit\|Write`) | `testes_apos_edicao.py` | edição de um `.py` dentro de `agent1/` | roda `.venv/bin/pytest -q -x`; se falhar, devolve as últimas 40 linhas ao Claude (exit 2) para ele corrigir antes de seguir |

Verificação real: `../entrega/capturas/tp4_hook_pre_agent1.json` (o `claude -p` tentou rodar `main.py diagnosticar` e o hook barrou).

**Skill** `nova-tool-financeira` (`.claude/skills/`): passo a passo para acrescentar uma tool mantendo os invariantes (cálculo em `database.py` com teste antes, `@function_tool` com aviso de mês sem dados, registro em `FERRAMENTAS`, instructions, CLAUDE.md).

**Subagente** `auditor-de-invariantes` (`.claude/agents/`, `model: sonnet`, `tools: Read, Grep, Glob`): audita código × invariantes × este arquivo e devolve só uma tabela com evidências. Fica isolado porque lê quase o projeto inteiro (o contexto principal recebe só o veredito) e, sem ferramentas de escrita nem `Bash`, não corrige o que audita nem dispara o LLM. Resultado da última auditoria (TP5, inclui AGENTS/TASK/TOOLS.md): `../docs/tp5/auditoria_agent1.md`; a do TP4 fica em `../docs/tp4/auditoria_agent1.md`.

## Como o n8n usa este agente (TP4)
O agente continua sem saber do n8n nem do agente 2. No workflow `TP4 — Pipeline finanças → metas` (`../workflows/tp4_pipeline_principal.json`):
- `importar` — pelo sub-workflow `TP4 — Executar tarefa em agente`, quando o pedido traz `csv`
- `diagnosticar` — HTTP `POST /run` + polling em `GET /status/{task_id}` a cada 5 s (até 120 vezes); `total_mes` e `gastos_por_categoria` do resultado viram, sem transformação, o corpo do agente 2
- `perguntar` — tool `consultar_agente_financas` do Agent node redator, também pelo sub-workflow

## Mapeamento de requisitos → implementação
| Requisito (origem) | Onde está | Evidência |
|---|---|---|
| RF1 — classificar cada transação numa categoria fixa (TP1) | `agent/importacao.py` (`classificar_pendentes`, saída `output_type`), categorias em `agent/schema.py` | `tests/test_importacao_fluxo.py`, `tests/test_schema.py`, `evaluation/metricas.py` |
| RF2 — total gasto por categoria (TP1) | `database.gastos_por_categoria`, tool `gastos_por_categoria`; desde o TP2 calculado em Python, não pelo LLM | `tests/test_calculos.py::test_gastos_por_categoria`, `tests/test_extratos_extras.py` |
| RF3 — transações anômalas (TP1) | `database.transacoes_atipicas`, tool `transacoes_atipicas` | `tests/test_calculos.py::test_transacoes_atipicas`, `tests/test_extratos_extras.py::test_junho_sinaliza_compra_atipica` |
| RF4 — comparar com o mês anterior (TP1) | `database.comparar_meses`, tool `comparar_meses`, `agent/diagnostico.py` | `tests/test_calculos.py::test_comparar_meses`, `tests/test_diagnostico.py` |
| Saída estruturada via `output_type` (TP1 §1.6) | todos os agentes em `agent/agents.py` | `tests/test_tools_e_agentes.py::test_agentes_combinam_tools_e_output_type` |
| CSV como texto bruto ao LLM (TP1 §1.6) | **substituído** no TP2: leitura determinística em `database.importar_csv`; o LLM só classifica (o RF2 falhava com o LLM somando) | `spec/TP1_spec_partes_1_2.md` (nota pós-implementação), `tests/test_importacao_csv.py` |
| Modelo via OpenRouter (TP1 §1.6) | **ampliado**: Gemini primeiro, Gemma/OpenRouter como fallback dos agentes sem tools (`agent/runner.py`) | `tests/test_runner.py`, `tests/test_config.py` |
| Tools, memória e números rastreáveis (TP2) | `agent/tools.py`, `agent/consulta.py`, `valores_citados` em `RespostaFinanceira` | `tests/test_tools_e_agentes.py`, `tests/test_logs_e_rastreio.py`, `evaluation/prrr.md` |
| API `POST /run` 202, `GET /status`, `GET /health`, erro vira `error` (TP3) | `api/main.py`, `api/tarefas.py` | `tests/test_api.py`, `tests/test_api_tarefas.py` |
| Integração só por HTTP, sem conhecer o agente 2 (TP3/TP4) | `api/` + workflows em `../workflows/` | `tests/test_claude_config.py` (deny `../agent2/**`), auditoria do subagente |
| Permissões, hooks, skill e subagente (TP4) | `.claude/` | `tests/test_hooks.py`, `tests/test_claude_config.py`, `../entrega/capturas/tp4_hook_pre_agent1.json` |
| Servidor MCP com `@mcp.tool()` e schemas Pydantic (TP5) | `mcp_server/` | `tests/test_mcp_server.py`, `../integration/exemplos/agent1_mcp_stdio.json` |
| Mitigar prompt injection e acesso indevido (TP5) | `database.sanitizar_descricao`, `database.conectar_leitura`, instructions do classificador e do assistente | `tests/test_seguranca.py`, `tests/test_mcp_server.py` |
| Contratos formais do agente (TP5) | `AGENTS.md`, `TASK.md`, `TOOLS.md` | `tests/test_claude_config.py::test_contratos_do_agente_existem_e_nao_descrevem_o_agente_2` |

## Mudanças do TP4
- Nenhuma mudança em `agent/` nem em `api/`: o agente já expunha o necessário para a orquestração
- Novo: `.claude/` (settings, 2 hooks, skill, subagente), `tests/test_hooks.py`, `tests/test_claude_config.py`, `pyyaml` como dependência de desenvolvimento
- Novo: extratos de maio e junho de 2024 em `samples/`, três descrições a mais em `evaluation/gabarito_categorias.csv` e `tests/test_extratos_extras.py`

## Mudanças do TP5
Cada mudança parte de um comportamento observado; o ciclo completo está em `../evaluation/avaliacao_final.md` e a revisão feita pelo Claude Code aberto nesta pasta em `../docs/tp5/revisao_prompts_agent1.md`.
- **Prompts v2 das etapas 2–4 do diagnóstico** (`agent/prompts.py`; as v1 ficam como `*_V1`): o resumo de maio saía com `R$ 3045.95` e `57.47%`; a v2 pede reais no padrão brasileiro, define "grande peso na renda" (30% ou mais), considera só aumentos acima de 30%, não marca "sem referência" quando cita trecho do guia e pede justificativas com os números da avaliação. Métricas novas: `numeros_em_formato_de_codigo` e `numeros_em_reais` (`evaluation/metricas.py`)
- **Tool com mês inválido** (`aviso_mes_sem_dados`): antes levantava o erro de formato sem os meses disponíveis (pendência do TP2); agora devolve os dois
- **Segurança:** descrições sanitizadas na importação; descrições declaradas como dados nas instructions; consultas em modo somente leitura
- **Novo:** servidor MCP (`mcp_server/`, `.mcp.json`, `mcp>=1.19,<2`), `AGENTS.md`, `TASK.md`, `TOOLS.md`, `tests/test_mcp_server.py`, `tests/test_seguranca.py`
