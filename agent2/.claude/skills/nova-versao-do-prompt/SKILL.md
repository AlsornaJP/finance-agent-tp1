---
name: nova-versao-do-prompt
description: Use quando for criar a próxima versão das instructions do planejador de metas (planejador_vN.md) para corrigir um problema observado num log, registrando o ciclo problema → mudança → resultado.
---

# Nova versão do prompt do planejador — Agente 2

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

O prompt em uso é contrato: muda o que o agente devolve a quem chama `/run`. Por isso cada mudança vira uma versão nova, e a anterior fica como registro (foi assim no v1 → v2, que passou a exigir valores em reais no resumo, e no v2 → v3, que passou a citar o mês em que a meta é atingida).

## Passos

1. **Parta de um problema observado.** Cite o log em `prompts/outputs/` que mostra o problema (trecho e caminho). Sem log, não há versão nova.
2. **Copie a versão atual.** `prompts/planejador_vN.md` em uso (veja `planner/prompts.py`; hoje a v3) → `prompts/planejador_vN+1.md`. Atualize o cabeçalho com a data e o motivo.
3. **Mude o mínimo.** Mantenha a anatomia de 4 componentes (`# INSTRUÇÃO`, `# CONTEXTO`, `# EXEMPLOS`, `# FORMATO DE SAÍDA`). Nunca peça ao LLM para somar, subtrair ou projetar: os números vêm de `calcular_necessidade_da_meta` e `simular_cortes`, e `montar_plano` recalcula tudo sobre os cortes propostos.
4. **Troque o arquivo carregado.** Em `planner/prompts.py`, aponte `CAMINHO_INSTRUCTIONS_PLANEJADOR` para a versão nova.
5. **Rode só o `pytest`.** `.venv/bin/pytest -q` (o hook `PostToolUse` já faz isso a cada `.py`). Testes não chamam o LLM.
6. **Execução real é do aluno.** Deixe pronto o comando para rodar uma vez, em segundo plano, com o serviço no ar: `curl -s -X POST http://localhost:8002/run -H 'Content-Type: application/json' -d @../integration/exemplos/agent2_run_request.json`, e depois `GET /status/<task_id>`. Se você tentar rodar, o hook `PreToolUse` pede confirmação.
7. **Registre o ciclo.** Em `../evaluation/avaliacao_final.md`, uma linha na tabela de rodadas: versão, critério, resultado medido no log novo, decisão (adotada/revisada). No CLAUDE.md, atualize a linha de `prompts/` com a versão em uso.

## Antes de terminar, confira

- [ ] A versão anterior continua no repositório, sem edição
- [ ] Nenhuma instrução pede cálculo ao LLM
- [ ] `PropostaDePlano` (o `output_type`) não mudou; se precisou mudar, é outra tarefa
- [ ] `.venv/bin/pytest -q` passa
