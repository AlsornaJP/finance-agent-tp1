# TOOLS.md — Ferramentas do Agente 2

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

Duas tools (`planner/tools.py`, `@function_tool` do OpenAI Agents SDK), ambas sobre funções
determinísticas de `planner/simulacao.py`. Os dados do pedido não vêm como argumento: ficam no contexto
`ContextoPlanejamento(pedido: PedidoPlano)`, que o LLM não consegue alterar. Saída: string JSON de um modelo
Pydantic.

## `calcular_necessidade_da_meta`

| | |
|---|---|
| **Entrada** | nenhuma (usa o pedido do contexto) |
| **Saída** | `Necessidade` |
| **Erros** | não há: o pedido já foi validado pelo `PedidoPlano` |

| Campo de `Necessidade` | Tipo | Regra |
|---|---|---|
| `meses_disponiveis` | `int` | meses do mês seguinte a `mes_referencia` até `meta.prazo`, inclusive |
| `economia_mensal_necessaria` | `float` | `meta.valor / meses_disponiveis`, arredondado para cima ao centavo |
| `sobra_atual` | `float` | `total_mes.saldo`, com duas casas |
| `valor_a_cobrir_com_cortes` | `float` | `max(0, necessária − sobra)`; com saldo negativo, inclui o déficit |

## `simular_cortes`

| | |
|---|---|
| **Entrada** | `cortes: list[Corte]`, com `Corte = {categoria: Categoria, valor_mensal: float > 0}`; lista vazia simula só a sobra atual |
| **Validação** | cada categoria precisa ter gasto no mês de referência, aparecer uma vez só e ter corte ≤ gasto |
| **Saída** | `Simulacao` |
| **Erros** | texto `Cortes inválidos: <motivo>` devolvido ao LLM para ele corrigir e simular de novo (não interrompe a execução) |

| Campo de `Simulacao` | Tipo | Regra |
|---|---|---|
| `economia_mensal_planejada` | `float` | `saldo + soma dos cortes` |
| `projecao` | `list[{mes: str, acumulado: float}]` | `economia_mensal_planejada × posição do mês`, um item por mês do plano |
| `mes_em_que_atinge_meta` | `str \| null` | primeiro `mes` da projeção com `acumulado >= meta.valor − 0,005`; `null` se nenhum (novo no TP5) |
| `atinge_meta` | `bool` | acumulado do último mês `>= meta.valor − 0,005` |
| `diferenca_para_meta` | `float` | acumulado do último mês − `meta.valor` |

Mensagens de `Cortes inválidos`:
- `Não há gasto de <categoria> no mês de referência para cortar.`
- `A categoria <categoria> aparece em mais de um corte.`
- `O corte de <categoria> (<valor>) excede o gasto da categoria (<gasto>).`

## Categorias (`Categoria`)

`Alimentação`, `Transporte`, `Moradia`, `Saúde`, `Educação`, `Lazer`, `Compras`, `Serviços/Assinaturas`,
`Não identificado`. Qualquer outro valor é rejeitado pela validação.

## Garantias verificadas por teste

- As duas tools e o `output_type` estão no agente: `tests/test_tools_e_agente.py`.
- A simulação e o mês em que a meta é atingida (caso de maio, meta no último mês, meta não atingida):
  `tests/test_simulacao.py`.
- O plano final usa só números da simulação: `tests/test_planejamento.py`.
- A descrição de `simular_cortes`, que é o que o LLM lê, cita `mes_em_que_atinge_meta`:
  `tests/test_tools_e_agente.py::test_descricao_de_simular_cortes_cita_mes_em_que_atinge_meta`.
