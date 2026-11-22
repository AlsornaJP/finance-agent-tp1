# TASK.md — Tarefa do Agente 2

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

O agente executa uma tarefa, `planejar`, pela API com ciclo assíncrono:

| Passo | Pedido | Resposta |
|---|---|---|
| 1 | `POST /run` com um `PedidoPlano` | `202 {task_id, status: "pending"}`; `422` se o corpo for inválido |
| 2 | `GET /status/{task_id}` até sair de `pending` | `200 {task_id, status, resultado, erro}`; `404` se o id não existir |

Estados: `pending` → `done` (com `resultado`) ou `error` (com `erro`). Tarefas ficam em memória e executam
uma por vez. `GET /health` → `{"status": "ok", "agente": "agent2-planejador"}`.

## `planejar` — plano para uma meta de poupança

**Input (`PedidoPlano`, `planner/schema.py`):**

| Campo | Tipo e validação |
|---|---|
| `meta.valor` | `float > 0` |
| `meta.prazo` | `AAAA-MM`, posterior a `mes_referencia` |
| `mes_referencia` | `AAAA-MM` |
| `total_mes.renda`, `total_mes.total_gasto` | `float >= 0` |
| `total_mes.saldo` | `float` (pode ser negativo) |
| `gastos_por_categoria[]` | ao menos um item `{categoria, valor_total >= 0}`; `categoria` do domínio, sem repetição |

Campos extras em `total_mes` e nos itens de `gastos_por_categoria` são ignorados, para aceitar a saída de
outro serviço sem transformação.

**Processamento:**
1. O agente chama `calcular_necessidade_da_meta`.
2. Se a sobra não basta, propõe cortes pela ordem de prioridade.
3. Chama `simular_cortes`, inclusive com cortes vazios, e ajusta até atingir a meta ou esgotar os cortes
   discricionários.
4. Devolve `PropostaDePlano {cortes, resumo}`.
5. `montar_plano` recalcula o plano sobre esses cortes.

**Output (`done`):** `{"plano": PlanoDeMeta, "log": "<caminho em prompts/outputs/>"}`

| Campo do `PlanoDeMeta` | Conteúdo |
|---|---|
| `meta`, `mes_referencia` | ecoam o pedido |
| `meses_disponiveis` | do mês seguinte a `mes_referencia` até o prazo, inclusive |
| `economia_mensal_necessaria` | `meta.valor / meses_disponiveis`, arredondado para cima ao centavo |
| `sobra_atual` | `total_mes.saldo`, arredondado a duas casas |
| `valor_a_cobrir_com_cortes` | `max(0, necessária − sobra)` |
| `viavel` | a projeção atinge a meta no prazo |
| `cortes[]` | `{categoria, gasto_atual, corte_mensal, justificativa}` |
| `economia_mensal_planejada` | sobra + soma dos cortes |
| `projecao[]` | `{mes, acumulado}` mês a mês |
| `mes_em_que_atinge_meta` | primeiro mês da projeção em que o acumulado alcança a meta; `null` se não alcança |
| `diferenca_para_meta` | acumulado no prazo − meta (negativo = falta) |
| `resumo` | texto do LLM |
| `valores_citados[]` | `{descricao, valor, ferramenta}` |

**Erros:**

| Situação | Resultado |
|---|---|
| Corpo inválido (prazo anterior ao mês de referência, categoria fora do domínio, meta ≤ 0, mês mal formatado) | `422` no `POST /run`, com o detalhe da validação |
| Proposta final do LLM com corte inválido | `error` com a mensagem da validação |
| Falha do LLM em todos os modelos de `GEMINI_MODELS` | `error` |

**Exemplo real:** meta de R$ 6.000 até 2024-12, mês de referência 2024-05 com sobra de R$ 2.254,05. O
resultado é `viavel: true` sem cortes, `mes_em_que_atinge_meta: "2024-08"` e `diferenca_para_meta: 9778.35`.
O resultado está em `../integration/exemplos/agent2_status_done_v3.json`, e o contrato HTTP
completo em `../integration/contrato_api.md`.
