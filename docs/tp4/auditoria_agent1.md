# Auditoria de invariantes — Agente 1

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

Gerada em 2026-11-12 pelo subagente `auditor-de-invariantes` (`agent1/.claude/agents/`), rodando o Claude Code de dentro de `agent1/`:

```bash
cd agent1 && claude -p "Use o subagente auditor-de-invariantes para auditar este projeto contra o CLAUDE.md. Devolva exatamente a tabela que ele produzir, sem comentários seus antes ou depois." --allowedTools "Agent,Task,Read,Grep,Glob"
```

| # | Invariante | Situação | Evidência |
|---|---|---|---|
| 1 | O LLM nunca calcula | **violado** (na variante TP1; os prompts de produção estão ok) | `agent/prompts.py:9-11` pede "Some os gastos por categoria", "Calcule o total gasto" e a comparação entre meses. `agent/prompts.py:61-63` diz "totais... calculados somando os valores". `agent/prompts.py:74-77` exige somas consistentes. `agent/prompts.py:49-51` traz exemplo de variação percentual. Esse texto alimenta `INSTRUCTIONS_PARTE_5` (`prompts.py:84`), usado por `construir_variante_sem_tools` (`agents.py:74-80`). Os demais prompts proíbem cálculo: `prompts.py:132-136` (assistente), `:199` (pontos), `:223` (confronto), `:253` (recomendações). Os cálculos estão em `database.py:171-289`. |
| 2 | Rastreabilidade | ok | `agent/schema.py:99-108`: `ValorCitado.ferramenta` e `RespostaFinanceira.valores_citados`. `agent/prompts.py:174-178` manda preencher `valores_citados` com a ferramenta de origem. |
| 3 | CSV determinístico | ok | `agent/database.py:85-139`: `_validar_linha`, `_ler_registros` e `importar_csv` leem e validam em Python. `agent/importacao.py:36-37` e `:48` enviam ao LLM só `id`, `descricao` e `valor` para classificar. A gravação é feita por `database.gravar_categorias` (`importacao.py:58`). |
| 4 | Sem handoffs | ok | `agent/agents.py:26-80`: nenhum `handoffs=`. O grep por `handoff` em `agent/` não retornou nada. O encadeamento é por código em `agent/importacao.py:69-72` e `api/fluxos.py:38-40`. |
| 5 | `output_type` em todo agente | ok | `agent/agents.py:31`, `:43`, `:52`, `:61`, `:70`, `:79`: os 6 agentes construídos têm `output_type=_saida(...)`. |
| 6 | API só adapta HTTP | ok | `api/fluxos.py:6-11` só importa de `agent/` e `api/fluxos.py:27-56` só encaminha pedidos. `api/main.py:12-36` só trata HTTP. O grep por `sqlite3`, `SELECT` e `INSERT` em `api/` não retornou nada. A lógica de `api/fluxos.py:19-24` é só salvar o CSV recebido. |
| 7 | Independência | ok | O grep por `planner`, `:8002` e `agent2` não achou nada em `agent/`, `api/` ou `main.py`. As ocorrências estão em `CLAUDE.md`, `.claude/settings.json` (deny) e `tests/test_hooks.py:78` (caminho de teste). |
| 8a | Rotas do CLAUDE.md × `api/main.py` | ok | `api/main.py:16` (`POST /run`, 202), `:22` (`GET /status/{task_id}`, 404 em `:26`), `:29-31` (`/health`, `{"status":"ok","agente":"agent1-financas"}`). O 422 do `/run` vem da validação do Pydantic. |
| 8b | "Tools do assistente" × `FERRAMENTAS` | ok | `agent/tools.py:100-107` tem as mesmas 6 ferramentas que o CLAUDE.md lista. |
| 8c | Ações do `/run` × `api/schemas.py` | ok | `api/schemas.py:10-26`: `importar` (`csv`), `perguntar` (`pergunta`, `sessao_id="api"`), `diagnosticar` (`mes` AAAA-MM). As chaves de retorno em `api/fluxos.py:30`, `:35` e `:41-46` batem com o CLAUDE.md. |
| 8d | Pastas de "Estrutura" | ok | Existem `agent/`, `api/`, `knowledge/`, `evaluation/`, `prompts/`, `spec/`, `samples/`, `tests/` e `.claude/`. Os arquivos de `api/` batem com o CLAUDE.md. `samples/` tem os 3 extratos citados (mais `extrato_1_mes.csv`, não citado). `data/` e `prompts/outputs/` não apareceram na listagem de arquivos (CLAUDE.md diz "não versionado" para `data/`). |
| 9 | Configuração do Claude Code | ok | `.claude/settings.json:42` e `:50` citam `confirmar_llm_real.py` e `testes_apos_edicao.py`. Os dois existem em `.claude/hooks/`. O CLAUDE.md descreve ambos, e o comportamento (ask no PreToolUse, exit 2 com 40 linhas no PostToolUse) bate com `confirmar_llm_real.py:35-42` e `testes_apos_edicao.py:36-39`. A skill e o subagente citados também existem. |

**Encaminhamento:** o item 1 aponta `INSTRUCTIONS_PARTE_5` / `construir_variante_sem_tools`, que pedem soma ao LLM. É o braço de controle "sem tools" da avaliação A/B do TP2 (`evaluation/avaliar_ab.py`, único uso), mantido de propósito para medir o erro do LLM somando, e não é usado pela API nem pelos fluxos. Não é defeito de código: era uma lacuna de documentação. O invariante do `agent1/CLAUDE.md` passou a registrar essa exceção.
