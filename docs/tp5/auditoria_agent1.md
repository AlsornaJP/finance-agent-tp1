# Auditoria do agente 1 — TP5

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

> Gerada pelo subagente `auditor-de-invariantes`, com o Claude Code aberto dentro de `agent1/` (`claude -p`, só leitura), em 2026-11-22. As divergências apontadas foram corrigidas na documentação (ver `entrega/joao_jacob_PB_TP5.md`, seção 2).

O subagente `auditor-de-invariantes` auditou o projeto só lendo arquivos e não editou nada. Não encontrou nenhuma divergência alta ou média: os 6 invariantes do CLAUDE.md são respeitados no código. As 5 divergências e o grupo de omissões são todos de gravidade baixa. Abaixo está o veredito dele.

| Item verificado | Fonte (doc:linha) | Código (arquivo:linha) | Veredito | Evidência curta |
|---|---|---|---|---|
| LLM nunca calcula (prompts de produção) | CLAUDE.md "Invariantes" 1º item; AGENTS.md:17 | `agent/prompts.py:134-138,202,292,334,364-369`; `agent/database.py:191-309` | OK | O assistente e as etapas do diagnóstico proíbem calcular. Os totais, percentuais e médias saem de `database.py`. |
| Exceção declarada: `construir_variante_sem_tools` / `INSTRUCTIONS_PARTE_5` | CLAUDE.md invariante 1; AGENTS.md:40 | `agent/agents.py:74-80`; `agent/prompts.py:3-13,84`; `evaluation/avaliar_ab.py:9,38` | OK | Só `avaliar_ab.py` o usa; os fluxos e a API não. A instrução "Some os gastos" (`prompts.py:10`) está nessa exceção. |
| Rastreabilidade (`valores_citados` com `ferramenta`) | CLAUDE.md invariante 2; AGENTS.md:19; TASK.md:32 | `agent/schema.py:99-108`; `agent/prompts.py:177-181` | OK | `ValorCitado{descricao, valor, ferramenta}`. As instructions mandam preencher. |
| CSV determinístico, LLM só classifica | CLAUDE.md invariante 3; AGENTS.md:24; TASK.md:22 | `agent/database.py:105-159`; `agent/importacao.py:36-66` | OK | O LLM recebe só `id/descricao/valor` das saídas sem categoria (`database.py:164`). Faz até 2 tentativas; o resto vira "Não identificado". |
| Sem handoffs | CLAUDE.md invariante 4; AGENTS.md:26 | `agent/agents.py:26-80`; `agent/diagnostico.py:66-99` | OK | O grep de `handoffs` em `*.py` não retorna nada. O encadeamento é feito por código. |
| `output_type` em todo agente | CLAUDE.md invariante 5; AGENTS.md:22 | `agent/agents.py:31,43,52,61,70,79` | OK | Os 6 agentes usam `_saida(...)`. |
| API só adapta HTTP | CLAUDE.md invariante 6; AGENTS.md:37 | `api/main.py`; `api/fluxos.py:19-56`; `api/tarefas.py` | OK | Não há SQL nem `sqlite3` em `api/`. A única chamada a `database` é `meses_disponiveis` (`fluxos.py:30`). |
| Independência (agent2/planner/:8002) | CLAUDE.md "Fora do escopo"; AGENTS.md:53 | grep em `agent1/**/*.py` | OK | As únicas ocorrências estão em testes: `tests/test_claude_config.py:69` e `tests/test_hooks.py:78`. |
| Tabela de rotas do CLAUDE.md | CLAUDE.md "API" | `api/main.py:16-31`; `api/tarefas.py:8-15` | OK | `/run` devolve 202 `{task_id, status}`. `/status` devolve 404 com detail "Tarefa não encontrada" (`main.py:26`). `/health` devolve `{"status":"ok","agente":"agent1-financas"}`. Os estados são `pending/done/error`. |
| Tarefas em memória, uma por vez | CLAUDE.md "API"; TASK.md:14 | `api/tarefas.py:20-21,32` | OK | Usa dict em memória e `asyncio.Lock`. |
| Formato do erro `"<Exceção>: <mensagem>"` | TASK.md:13 | `api/tarefas.py:36-38` | OK | `f"{type(erro).__name__}: {erro}"`. |
| Ações do `/run` e campos | CLAUDE.md "Corpo do /run"; TASK.md:20,30,40 | `api/schemas.py:10-26` | OK | `csv` com `min_length=1`. `pergunta` com `min_length=1` e `sessao_id="api"`. `mes` com pattern `^\d{4}-(0[1-9]\|1[0-2])$`. União discriminada por `acao`. |
| Saídas do `/run` | CLAUDE.md; TASK.md:23,32,42 | `api/fluxos.py:30,35,41-46` | OK | Bate com `{log, meses_disponiveis}`, `{resposta, log}` e `{diagnostico, total_mes, gastos_por_categoria, log}`. |
| `Settings.interativo=False` na API | CLAUDE.md "Stack" | `api/fluxos.py:15-16` | OK | `replace(load_settings(), interativo=False)`. |
| Tools do assistente = `FERRAMENTAS` | CLAUDE.md "Tools do assistente"; TASK.md:31; TOOLS.md:38-45 | `agent/tools.py:104-111` | OK | As 6 tools batem com a lista, pelo nome e pela ordem. |
| Assinaturas e tipos de entrada das tools | TOOLS.md:40-45 | `agent/tools.py:34,45,56,69,80-82,94` | OK | `listar_transacoes(mes, categoria: str\|None=None)`; `buscar_conhecimento(consulta)`. |
| Aviso de mês inválido (texto literal) | TOOLS.md:35; CLAUDE.md "Tools" | `agent/tools.py:21-27`; `agent/database.py:180-183` | OK | `Mês inválido: '2024/05'. Use o formato AAAA-MM, por exemplo 2024-04. Meses disponíveis: …` As aspas simples vêm do `!r`. |
| Aviso de mês sem dados (texto literal) | TOOLS.md:36 | `agent/tools.py:30` | OK | `Não há transações para {mes}. Meses disponíveis: …`. Se não houver meses, escreve "nenhum". |
| Erro de `diagnosticar` com mês sem dados | TASK.md:45 | `agent/diagnostico.py:24-26` | OK | `ValueError: Não há transações para 2023-01. Meses disponíveis: …`. O exemplo existe em `integration/exemplos/agent1_status_error.json:5`. |
| Schemas `TotalMes`, `GastoCategoria`, `ComparacaoMensal`, `TransacaoAtipica`, `TrechoRecuperado` | TOOLS.md:17-22 | `agent/schema.py:41-78` | OK | Campos, tipos e `float\|None` batem. |
| Schema `Transacao.tipo` | TOOLS.md:21 | `agent/schema.py:26-32` | **Divergente** | O doc diz `"entrada" \| "saida"`. O código declara `tipo: str`. O `CHECK` do banco (`database.py:37`) restringe os valores. |
| `null` quando o denominador é zero; duas casas | TOOLS.md:24 | `agent/database.py:191-192`; `:305-306` | OK | `_percentual` devolve `None` se o todo for 0. `razao` usa 1 casa decimal (`:306`), o que o doc não menciona. |
| `gastos_por_categoria`: só categorias com gasto, maior primeiro | TOOLS.md:41 | `agent/database.py:203-209,249` | OK | `GROUP BY` das saídas, ordenado por `valor_total` decrescente. |
| `comparar_meses`: união das categorias | TOOLS.md:42 | `agent/database.py:259` | OK | `atual.keys() \| anterior.keys()`, ordenado alfabeticamente (o doc não cita a ordem). |
| `transacoes_atipicas`: > 10×, ≥ 2 outras, média zero ignorada | TOOLS.md:43; `agent/tools.py:70` | `agent/database.py:25-26,292-298` | OK | `FATOR_ATIPICO=10.0`, `MINIMO_COMPARACOES_ATIPICO=2`, `razao > 10`, `media == 0` ignorada. As "demais" incluem todos os meses da categoria (`:278-285`), e o doc não diz isso. |
| `listar_transacoes`: filtro opcional | TOOLS.md:44 | `agent/database.py:312-323` | OK | Ordenado por `data, id`. Categoria fora da lista levanta `ValueError "Categoria desconhecida…"`, e nenhum doc cita isso. |
| `buscar_conhecimento`: guia + memórias, exige `GOOGLE_API_KEY` | TOOLS.md:45 | `agent/tools.py:93-101`; `agent/rag.py:100-102,123-131` | OK | `ConfigError("GOOGLE_API_KEY é necessária…")`. Devolve 4 resultados por padrão (`rag.py:13`), o que o doc não cita. |
| Servidor MCP: tools expostas | CLAUDE.md "Servidor MCP"; TOOLS.md:71-77 | `mcp_server/servidor.py:37-68` | OK | As 5 tools: `meses_disponiveis`, `gasto_total_mes`, `gastos_por_categoria`, `comparar_meses`, `transacoes_atipicas`. |
| MCP: `listar_transacoes` e `buscar_conhecimento` ficam fora | CLAUDE.md; TOOLS.md:82-83 | `mcp_server/servidor.py:36-68` | OK | Nenhuma das duas está registrada. |
| MCP: schemas Pydantic | TOOLS.md:62-77 | `mcp_server/schemas.py:8-34`; `mcp_server/servidor.py:42` | OK | Os modelos, o pattern e os campos batem. Os argumentos vão em `entrada`. `gasto_total_mes` devolve `TotalMes`. |
| MCP: anotações | TOOLS.md:57 | `mcp_server/servidor.py:21` | OK | `readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False`. |
| MCP: erro de mês sem dados vira `isError` | TOOLS.md:79-80 | `mcp_server/servidor.py:31-34` | OK | `ToolError(aviso)`. Exemplo real em `integration/exemplos/agent1_mcp_stdio.json:26`. |
| MCP: banco, comando, saída 1 se não existir | TOOLS.md:53-55 | `mcp_server/servidor.py:24-25`; `mcp_server/__main__.py:6-11` | OK | `AGENT1_BANCO` ou `data/financas.db`. `Banco não encontrado: …` em stderr e `SystemExit(1)`. |
| MCP: `criar_servidor(banco)`, FastMCP, stdio, `mcp<2` | TOOLS.md:51-54 | `mcp_server/servidor.py:28-29`; `pyproject.toml:13`; `.mcp.json:3-6` | OK | `mcp>=1.19,<2`. O comando é `.venv/bin/python -m mcp_server`. |
| MCP: `cliente_exemplo.py` e registro no `.claude` | TOOLS.md:56,58 | `mcp_server/cliente_exemplo.py`; `.claude/settings.json:15,62-64` | OK | O arquivo existe. `mcp__agent1-financas` está em `allow` e `enabledMcpjsonServers` o habilita. |
| Modo somente leitura (`conectar_leitura`) | AGENTS.md:48; TOOLS.md:11,85 | `agent/database.py:82-91`; `agent/rag.py:9,53,83` | **Divergente** | As consultas numéricas usam `mode=ro` (`:90-91`) quando o banco existe. Se o banco não existir, `_conectar_consulta` cai em `conectar`, que cria o arquivo e o esquema. `rag.py` usa `conectar` (leitura e escrita) também em `buscar_conhecimento`. |
| Sanitização: sem controle, espaços colapsados, 120 caracteres | AGENTS.md:47 | `agent/database.py:67,98-102,110` | OK | Aplicada em `_validar_linha`, na importação. |
| Instructions declaram descrições como dados | AGENTS.md:47 | `agent/prompts.py:97-98,162,296,374` | OK | Aparece no classificador, no assistente, nos pontos de atenção e nas recomendações. O confronto com o guia não tem a frase (ver divergência 5). |
| Categorias fixas; outro rótulo é rejeitado | AGENTS.md:35-36; CLAUDE.md "Domínio" | `agent/schema.py:5-16,89-92` | OK | `Categoria` é `Literal`. `ClassificacaoTransacao.categoria` é validada. |
| Formato do CSV e mensagens de erro | TASK.md:21,24 | `agent/database.py:64-66,105-122,134,142` | OK | `<arquivo>, linha N: data inválida…/descrição vazia/valor inválido/tipo inválido`; `colunas obrigatórias ausentes`. Aceita `saida` e `saída` (sem acento após normalização). |
| Linhas repetidas em outro envio são ignoradas | TASK.md:22 | `agent/database.py:42,148-159` | OK | `UNIQUE(data, descricao, valor, tipo, ocorrencia)` mais `INSERT OR IGNORE`. |
| Diagnóstico: etapas, até 5 pontos, até 4 recomendações, RAG | TASK.md:41 | `agent/diagnostico.py:20,66-85`; `agent/prompts.py:274,365` | OK | A etapa 1 é Python; as etapas 2 a 4 usam LLM com RAG (2 trechos por ponto). |
| `DiagnosticoMensal` e valores de `situacao` | TASK.md:43 | `agent/schema.py:18,121-142` | OK | `prioridade: int` com `ge=1` não aparece no doc (omissão inofensiva). |
| `total_mes` e `gastos_por_categoria` vêm do Python | TASK.md:44 | `api/fluxos.py:39-45` | OK | Vêm de `levantar_mes`, não do LLM. |
| CLAUDE.md "Estrutura": pastas e arquivos | CLAUDE.md "Estrutura" | `agent/*`, `api/*`, `mcp_server/*`, `knowledge/guia_orcamento.md`, `evaluation/*`, `prompts/outputs/`, `spec/`, `samples/*`, `tests/*`, `.claude/`, `.mcp.json` | OK | Os 4 extratos citados existem. `data/` não apareceu na listagem (não versionado, não verificável aqui). |
| Samples e tests citados no mapeamento | CLAUDE.md "Mapeamento" | `tests/test_calculos.py:39,49,58`; `tests/test_extratos_extras.py:47`; `tests/test_tools_e_agentes.py:35`; `tests/test_claude_config.py:64` | OK | Todos os testes nomeados existem. |
| Hooks citados em settings existem | CLAUDE.md "Hooks"; `.claude/settings.json:38-61` | `.claude/hooks/confirmar_llm_real.py`; `.claude/hooks/testes_apos_edicao.py` | OK | Os dois existem, e o CLAUDE.md descreve ambos. |
| Hook PreToolUse: gatilhos e `ask` | CLAUDE.md "Hooks" | `confirmar_llm_real.py:5-9,35-41` | OK | Os padrões `main.py (importar\|perguntar\|diagnosticar)`, `avaliar_*` e `curl … /run` batem. Devolve `permissionDecision:"ask"`. |
| Hook PostToolUse: pytest, 40 linhas, exit 2 | CLAUDE.md "Hooks" | `testes_apos_edicao.py:9-10,24-25,36-39` | OK | `.venv/bin/pytest -q -x`, `LINHAS_DE_SAIDA=40`, retorna 2. |
| Permissões allow/ask/deny | CLAUDE.md "Permissões" | `.claude/settings.json:3-37` | **Divergente** | O allow, o ask e o deny batem. O `allow` também inclui `mcp__agent1-financas` (`:15`), que a linha do CLAUDE.md não lista. |
| Skill e subagente | CLAUDE.md "Skill"/"Subagente" | `.claude/skills/nova-tool-financeira/SKILL.md`; `.claude/agents/auditor-de-invariantes.md:3-5` | OK | `model: sonnet`, `tools: Read, Grep, Glob`. |
| Arquivos externos citados | CLAUDE.md | `../docs/tp4/auditoria_agent1.md`, `../entrega/capturas/tp4_hook_pre_agent1.json`, `../workflows/tp4_pipeline_principal.json`, `../integration/contrato_api.md`, `../integration/exemplos/agent1_mcp_stdio.json`, `../docs/tp5/revisao_prompts_agent1.md`, `../evaluation/avaliacao_final.md` | OK | Todos existem. |
| Variáveis de ambiente e provedores | CLAUDE.md "Stack" | `.env.example:1-15`; `agent/runner.py:64-77` | OK | Os nomes citados estão no `.env.example`. Com tools só entra o Gemini; sem tools entram Gemini e depois Gemma (OpenRouter e Google). |
| Regra "Escrita dos números" (R$ 3.045,95; 57,47%) | AGENTS.md:28 | `agent/prompts.py:293-295,371-373` vs `:163` | **Divergente** | O padrão brasileiro explícito existe só nas etapas 2 e 4 do diagnóstico. O assistente pede "Valores em reais, com duas casas decimais" (`:163`). |

