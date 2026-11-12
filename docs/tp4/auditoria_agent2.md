# Auditoria de invariantes — Agente 2

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

Gerada em 2026-11-12 pelo subagente `auditor-de-invariantes` (`agent2/.claude/agents/`), rodando o Claude Code de dentro de `agent2/`:

```bash
cd agent2 && claude -p "Use o subagente auditor-de-invariantes para auditar este projeto contra o CLAUDE.md. Devolva exatamente a tabela que ele produzir, sem comentários seus antes ou depois." --allowedTools "Agent,Task,Read,Grep,Glob"
```

| # | Invariante | Situação | Evidência |
|---|---|---|---|
| 1 | O LLM nunca calcula | ok | Toda a aritmética está em `planner/simulacao.py:14,29,35,57,65-68`. `planner/tools.py:18,30` só repassa o resultado de `simulacao`. `prompts/planejador_v2.md:24` diz "Você nunca faz contas", e `planner/prompts.py:3` carrega esse arquivo. O passo 3 (`planejador_v2.md:11`) pede cortes que "somem pelo menos" o valor a cobrir. Isso exige uma soma implícita, mas o passo 4 manda validar com `simular_cortes`. |
| 2 | Números recalculados | ok | `planner/planejamento.py:18-21` chama `calcular_necessidade` e `simular_plano` sobre `proposta.cortes`. Economia, projeção e diferença vêm de `simulacao` (`planejamento.py:41-43`). Da proposta do LLM só entram a justificativa e o resumo (`planejamento.py:37,44`). `gasto_atual` vem do pedido (`planejamento.py:35`). |
| 3 | Rastreabilidade | ok | `planner/schema.py:116` tem `valores_citados: list[ValorCitado]`, e `schema.py:97-100` define `ValorCitado` com o campo `ferramenta`. `planejamento.py:45-57` preenche seis valores, cada um com a tool de origem. |
| 4 | Saldo conta para a meta | ok | `simulacao.py:35` calcula `max(0.0, necessaria - sobra_atual)`. Com saldo negativo, `sobra_atual` é negativa, então o valor a cobrir passa de `necessaria`. `simulacao.py:57` soma `saldo` à economia planejada. |
| 5 | `output_type` | ok | `planner/agente.py:14` usa `output_type=AgentOutputSchema(PropostaDePlano, strict_json_schema=False)`. `planejamento.py:69` lê `final_output` já tipado, sem parse manual. |
| 6 | Só Gemini | ok | `planner/config.py:30-32` lê só `GEMINI_MODELS` e exige ao menos um. `planner/runner.py:33-36` itera só `settings.gemini_models`. O `base_url` padrão é o da Google (`config.py:8`). |
| 7 | Independência | ok | O Grep por `agent1`, `8001` e `import agent` em `*.py` só achou `tests/test_hooks.py:70`. É um caminho de fixture do teste do hook, não código de produção. Os gastos entram por `PedidoPlano` em `api/main.py:29`. |
| 8a | CLAUDE.md: rotas | ok | `api/main.py:28` (`POST /run`, 202), `:34` (`GET /status/{task_id}`), `:38` (404) e `:41-43` (`/health` com `agent2-planejador`). Os estados `pending`, `done` e `error` estão em `api/tarefas.py:8`. As tarefas ficam em memória e rodam uma por vez (`tarefas.py:20-21`). |
| 8b | CLAUDE.md: tools | ok | `planner/tools.py:15` (`calcular_necessidade_da_meta`) e `:22` (`simular_cortes`). Cortes inválidos voltam como texto (`tools.py:31-32`). |
| 8c | CLAUDE.md: prompt em uso | ok | `planner/prompts.py:3` carrega `prompts/planejador_v2.md`. `planejador_v1.md` existe em `prompts/`, e `prompts/outputs/` tem os logs. |
| 8d | CLAUDE.md: corpo do `/run` | ok | `planner/schema.py:38-42` define `meta`, `mes_referencia`, `total_mes` e `gastos_por_categoria`. `TotalMes` tem `renda`, `total_gasto` e `saldo` (`schema.py:27-29`). `GastoCategoria` tem `categoria` e `valor_total` (`schema.py:34-35`). `GastoCategoria` e `TotalMes` declaram `extra="ignore"` (`schema.py:26,33`). `Meta` e `PedidoPlano` não declaram, mas o padrão do Pydantic também ignora campos extras. |
| 8e | CLAUDE.md: estrutura e comandos | ok | Todos os arquivos citados existem em `planner/`, `api/`, `prompts/` e `.claude/`. As validações de entrada estão em `schema.py:21,46-51`. O fallback entre modelos está em `runner.py:33-43`. Não verifiquei por arquivo as referências a `tests/` e a `pyyaml` na tabela de mapeamento. |
| 9 | Configuração do Claude Code | ok | `.claude/settings.json:34-55` aponta para `confirmar_llm_real.py` (PreToolUse, `Bash`) e `testes_apos_edicao.py` (PostToolUse, `Edit\|Write`). Os dois existem em `.claude/hooks/`. O primeiro devolve `"ask"` para `curl…/run` e `planejar(` (`confirmar_llm_real.py:5-8,37`). O segundo roda `.venv/bin/pytest -q -x` e sai com 2 em caso de falha (`testes_apos_edicao.py:9,39`). As regras allow/ask/deny batem com o CLAUDE.md. O skill `nova-versao-do-prompt` e o subagente `auditor-de-invariantes` existem em `.claude/`. |

Não encontrei violação nem divergência na documentação.
Não abri `.claude/agents/auditor-de-invariantes.md` nem `SKILL.md`, então não conferi `model: sonnet` e `tools: Read, Grep, Glob`. Também não conferi a existência de `../docs/tp4/auditoria_agent2.md`.

**Encaminhamento:** nenhuma violação nem divergência. A observação sobre o passo 3 do prompt ("cortes que somem pelo menos…") já é coberta pelo passo 4, que manda validar com `simular_cortes`, e por `montar_plano`, que recalcula tudo.
