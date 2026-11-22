# CLAUDE.md — Agente 2: Planejador de Metas

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

## Responsabilidade
Dada uma meta de poupança com prazo, a renda e o saldo de um mês de referência e os gastos desse mês por categoria, diz se a meta é viável, propõe cortes mensais por categoria e projeta o acumulado mês a mês. Exposto como serviço REST (FastAPI, porta 8002). Projeto de Bloco — Agentes de IA (TP3 a TP5), OpenAI Agents SDK.

**Contratos formais deste agente:** [AGENTS.md](AGENTS.md) (papel, comportamento, restrições, segurança), [TASK.md](TASK.md) (a tarefa `planejar` com input/output) e [TOOLS.md](TOOLS.md) (contrato das duas tools). Este arquivo é o guia de desenvolvimento e não repete o que está neles.

## Invariantes (não mudar sem discutir)
- O LLM nunca calcula: toda aritmética fica em `planner/simulacao.py` e chega ao LLM pelas tools (`planner/tools.py`)
- O LLM só escolhe onde cortar e redige o resumo; os números do `PlanoDeMeta` são recalculados por `montar_plano` sobre os cortes propostos
- Todo número do plano é rastreável à tool de origem (`valores_citados`)
- A sobra atual do mês (`saldo`) conta para a meta; com saldo negativo, os cortes cobrem primeiro o déficit
- Saída do agente via `output_type` (`PropostaDePlano`), nunca string parseada manualmente
- Só modelos Gemini: o agente usa tools e `output_type` juntos, combinação que os Gemma ignoram

## Fora do escopo deste projeto
- O agente de finanças (agente 1) e a orquestração entre agentes não são assunto daqui
- Este projeto não lê banco de outro agente, não importa código dele e não o chama por HTTP: os gastos chegam no corpo do `/run`
- Só meta de poupança com prazo; outros tipos de objetivo não são suportados

## Estrutura
- `planner/schema.py` — pedido (`PedidoPlano`), resultados intermediários e saída (`PlanoDeMeta`)
- `planner/simulacao.py` — meses do plano, necessidade e simulação de cortes (determinístico)
- `planner/tools.py` — `calcular_necessidade_da_meta` e `simular_cortes`, com `ContextoPlanejamento`
- `planner/agente.py`, `planner/prompts.py` — construção do agente e instructions
- `planner/planejamento.py` — `montar_plano` (puro) e `planejar` (roda o agente e salva o log)
- `planner/runner.py`, `planner/config.py` — execução com fallback entre os modelos de `GEMINI_MODELS`
- `planner/execution_log.py`, `planner/rastreio.py` — log em Markdown e chamadas de tool
- `api/` — FastAPI: `main.py` (rotas) e `tarefas.py` (registro de tarefas)
- `prompts/` — `planejador_v3.md` em uso; `planejador_v1.md` e `planejador_v2.md` como registro (anatomia de 4 componentes); logs em `prompts/outputs/`
- `tests/` — `pytest` de schemas, simulação, plano, tools, API, hooks e configuração do Claude Code
- `.claude/` — configuração do Claude Code deste projeto (ver seção abaixo)

## Tools
- `calcular_necessidade_da_meta()` → meses disponíveis, economia mensal necessária, sobra atual, valor a cobrir com cortes
- `simular_cortes(cortes)` → economia mensal planejada, projeção mês a mês, `mes_em_que_atinge_meta` (TP5), `atinge_meta`, diferença para a meta; cortes inválidos voltam como texto para o LLM corrigir

## API
| Método | Rota | Resposta |
|---|---|---|
| `POST` | `/run` | 202 `{task_id, status: "pending"}`; 422 se o corpo for inválido |
| `GET` | `/status/{task_id}` | 200 `{task_id, status, resultado, erro}`; 404 se o id não existir |
| `GET` | `/health` | `{"status": "ok", "agente": "agent2-planejador"}` |

Estados: `pending` → `done` | `error`. Tarefas ficam em memória e executam uma por vez.

Corpo do `/run`: `PedidoPlano` em `planner/schema.py` — `meta {valor, prazo}`, `mes_referencia`, `total_mes {renda, total_gasto, saldo}`, `gastos_por_categoria [{categoria, valor_total}]`. Campos extras são ignorados, para aceitar a saída de outro serviço sem transformação. Resultado em `done`: `{plano: PlanoDeMeta, log}`. Contrato completo: `../integration/contrato_api.md`.

