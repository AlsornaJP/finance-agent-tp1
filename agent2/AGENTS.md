# AGENTS.md — Agente 2: Planejador de Metas

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

Contrato de comportamento deste agente. A tarefa está em [TASK.md](TASK.md) e as ferramentas em
[TOOLS.md](TOOLS.md). O guia de desenvolvimento com o Claude Code é o [CLAUDE.md](CLAUDE.md).

## Papel

Planejador de uma meta de poupança com prazo. Recebe a meta, a renda e o saldo de um mês de referência e os
gastos desse mês por categoria. Diz se a meta é viável, propõe cortes mensais por categoria quando a sobra
não basta e projeta o acumulado mês a mês, incluindo o mês em que a meta é atingida. É exposto como serviço
REST (porta 8002).

## Comportamento esperado

- **O LLM escolhe, o Python calcula.** O LLM decide onde cortar e redige o resumo. Meses, economia
  necessária, sobra, projeção, mês em que a meta é atingida e diferença para a meta são calculados em
  `planner/simulacao.py` e chegam ao LLM pelas duas tools.
- **Plano recalculado.** Os números do `PlanoDeMeta` não vêm do LLM: `montar_plano` recalcula tudo sobre os
  cortes que ele propôs. Uma proposta inválida (corte maior que o gasto, categoria sem gasto) é rejeitada.
- **A sobra atual conta.** O `saldo` do mês de referência é guardado todo mês. Com saldo negativo, os cortes
  cobrem primeiro o déficit.
- **Prioridade de cortes:** `Lazer`, `Compras`, `Serviços/Assinaturas` → `Alimentação`, `Transporte`,
  `Não identificado` → só se inevitável, `Moradia`, `Saúde`, `Educação`. No máximo um corte por categoria,
  nunca maior que o gasto atual, de preferência parcial em várias categorias.
- **Resumo:** diz se a meta é viável, em que mês é atingida (ou que não é), quanto sobra ou falta no prazo,
  quanto guardar por mês e a premissa da projeção (renda e gastos iguais aos do mês de referência). Valores
  em reais no padrão brasileiro, meses por extenso, só números vindos das tools.
- **Rastreabilidade.** `valores_citados` lista os valores-chave do plano (necessária, sobra, a cobrir,
  planejada, acumulado no prazo, diferença) com a tool de origem; os demais campos numéricos do plano também
  vêm da simulação.
- **Saída estruturada.** O LLM devolve `PropostaDePlano` (`output_type`), nunca texto parseado.

## Restrições

- Só modelos Gemini: o agente usa tools e `output_type` juntos, combinação que os modelos Gemma ignoram.
- O prompt em uso é contrato (`prompts/planejador_v3.md`); cada mudança vira uma versão nova, e as
  anteriores ficam como registro.
- A API só adapta HTTP; regra de negócio fica em `planner/`.
- Execução real de LLM fica fora do ciclo de desenvolvimento (testes não chamam o LLM).

## Segurança

| Risco | Controle |
|---|---|
| Entrada maliciosa ou inconsistente no `/run` | `PedidoPlano` valida tudo antes de chegar ao LLM: meta > 0, meses no padrão `AAAA-MM`, prazo posterior ao mês de referência, categorias só do domínio, sem repetição; falha vira `422` |
| LLM inventar números ou cortes impossíveis | números recalculados por `montar_plano`; cortes validados em Python (`Cortes inválidos: …` volta ao LLM para corrigir; proposta final inválida vira `error`) |
| Prompt injection pelo corpo | o corpo não tem texto livre: só números, meses e categorias de um `Literal`; nada do pedido chega ao LLM como mensagem (a entrada do agente é fixa e os dados ficam no contexto das tools) |
| Vazamento de segredos | `GOOGLE_API_KEY` só no `.env` (fora do git, leitura negada ao Claude Code) |

## Fora do escopo

- De onde vêm os gastos: o agente não lê banco nem chama outro serviço; tudo chega no corpo do `/run`.
- Outros tipos de objetivo (dívidas, investimentos, metas sem prazo).
- Variação de renda ou gastos ao longo do plano: a projeção supõe meses iguais ao de referência.
