# Auditoria do agente 2 — TP5

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

> Gerada pelo subagente `auditor-de-invariantes`, com o Claude Code aberto dentro de `agent2/` (`claude -p`, só leitura), em 2026-11-22. As divergências apontadas foram corrigidas na documentação (ver `entrega/joao_jacob_PB_TP5.md`, seção 2).

Abaixo está o veredito do `auditor-de-invariantes`, como ele devolveu. Ele não encontrou nenhuma violação de invariante e nenhuma divergência de gravidade média ou alta. Encontrou 5 divergências de gravidade baixa. Nada foi editado.

| Item verificado | Veredito | Evidência |
|---|---|---|
| Inv. 1: o LLM nunca calcula; a aritmética fica só em `simulacao.py` | OK (com ressalva, ver divergência 4) | `planner/simulacao.py:14-16,29-35,57-70`; as tools só repassam o resultado (`planner/tools.py:18,32`); `planner/prompts.py:3` carrega a v3, que proíbe contas em `prompts/planejador_v3.md:30,70-71` |
| Inv. 2: `montar_plano` recalcula tudo sobre os cortes | OK | `planner/planejamento.py:18-21`; os números vêm de `necessidade` e `simulacao` (`:27-31,41-44`); da proposta só vêm justificativa, resumo e cortes (`:20,39,45`) |
| Inv. 3: `valores_citados` com a tool de origem | OK | `planner/schema.py:98-101,118`; `planner/planejamento.py:46-58` |
| Inv. 4: com saldo negativo, o déficit entra no valor a cobrir | OK | `planner/simulacao.py:35` (`max(0.0, necessaria - sobra_atual)`); `tests/test_simulacao.py:19-20` |
| Inv. 5: saída via `output_type` `PropostaDePlano` | OK | `planner/agente.py:14`; o teste em `tests/test_tools_e_agente.py:11` só checa `is not None` |
| Inv. 6: só Gemini | OK | `planner/runner.py:33`, `planner/config.py:8,30-32,36`; não há checagem do prefixo "gemini" |
| Inv. 7: independência do agente 1 | OK | nenhuma referência ao agente 1 em `planner/`, `api/` ou `.claude/hooks/`; os gastos entram por `PedidoPlano` (`api/main.py:29`) |
| CLAUDE.md: rotas da API | OK | `CLAUDE.md:43-45` × `api/main.py:28,34,38,41-43` |
| CLAUDE.md: estados e fila de tarefas | OK | `CLAUDE.md:47` × `api/tarefas.py:8,20,21,32` |
| CLAUDE.md: tools e `ContextoPlanejamento` | OK | `CLAUDE.md:26,37-38` × `planner/tools.py:10,15,22,37` |
| CLAUDE.md: prompt em uso | OK | `CLAUDE.md:32` × `planner/prompts.py:3` |
| CLAUDE.md: corpo do `/run` e campos extras | OK | `CLAUDE.md:49` × `planner/schema.py:20-42,26,33` |
| CLAUDE.md: estrutura, `.env.example`, `pyyaml` | OK | os arquivos existem; `pyproject.toml:18` |
| CLAUDE.md: testes citados existem | OK | `tests/test_simulacao.py:13,61,68,72`; `tests/test_planejamento.py:16,28,46`; `tests/test_schema.py:28`; `tests/test_api.py:41,47`; `tests/test_tools_e_agente.py:8,15,20-36,43-64`; `tests/test_claude_config.py:55` |
| CLAUDE.md: permissões | OK | `CLAUDE.md:77-79` × `.claude/settings.json:4-31` |
| CLAUDE.md: hooks | OK | `settings.json:40,51`; `confirmar_llm_real.py:5-8,34-38`; `testes_apos_edicao.py:9,39` |
| CLAUDE.md: subagente | OK | `CLAUDE.md:89` × `.claude/agents/auditor-de-invariantes.md:4-5` |
| CLAUDE.md:89: "Última auditoria" | Divergente | divergência 1 |
| CLAUDE.md:87 e `SKILL.md:15`: skill para criar a v3 | Divergente | divergência 2 |
| CLAUDE.md: execução 11 do n8n | Não verificável | fica fora de `agent2/`; o spec do TP3 existe |
| TOOLS.md: nomes, entrada e saída das tools | OK | `TOOLS.md:5-16,25-32` × `planner/tools.py:15,22-34` |
| TOOLS.md: campos de `Necessidade` | OK | `TOOLS.md:18-23` × `schema.py:60-64`, `simulacao.py:27-36` |
| TOOLS.md: campos de `Simulacao`, com `mes_em_que_atinge_meta` | OK | `TOOLS.md:34-40` × `schema.py:72-77`, `simulacao.py:5,64-70` |
| TOOLS.md: texto literal das 3 mensagens de erro e do prefixo | OK | `TOOLS.md:32,43-45` × `simulacao.py:44,46,49-50`, `tools.py:34` |
| TOOLS.md: `sobra_atual` com duas casas e categorias | OK | `simulacao.py:30`; `schema.py:5-15` |
| TASK.md: rotas, códigos HTTP e estados | OK | `TASK.md:7-13` × `api/main.py:28,34-43`, `api/tarefas.py:8` |
| TASK.md: validações e campos extras | OK | `TASK.md:21-29` × `schema.py:21-22,26-29,33,35,40,42,46-51` |
| TASK.md: campos e fórmulas do `PlanoDeMeta` | OK (nota: divergência 3) | `TASK.md:41-55` × `schema.py:104-118`, `simulacao.py:29,35,57,64-70` |
| TASK.md: exemplo real (R$ 6.000, sobra 2.254,05, atinge em 2024-08, folga 9.778,35) | OK | as contas conferem; `prompts/planejador_v3.md:44-45` |
| TASK.md: erros | OK | `TASK.md:62-63` × `planejamento.py:19-21`, `tarefas.py:35-38`, `runner.py:43` |
| AGENTS.md: prioridade de cortes | OK | `AGENTS.md:24-26` × `planejador_v3.md:33-37` |
| AGENTS.md: saldo negativo | OK | `AGENTS.md:22-23` × `simulacao.py:35,57` |
| AGENTS.md: segurança | OK | `AGENTS.md:45-47` × `schema.py:34,46-51`, `planejamento.py:14`, `tools.py:10-12,34` |
| AGENTS.md: só Gemini e v3 em uso | OK | `AGENTS.md:35-37` × `config.py`, `runner.py:33`, `prompts.py:3` |

