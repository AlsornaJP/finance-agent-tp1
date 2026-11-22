**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

> Gerado pelo Claude Code aberto dentro de `agent2/` (`claude -p`, só leitura: Read, Grep, Glob) em 2026-11-22, depois da Task 6 (campo `mes_em_que_atinge_meta`) e antes da v3. A seção "Como a revisão foi usada" no fim registra o que foi adotado.

# Revisão do prompt do planejador (v2) com base no log de maio de 2024

Li o prompt, o log, o schema e o `montar_plano`, e segui a skill `nova-versao-do-prompt`. Não editei nenhum arquivo.

Uma ressalva antes: o log é de 12/11, anterior ao commit `95fea32`. Por isso o retorno de `simular_cortes` nele ainda não traz `mes_em_que_atinge_meta`. Hoje o campo seria `"2024-08"`, porque o acumulado de agosto (6.762,15) já passa de 6.000.

## (1) Problemas observados no resumo

| # | Trecho do resumo | Componente | Categoria | Causa provável |
|---|---|---|---|---|
| 1 | "você acumulará o valor necessário para atingir e até superar a meta no prazo" | FORMATO DE SAÍDA | Omite o dado mais útil: a meta é atingida em agosto de 2024, antes do prazo, e o plano fecha R$ 9.778,35 acima dela (R$ 15.778,35 no prazo) | O formato só pede "se a meta é viável". Não manda citar `diferenca_para_meta` nem o mês em que a meta é atingida. Sem o campo, o LLM só acharia o mês comparando a `projecao` com a meta, o que já é conta. |
| 2 | "dentro do prazo estabelecido", "o valor necessário" | CONTEXTO | Vago: nunca diz qual é a meta nem qual é o prazo | O LLM não recebe `meta` nem `mes_referencia`: `ENTRADA_DO_AGENTE` é genérica e nenhuma tool devolve esses valores. A regra "só números das tools" impede citá-los. O prazo dá para tirar do último mês da `projecao`; o valor da meta, não. |
| 3 | "Guardando a sobra atual todos os meses" | CONTEXTO | Premissa escondida: supõe que renda e gastos se repetem todo mês | Nenhuma regra manda declarar essa premissa da simulação. |
| 4 | "basta manter o controle financeiro atual, preservando a sua sobra mensal…" | FORMATO DE SAÍDA | Parágrafo genérico, que não diz o que fazer | "O que a pessoa precisa manter" não está ligado a nenhum campo. Deveria ser a `economia_mensal_planejada`. |
| 5 | "é de apenas R$ 857,15 … margem confortável" | FORMATO DE SAÍDA | Juízo de valor sem número que o sustente | Falta pedir o número que mostra a folga (`diferenca_para_meta`). Pedir ao LLM que calcule a margem violaria o invariante. |
| 6 | (processo) chamou `simular_cortes([])` mesmo com `valor_a_cobrir_com_cortes: 0` | INSTRUÇÃO, EXEMPLOS | O LLM acertou, mas a instrução não manda fazer isso | O passo 2 diz só "não proponha cortes" e o Exemplo 1 para em `calcular_necessidade_da_meta`. Sem a simulação, não há `mes_em_que_atinge_meta`. |

## (2) Diff proposto: `planejador_v2.md` → `planejador_v3.md`