## Stack e ambiente
- Python 3.12 + OpenAI Agents SDK, Pydantic 2, FastAPI, Uvicorn, uv
- `.env` próprio (nunca commitado; nomes em `.env.example`): `GOOGLE_API_KEY`, `GEMINI_MODELS` (lista separada por vírgula), `GOOGLE_BASE_URL` (opcional), `OPENAI_AGENTS_DISABLE_TRACING=1`

## Comandos (sempre de dentro de `agent2/`)
- `uv sync`
- `.venv/bin/pytest -q`
- `.venv/bin/uvicorn api.main:app --host 0.0.0.0 --port 8002`

## Domínio — categorias fixas
`Alimentação`, `Transporte`, `Moradia`, `Saúde`, `Educação`, `Lazer`, `Compras`, `Serviços/Assinaturas`, `Não identificado`

Prioridade de cortes: `Lazer`, `Compras`, `Serviços/Assinaturas` → `Alimentação`, `Transporte`, `Não identificado` → `Moradia`, `Saúde`, `Educação`.

## Convenções
- Evite comentários no código; use nomes de variáveis e funções claros, em português
- Toda execução gera log em `prompts/outputs/`
- Testes com `pytest`; na API, o fluxo de LLM é substituído por função falsa via `criar_app(executar)`
- Execuções reais de LLM só uma vez por entrega e em segundo plano; nunca repetir no ciclo de desenvolvimento

## Configuração do Claude Code (`.claude/`)
Vale quando o Claude Code é aberto **de dentro de `agent2/`** (`cd agent2 && claude`). Aberto na raiz, nada disto é carregado. Os hooks são cópias próprias, não compartilhadas com o agente 1: os projetos são independentes.

**Permissões (`.claude/settings.json`)**
| Regra | Itens | Por quê |
|---|---|---|
| `allow` | `pytest`, `uv sync`, `git status/diff/log`, leitura do projeto, edição de `planner/`, `api/`, `tests/` | ciclo normal de desenvolvimento |
| `ask` | `git commit`, `git push`, `uvicorn`, `uv add`, edição de `CLAUDE.md` e de `prompts/` | o prompt em uso é contrato: muda o que o `/run` devolve (ver skill `nova-versao-do-prompt`) |
| `deny` | ler/editar `.env`, editar `uv.lock`, ler/editar `../agent1/**`, `rm -rf`, `git push --force` | segredos, lock gerado, independência entre agentes, ações irreversíveis |

**Hooks** (`.claude/hooks/`, testados em `tests/test_hooks.py`)
| Evento | Script | Gatilho | Comportamento |
|---|---|---|---|
| `PreToolUse` (`Bash`) | `confirmar_llm_real.py` | `curl … /run` ou chamada direta a `planejar(` | devolve `permissionDecision: "ask"` com o motivo (execução real de LLM fora do ciclo de desenvolvimento) |
| `PostToolUse` (`Edit\|Write`) | `testes_apos_edicao.py` | edição de um `.py` dentro de `agent2/` | roda `.venv/bin/pytest -q -x`; falha volta ao Claude (exit 2) |

**Skill** `nova-versao-do-prompt`: como criar a próxima versão do prompt (hoje a v3 está em uso; a próxima é `planejador_v4.md`) a partir de um problema observado num log; foi usada no TP5 para a v3, sem pedir conta ao LLM, trocando o arquivo em `planner/prompts.py` e registrando o ciclo em `../evaluation/avaliacao_final.md`.

**Subagente** `auditor-de-invariantes` (`model: sonnet`, `tools: Read, Grep, Glob`): confere os invariantes e este arquivo contra o código, devolvendo uma tabela com evidências. Isolado pelo mesmo motivo do agente 1: lê o pacote inteiro sem ocupar o contexto principal e não tem como alterar o que audita. Última auditoria (TP5, inclui AGENTS/TASK/TOOLS.md): `../docs/tp5/auditoria_agent2.md`; a do TP4 fica em `../docs/tp4/auditoria_agent2.md`.

## Como o n8n usa este agente (TP4)
O agente continua sem saber do n8n nem do agente 1. No workflow `TP4 — Pipeline finanças → metas`, só é acionado quando o pedido traz `meta` e o diagnóstico do agente 1 terminou `done`. O n8n monta o corpo com `meta`, `mes_referencia` (= mês do diagnóstico) e `total_mes`/`gastos_por_categoria` copiados do resultado do agente 1, chama `POST /run` e faz polling em `GET /status/{task_id}`. Um 422 ou um `error` não derruba o pipeline: o relatório sai com o diagnóstico e o motivo (rota `diagnostico_sem_plano`).

