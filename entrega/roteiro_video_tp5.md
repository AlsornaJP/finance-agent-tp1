# Roteiro do vídeo — TP5 (até 5 min)

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

## Antes de gravar

1. `git checkout tags/tp5` (ou a branch `tp5`).
2. Subir os dois agentes em terminais visíveis:
   - `cd agent1 && .venv/bin/uvicorn api.main:app --host 0.0.0.0 --port 8001`
   - `cd agent2 && .venv/bin/uvicorn api.main:app --host 0.0.0.0 --port 8002`
3. Conferir o n8n com a configuração do TP5:
   `docker exec n8n-dev printenv AGENT1_URL` precisa responder. Se não responder, rode
   `bash workflows/n8n_container.sh`.
4. Abas abertas:
   - no n8n, `TP5 — Pipeline finanças → metas` e `TP5 — Tratamento de erros`;
   - no Antigravity, `agent1/TOOLS.md` e `entrega/joao_jacob_PB_TP5.md`;
   - o Telegram no celular ou no desktop.
5. Um terminal integrado em `agent1/` e outro na raiz.

## Cenas

| Tempo | Cena | O que mostrar e dizer |
|---|---|---|
| 0:00–0:20 | Abertura | nome, disciplina, TP5. "Dois agentes independentes; o n8n é o único orquestrador. O TP5 é sobre qualidade: melhorar o que o uso revelou, contratos, MCP e operação." |
| 0:20–1:10 | Pipeline ao vivo | na raiz: `curl -s -X POST localhost:5678/webhook/tp5-pipeline -H 'Content-Type: application/json' -d '{"mes":"2024-05","meta":{"valor":6000,"prazo":"2024-12"}}'`. Nos terminais, os `POST /run` e `GET /status` chegando nos dois agentes. Na resposta: `rota: diagnostico_e_plano`, o resumo do diagnóstico em reais e o plano com "atingida em agosto de 2024". |
| 1:10–1:50 | O que mudou nos agentes | abrir `evaluation/avaliacao_final.md`, ciclos 3 e 4: o log antigo com "R$ 3045.95" e o novo com "R$ 3.045,95"; a regressão da primeira v2 (Moradia sumiu) e a correção. No agente 2: o campo novo `mes_em_que_atinge_meta`, calculado em Python, e não pelo LLM. "Toda mudança partiu de um log real." |
| 1:50–2:40 | Falha e notificação | parar o agente 2 (Ctrl+C) e repetir o `curl`: a resposta chega com o diagnóstico e `rota: diagnostico_sem_plano`, `tipo_falha: operacional`. Mostrar a mensagem no **Telegram** e a execução do `TP5 — Tratamento de erros` no n8n. Depois `-d '{"mes":"2023-01"}'`: `falha`, `tipo_falha: entrada`, **sem** notificação. "Erro do usuário não dispara alarme." Religar o agente 2. |
| 2:40–3:10 | Variáveis e secrets | no canvas, um nó HTTP com `{{ $env.AGENT1_URL }}`; `workflows/n8n.env.example` (configuração) × Credentials (token do Telegram, chave do Gemini). "Nada de segredo nos JSON exportados." |
| 3:10–3:55 | Servidor MCP | em `agent1/`: `claude` e pedir "quanto gastei em maio de 2024 por categoria?". O Claude Code chama `mcp__agent1-financas__gastos_por_categoria`. Mostrar `TOOLS.md` (schemas Pydantic) e dizer: só leitura, sem caminho de banco, sem transações individuais. |
| 3:55–4:30 | Testes regressivos e segurança | `python3 tests/regressivos.py --cenario mes_sem_dados` (5 s) e a tabela em `tests/resultados/`. Citar a linha maliciosa de `samples/extrato_injecao.csv` e o teste que prova a sanitização. |
| 4:30–5:00 | Contratos e retrospectiva | `agent1/AGENTS.md`, `TASK.md`, `TOOLS.md` (o mesmo no agente 2); um teste garante que nenhum cita o outro agente. Fechar com a decisão que atravessou o projeto: "o LLM decide e redige, o Python calcula", do erro de soma do TP1 ao mês da meta do TP5. |