## Divergências

1. **A "última auditoria" ainda aponta para o TP4.** `CLAUDE.md:89` cita `../docs/tp4/auditoria_agent2.md`, mas já existe `docs/tp5/auditoria_agent2.md`. Gravidade baixa.
2. **A skill trata a v3 como algo a criar.** `CLAUDE.md:87` e `.claude/skills/nova-versao-do-prompt/SKILL.md:15` descrevem como criar a v3 a partir da v2. A v3 já está em uso (`planner/prompts.py:3`, `prompts/planejador_v3.md:1-5`), então o próximo passo seria v3 → v4. Gravidade baixa.
3. **`TASK.md` não menciona que `sobra_atual` é arredondada.** `TASK.md:46` define `sobra_atual = total_mes.saldo`, mas o código arredonda para duas casas (`simulacao.py:30`). `TOOLS.md:23` já descreve isso certo. Gravidade baixa.
4. **O prompt pede ao LLM uma soma implícita.** `prompts/planejador_v3.md:17-18` manda escolher cortes que "somem pelo menos" `valor_a_cobrir_com_cortes`. Isso choca com `CLAUDE.md:11` e `AGENTS.md:17-19`, que dizem que o LLM nunca calcula. O plano não é afetado, porque `simular_cortes` (`tools.py:32`) e `montar_plano` (`planejamento.py:18-21`) refazem as contas. A redação do prompt só é mais fraca que o invariante. Gravidade baixa.
5. **`valores_citados` cobre só parte dos números do plano.** `CLAUDE.md:13` e `AGENTS.md:30` dizem que todo número do plano é rastreável. `planejamento.py:46-58` cita só 6 valores: necessária, sobra, a cobrir, planejada, acumulado e diferença. Ficam de fora `meses_disponiveis`, `gasto_atual`, `corte_mensal` e os itens de `projecao`. Gravidade baixa.

Duas observações do subagente que não são divergências: o teste do `output_type` é fraco (`tests/test_tools_e_agente.py:11`), e a restrição "só Gemini" depende do `.env`, já que o código não confere o nome do modelo (`planner/config.py:30-32`).