## Mapeamento de requisitos → implementação
Requisitos iniciais: `../docs/superpowers/specs/2026-10-19-tp3-design.md` (seção "Agente 2").
| Requisito | Onde está | Evidência |
|---|---|---|
| Meta com prazo: dizer se é viável, propor cortes, projetar mês a mês | `planner/planejamento.py` (`montar_plano`), `planner/simulacao.py` | `tests/test_planejamento.py`, `tests/test_simulacao.py` |
| Validações da entrada (valor > 0, prazo posterior, categorias do domínio, sem repetição) | `planner/schema.py` (`PedidoPlano`) | `tests/test_schema.py`, `tests/test_api.py::test_run_rejeita_prazo_anterior_ao_mes_de_referencia` |
| Aceitar a saída do agente 1 sem transformação | campos extras ignorados em `planner/schema.py` | `tests/test_schema.py::test_aceita_campos_extras_vindos_do_agente_1`, `tests/test_api.py::test_run_aceita_a_saida_do_agente_1_sem_transformacao`, execução 11 do n8n |
| Aritmética só em Python; sobra atual conta; déficit coberto primeiro | `planner/simulacao.py`, tools em `planner/tools.py` | `tests/test_simulacao.py::test_necessidade_desconta_a_sobra_atual` |
| Números do plano recalculados sobre os cortes do LLM | `montar_plano` | `tests/test_planejamento.py::test_montar_plano_usa_apenas_numeros_da_simulacao`, `::test_montar_plano_rejeita_proposta_invalida_do_llm` |
| Saída via `output_type` com duas tools | `planner/agente.py` | `tests/test_tools_e_agente.py::test_planejador_tem_as_duas_tools_e_saida_tipada` |
| Só Gemini, com fallback entre `GEMINI_MODELS` | `planner/config.py`, `planner/runner.py` | `tests/test_tools_e_agente.py::test_load_settings_*` |
| Prompt na anatomia de 4 componentes, versionado | `prompts/planejador_v1.md`, `prompts/planejador_v2.md`, `prompts/planejador_v3.md` | `tests/test_tools_e_agente.py::test_instructions_*` |
| API `POST /run` 202, `GET /status`, `GET /health` | `api/main.py`, `api/tarefas.py` | `tests/test_api.py`, `tests/test_api_tarefas.py` |
| Permissões, hooks, skill e subagente (TP4) | `.claude/` | `tests/test_hooks.py`, `tests/test_claude_config.py` |
| Dizer em que mês a meta é atingida (TP5, observado no log de maio) | `simular_plano` (`mes_em_que_atinge_meta`), `PlanoDeMeta`, `planejador_v3.md` | `tests/test_simulacao.py::test_mes_em_que_atinge_meta_*`, `tests/test_planejamento.py::test_montar_plano_copia_mes_em_que_atinge_meta` |
| Contratos formais do agente (TP5) | `AGENTS.md`, `TASK.md`, `TOOLS.md` | `tests/test_claude_config.py::test_contratos_do_agente_existem_e_nao_descrevem_o_agente_1` |

## Mudanças do TP4
- Nenhuma mudança em `planner/` nem em `api/`
- Novo: `.claude/` (settings, 2 hooks, skill, subagente), `tests/test_hooks.py`, `tests/test_claude_config.py`, `pyyaml` como dependência de desenvolvimento

## Mudanças do TP5
Cada mudança parte de um comportamento observado; o ciclo está em `../evaluation/avaliacao_final.md` e a revisão feita pelo Claude Code aberto nesta pasta em `../docs/tp5/revisao_prompts_agent2.md`.
- **Tool `simular_cortes`:** passou a devolver `mes_em_que_atinge_meta`, calculado em Python. No plano de R$ 6.000 até dezembro, a meta era atingida em agosto, mas o resumo só dizia "atingir e até superar a meta no prazo": nenhuma tool fornecia o mês e o LLM não pode calculá-lo. O campo também entrou no `PlanoDeMeta` e na descrição da tool
- **Prompt `planejador_v3.md`:** o resumo cita o mês em que a meta é atingida, a folga (`diferenca_para_meta`), a economia mensal a guardar e a premissa da projeção; o agente simula também quando a sobra basta
- **Novo:** `AGENTS.md`, `TASK.md`, `TOOLS.md`