```diff
--- prompts/planejador_v2.md
+++ prompts/planejador_v3.md
@@
+<!-- v3 · 2026-11-22 · log planejar_2024-12_20261112-203558: resumo vago sobre quando a meta é atingida;
+     passa a citar mes_em_que_atinge_meta e diferenca_para_meta e a declarar a premissa da projeção -->
 # INSTRUÇÃO
@@
-2. Se `valor_a_cobrir_com_cortes` for 0, a sobra atual já basta: não proponha cortes.
+2. Se `valor_a_cobrir_com_cortes` for 0, a sobra atual já basta: não proponha cortes, mas chame
+   `simular_cortes` com `cortes: []` para obter a projeção.
@@
 Regras de negócio:
 - Você nunca faz contas. Todo número do plano vem de `calcular_necessidade_da_meta` ou de `simular_cortes`.
+- Você não conhece o valor da meta: chame-a de "a meta". O prazo é o último mês da `projecao`.
+- A projeção supõe que renda e gastos se repetem todo mês como no mês de referência.
@@
 Exemplo 1 — a sobra basta:
   `calcular_necessidade_da_meta` retorna `valor_a_cobrir_com_cortes: 0`.
-  -> `cortes: []`; o resumo diz que guardar a sobra atual todo mês já atinge a meta no prazo.
+  -> chama `simular_cortes` com `cortes: []`, que retorna `mes_em_que_atinge_meta: "2024-08"` e
+  `diferenca_para_meta: 9778.35`; `cortes: []`; o resumo diz que guardar a sobra atual todo mês atinge a
+  meta em agosto de 2024, antes do prazo, e termina R$ 9.778,35 acima dela.
@@
   -> propõe Lazer 200 e Serviços/Assinaturas 100, chama `simular_cortes`, confirma `atinge_meta: true`, e
-  justifica cada corte em uma frase.
+  justifica cada corte em uma frase; o resumo cita o mês de `mes_em_que_atinge_meta`.
+
+Exemplo 3 — não atinge:
+  `simular_cortes` retorna `atinge_meta: false`, `mes_em_que_atinge_meta: null` e
+  `diferenca_para_meta: -420.0`.
+  -> o resumo diz que a meta não é viável no prazo e que faltam R$ 420,00 no último mês da projeção.
@@
-- `resumo`: dois a quatro parágrafos curtos, dizendo se a meta é viável, de onde vem a economia e o que a
-  pessoa precisa manter para chegar lá. Use apenas números que aparecem nos retornos das tools, sem fazer
+- `resumo`: dois a quatro parágrafos curtos, dizendo:
+  - se a meta é viável e em que mês é atingida (`mes_em_que_atinge_meta`), ou que não é atingida quando
+    ele for `null`; se o mês for anterior ao prazo, diga "antes do prazo", sem contar quantos meses;
+  - quanto sobra ou falta no prazo (`diferenca_para_meta`);
+  - de onde vem a economia e que a pessoa precisa guardar a `economia_mensal_planejada` todo mês;
+  - que a projeção supõe renda e gastos iguais aos do mês de referência.
+  Use apenas números que aparecem nos retornos das tools, sem fazer
   contas novas, mas escreva-os como valores em reais no padrão brasileiro: ...
```

Os passos da skill que ficam fora do prompt:

- **`planner/prompts.py:3`:** apontar `CAMINHO_INSTRUCTIONS_PLANEJADOR` para `planejador_v3.md`.
- **Teste:** `tests/test_tools_e_agente.py:43` hoje exige `planejador_v2.md` e vai falhar. Precisa virar `test_instructions_em_uso_sao_a_v3…`, conferindo também `mes_em_que_atinge_meta`.
- **Recomendado, numa tarefa à parte:** a docstring de `simular_cortes` (`planner/tools.py:23`) é a descrição que o LLM lê e não cita `mes_em_que_atinge_meta`.
- **Execução real (é sua, uma vez, em segundo plano):** o `curl … /run` da skill.
- **Registro do ciclo:** uma linha em `../evaluation/avaliacao_final.md` e a linha de `prompts/` no CLAUDE.md.

## (3) O que não deve mudar por causa dos invariantes

- **Nenhuma conta para o LLM.** Ele não calcula "4 meses antes", a margem (2.254,05 − 857,15) nem acha o mês comparando a projeção com a meta. Por isso o v3 só manda ler `mes_em_que_atinge_meta` e `diferenca_para_meta`.
- **`PropostaDePlano` continua `{cortes, resumo}`.** `mes_em_que_atinge_meta` já entra no `PlanoDeMeta` por `montar_plano`, a partir da simulação. Não pode vir do LLM.
- **`montar_plano` continua recalculando tudo** sobre os cortes propostos, e `valores_citados` continua montado em Python.
- **O valor da meta só pode aparecer no resumo se vier de uma tool.** Para o resumo citar R$ 6.000,00 seria preciso mudar o código (`Necessidade` ou `ENTRADA_DO_AGENTE`). Não é coisa de prompt e precisa ser discutido antes.
- **Também não mudam:** a anatomia de 4 componentes, a ordem de prioridade dos cortes, a regra de que a sobra conta e o déficit é coberto primeiro, a saída via `output_type`, o uso só de Gemini, e o `planejador_v2.md`, que fica sem edição como registro.

## Como a revisão foi usada

| Item | Decisão |
|---|---|
| 1, 5 — mês em que a meta é atingida e folga | adotado: o resumo cita `mes_em_que_atinge_meta` e `diferenca_para_meta` (ambos vindos de `simular_cortes`) |
| 2 — valor da meta desconhecido do LLM | adotado como regra ("chame-a de a meta"); passar o valor por uma tool fica como melhoria proposta |
| 3 — premissa escondida | adotado: o resumo declara que renda e gastos se repetem como no mês de referência |
| 4 — parágrafo genérico | adotado: o resumo cita a `economia_mensal_planejada` a guardar |
| 6 — simular mesmo sem cortes | adotado no passo 2 e no Exemplo 1 |
| Docstring de `simular_cortes` | adotado: a descrição da tool, que é o que o LLM lê, passou a citar `mes_em_que_atinge_meta` |