## Divergências encontradas

1. **O modo somente leitura é mais restrito no documento do que no código** (baixa)
   - **Documento:** AGENTS.md:48 diz que as consultas abrem o SQLite em modo somente leitura. TOOLS.md:11 diz que todas as tools "só leem o banco".
   - **Código:** `agent/database.py:90-91` usa `conectar` (leitura e escrita, cria o arquivo e o esquema) quando o banco não existe. `agent/rag.py:9,53,83` usa `conectar` em `buscar_conhecimento`. No MCP o risco é coberto, porque `mcp_server/__main__.py:8-10` recusa banco inexistente.

2. **`Transacao.tipo` tem um tipo diferente do documentado** (baixa)
   - **Documento:** TOOLS.md:21 declara `"entrada" | "saida"`.
   - **Código:** `agent/schema.py:31` declara `tipo: str`. O valor só é restrito pelo `CHECK` do banco (`agent/database.py:37`).

3. **O rótulo "Pendente de classificação" não aparece em nenhum documento** (baixa)
   - **Documento:** AGENTS.md:35-36, a seção "Domínio" do CLAUDE.md e TOOLS.md:41 listam só as 9 categorias fixas.
   - **Código:** `agent/database.py:27,205,279` usa esse rótulo para saídas ainda sem categoria. Ele aparece em `gastos_por_categoria`, `comparar_meses` e `transacoes_atipicas`, já que `GastoCategoria.categoria` é `str` (`agent/schema.py:51`).

