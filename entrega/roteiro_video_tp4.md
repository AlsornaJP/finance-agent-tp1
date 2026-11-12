# Roteiro do vídeo — TP4 (até 5 min)

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

## Antes de gravar

1. Subir os dois agentes em terminais visíveis, lado a lado:
   - `cd agent1 && .venv/bin/uvicorn api.main:app --host 0.0.0.0 --port 8001`
   - `cd agent2 && .venv/bin/uvicorn api.main:app --host 0.0.0.0 --port 8002`
2. No n8n (http://localhost:5678), deixar abertos em abas o workflow `TP4 — Pipeline finanças → metas` e o
   `TP4 — Executar tarefa em agente`.
3. Decidir o mês da demonstração. Maio de 2024 já está importado (execução 11); para mostrar a importação ao
   vivo, use **junho**: no nó `Dados de demonstração`, ponha `mes = 2024-06` e cole em `csv` o conteúdo de
   `agent1/samples/extrato_2024_06.csv`. Junho tem déficit, então o agente 2 vai propor cortes, o que é mais
   interessante de mostrar do que o "viável sem cortes" de maio.
4. Abrir o Antigravity com `agent1/.claude/settings.json` e um terminal integrado em `agent1/`.

## Cenas

| Tempo | Cena | O que mostrar e dizer |
|---|---|---|
| 0:00–0:20 | Abertura | nome, disciplina, TP4. "Dois agentes independentes; o n8n é o único orquestrador." |
| 0:20–1:00 | Canvas do principal | percorrer da esquerda para a direita: entrada (manual ou webhook) → importar pelo sub-workflow → diagnosticar com polling → **Roteamento** (falha / só diagnóstico / com meta) → agente 2 com polling → **Merge** → Agent node. "Os agentes não se chamam: o n8n repassa `total_mes` e `gastos_por_categoria` sem mexer nos números." |
| 1:00–2:10 | Execução ao vivo | clicar em *Execute workflow* com junho. Mostrar nos terminais os `POST /run` e os `GET /status` chegando. No n8n, abrir `Status agente 1` (diagnóstico), `Status agente 2` (plano com cortes) e `Relatório final` (texto do redator). |
| 2:10–2:40 | Rota de falha | trocar `mes` para `2023-01`, executar: cai em `Falha no agente 1` com a mensagem do próprio agente, sem chamar o agente 2. Voltar para `2024-06`. |
| 2:40–3:10 | Sub-workflow e Agent node | abrir o sub-workflow: POST + polling genérico, `Testar sozinho` para chamada isolada. No principal, abrir o Agent node: modelo Gemini e a tool `consultar_agente_financas`, que é o mesmo sub-workflow chamando `perguntar`. "O redator só redige; a system message proíbe contas." |
| 3:10–4:00 | Claude Code no agente 1 | no Antigravity, mostrar `settings.json` (allow / ask / deny e por quê). No terminal em `agent1/`: `claude`, e pedir "rode `.venv/bin/python main.py diagnosticar --mes 2024-04`". O hook **pede confirmação** com o motivo. Recusar. |
| 4:00–4:35 | Skill e subagente | abrir `nova-tool-financeira/SKILL.md` e `auditor-de-invariantes.md` (frontmatter: `name`, `model`, `tools` só de leitura). Mostrar `docs/tp4/auditoria_agent1.md`: o auditor achou a exceção do braço de controle, e o `CLAUDE.md` foi corrigido. |
| 4:35–5:00 | Fechamento | `CLAUDE.md` de cada agente com o mapeamento de requisitos; testes (`pytest`: 104 e 47); workflows exportados em `workflows/`. |

## Depois de gravar

1. Desfazer as mudanças no nó `Dados de demonstração` (voltar para `2024-04`, meta R$ 6.000 até 2024-12, `csv`
   vazio), ou pedir ao Claude Code para reexportar o workflow se quiser manter junho.
2. Subir o vídeo, colocar o link no relatório (`entrega/joao_jacob_PB_TP4.md`, topo e seção 12) e gerar o ZIP:
   `python entrega/gerar_zip.py joao_jacob_PB_TP4 --extra entrega/<vídeo>`.
3. Lembrete: o vídeo do TP3 também vai nesta entrega final (para gravá-lo, faça checkout de `6d9d5ae` e siga
   `entrega/roteiro_video_tp3.md`).
