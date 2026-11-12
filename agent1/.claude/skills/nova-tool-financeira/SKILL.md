---
name: nova-tool-financeira
description: Use quando for acrescentar uma nova tool de consulta financeira ao assistente do agente 1 (ex. média diária, maior gasto do mês), mantendo os invariantes de cálculo em Python e rastreabilidade.
---

# Nova tool financeira — Agente 1

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

Uma tool deste agente é uma ponte entre o LLM e um cálculo feito em Python. O LLM escolhe qual tool chamar e redige a resposta; quem calcula é sempre `agent/database.py`. Siga os passos na ordem: cada um tem seu teste antes do código.

## Passos

1. **Cálculo primeiro, com teste.** Escreva o teste em `tests/test_calculos.py` usando a fixture `banco_classificado` (extrato de `samples/extrato_2_meses.csv` com categorias do gabarito). Valores esperados são conferidos à mão no CSV, nunca copiados da saída da função.
2. **Função em `agent/database.py`.** Recebe `banco: Path` e os parâmetros (mês em `AAAA-MM`, validado com `validar_mes`); devolve um modelo Pydantic de `agent/schema.py` ou uma lista deles. Valores em reais arredondados com `round(..., 2)`, percentuais com `_percentual`.
3. **Tool em `agent/tools.py`.** Decore com `@function_tool`, receba `ctx: RunContextWrapper[ContextoFinanceiro]`, comece com `aviso_mes_sem_dados(banco, mes)` e devolva `_json(...)`. A docstring é o que o LLM lê: diga o que volta e documente cada argumento em `Args:`.
4. **Registro.** Acrescente a função à lista `FERRAMENTAS` no fim de `agent/tools.py` (o assistente em `agent/agents.py` usa essa lista).
5. **Instructions.** Em `INSTRUCTIONS_ASSISTENTE` (`agent/prompts.py`), descreva a tool no componente CONTEXTO e, se ajudar, acrescente um caso em EXEMPLOS. Mantenha a anatomia de 4 componentes (INSTRUÇÃO, CONTEXTO, EXEMPLOS, FORMATO DE SAÍDA), que `test_instructions_seguem_anatomia_de_4_componentes` confere. Registre a mudança em `prompts/tp2_assistente.md`.
6. **Teste de registro.** Atualize `test_ferramentas_registradas` em `tests/test_tools_e_agentes.py` com o nome novo e confirme que `test_schema_das_tools_nao_expoe_contexto` continua passando.
7. **CLAUDE.md.** Acrescente a tool à seção "Tools do assistente" (edição pede confirmação: é contrato).
8. **Rode só o `pytest`.** O hook `PostToolUse` já roda a suíte a cada `.py` editado. Não rode `main.py perguntar` para "ver funcionando": o hook `PreToolUse` vai pedir confirmação, porque é execução real de LLM.

## Exemplo

`media_diaria_mes(mes)` → `database.media_diaria_mes(banco, mes)` devolve `{mes, total_gasto, dias_no_mes, media_diaria}`, com `dias_no_mes` de `calendar.monthrange` e `media_diaria = round(total_gasto / dias_no_mes, 2)`. O LLM só cita `media_diaria` em `valores_citados` com `ferramenta: "media_diaria_mes"`.

## Antes de terminar, confira

- [ ] Nenhuma conta no prompt nem pedida ao LLM ("some", "calcule a diferença")
- [ ] A tool devolve JSON vindo de `database.py`, não texto montado à mão
- [ ] Mês sem dados volta como aviso, não como exceção
- [ ] Nada mudou em `api/` (a API só adapta HTTP)
- [ ] `.venv/bin/pytest -q` passa