4. **O CLAUDE.md não lista `mcp__agent1-financas` no `allow`** (baixa)
   - **Documento:** a linha `allow` da tabela de permissões do CLAUDE.md não cita o servidor MCP.
   - **Código:** `.claude/settings.json:15` o permite. O TOOLS.md:56 cita isso.

5. **O padrão brasileiro de números só vale no diagnóstico** (baixa)
   - **Documento:** AGENTS.md:28 diz que os textos para o usuário usam `R$ 3.045,95` e `57,47%`.
   - **Código:** só as etapas 2 e 4 do diagnóstico definem esse formato (`agent/prompts.py:293-295,371-373`). `INSTRUCTIONS_ASSISTENTE` (`:163`) pede apenas "reais, com duas casas decimais", sem regra para percentuais. A etapa 3 (confronto com o guia) não repete a regra de formato nem a frase de que as descrições são dados (AGENTS.md:47).

6. **Comportamentos que nenhum documento descreve** (baixa; são omissões, não contradições)
   - `razao` é arredondada a 1 casa decimal (`agent/database.py:306`).
   - `listar_transacoes` levanta `ValueError` para categoria desconhecida (`agent/database.py:314-315`), e a tool não captura esse erro (`agent/tools.py:90`).
   - A média usada nas transações atípicas considera todos os meses da categoria (`agent/database.py:278-285`).
   - `buscar_conhecimento` devolve 4 resultados (`agent/rag.py:13`).
   - O arquivo `samples/extrato_1_mes.csv` existe e não está no CLAUDE.md.
