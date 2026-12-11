# Roteiro do vídeo — TP4 (cerca de 3 min)

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

**Antes de gravar:** n8n no ar, `agent1` rodando na porta 8001 e `agent2` na 8002, e uma execução do workflow
"TP4 — Pipeline finanças → metas" já concluída no n8n, com os dados padrão do nó `Dados de demonstração`
(abril de 2024, meta de R$ 6.000 até dezembro). Deixe também um terminal aberto em `agent1/`
(`cd ~/Documents/AntigravityProjects/finance-agent-pb/agent1`).

## 1. Visão geral (0:00–0:20)

**Tela:** canvas do workflow "TP4 — Pipeline finanças → metas", inteiro na tela.

**Fala:** "No TP4, o n8n passou a ser o único orquestrador: ele encadeia os dois agentes do TP3, que continuam
sem saber um do outro. Também configurei o Claude Code do agente 1 com permissões, hooks, uma skill e um
subagente."

## 2. Pipeline principal (0:20–1:10)

**Tela:** a execução concluída. Percorra o canvas da esquerda para a direita e abra, nesta ordem,
`Status agente 1 (GET /status)`, `Roteamento`, `Status agente 2 (GET /status)` e `Relatório final`.

**Fala:** "O pipeline importa o extrato, se vier um CSV, e pede o diagnóstico ao agente 1, consultando o status
a cada 5 segundos. O `Roteamento` escolhe o caminho: falha, só diagnóstico ou diagnóstico com meta. Com meta,
o n8n repassa ao agente 2 o `total_mes` e os `gastos_por_categoria` sem mexer nos números, e no fim um Agent
node com Gemini redige o relatório. O redator só escreve: a mensagem de sistema proíbe fazer contas."

## 3. Sub-workflow (1:10–1:40)

**Tela:** o workflow "TP4 — Executar tarefa em agente", do `Receber pedido` até `Situação da tarefa`.

**Fala:** "As chamadas repetidas viraram um sub-workflow genérico: ele envia a tarefa, espera e consulta o status
até ela terminar, para qualquer um dos agentes. O pipeline usa esse sub-workflow para importar o extrato, e o
redator usa como a tool `consultar_agente_financas`."

## 4. Claude Code no agente 1 (1:40–2:30)

**Tela:** `agent1/.claude/settings.json`, mostrando os blocos `allow`, `ask` e `deny`. Depois, no terminal em
`agent1/`, rode `claude` e peça: "rode `.venv/bin/python main.py diagnosticar --mes 2024-04`". Quando o hook
pedir confirmação, mostre o motivo e recuse.

**Fala:** "As permissões liberam o ciclo normal, como testes e edição do código; pedem confirmação para commit,
push e mudanças no `CLAUDE.md`; e bloqueiam o `.env`, o banco e a pasta do agente 2. O hook antes do Bash
reconhece comandos que chamam o LLM de verdade e pede confirmação, porque essas execuções ficam fora do ciclo
de desenvolvimento. Outro hook roda os testes depois de cada edição."

## 5. Skill e subagente (2:30–3:00)

**Tela:** `agent1/.claude/skills/nova-tool-financeira/SKILL.md`, depois o topo de
`agent1/.claude/agents/auditor-de-invariantes.md` e, por fim, `docs/tp4/auditoria_agent1.md`.

**Fala:** "A skill é o passo a passo para criar uma tool nova sem quebrar os invariantes. O subagente audita o
código contra o `CLAUDE.md`, só com ferramentas de leitura. Na auditoria, ele achou um prompt que pede somas ao
LLM. É o braço de controle da avaliação do TP2, mantido de propósito, e o `CLAUDE.md` passou a registrar essa
exceção."

## Depois de gravar

Subir o vídeo na pasta do Drive já linkada no relatório.
