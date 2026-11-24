# O que foi feito em cada TP

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

Resumo de cada entrega, para consultar sem abrir os cinco relatórios. O detalhe e as evidências ficam nos
relatórios de `entrega/`. Como o sistema funciona hoje está em
[`funcionamento_passo_a_passo.md`](funcionamento_passo_a_passo.md).

| TP | Em uma frase | Relatório | Estado no Git |
|---|---|---|---|
| TP1 | Um agente que recebe o extrato como texto e faz tudo sozinho: classifica, soma, compara | [`TP1_26E3_5_Joao_Pedro_Jacob.md`](../entrega/TP1_26E3_5_Joao_Pedro_Jacob.md) | anterior às tags |
| TP2 | O LLM para de calcular: SQLite, tools, raciocínio em etapas, memória e avaliação | [`joao_jacob_PB_TP2.md`](../entrega/joao_jacob_PB_TP2.md) | anterior às tags |
| TP3 | O agente vira API REST, nasce o agente 2 (planejador de metas) e o primeiro workflow n8n | [`joao_jacob_PB_TP3.md`](../entrega/joao_jacob_PB_TP3.md) | tag `tp3` |
| TP4 | O n8n orquestra os dois agentes, e cada agente ganha a configuração do Claude Code | [`joao_jacob_PB_TP4.md`](../entrega/joao_jacob_PB_TP4.md) | tag `tp4` |
| TP5 | Melhorias guiadas por logs, servidor MCP, segurança, n8n operável e testes regressivos | [`joao_jacob_PB_TP5.md`](../entrega/joao_jacob_PB_TP5.md) | tag `tp5` |

---

## TP1 — Especificação e primeiro agente (agosto de 2026)

**Objetivo:** definir o problema (analisar um extrato bancário e devolver um retorno estruturado) e medir o que um
LLM consegue fazer sozinho.

**O que foi feito:**
- Quatro requisitos verificáveis: RF1 classificar cada transação numa de 9 categorias fixas; RF2 total por
  categoria; RF3 transações anômalas; RF4 comparação com o mês anterior.
- Arquitetura inicial: o CSV vai **como texto bruto** no prompt, e a resposta volta em JSON validado por
  `output_type` (Pydantic). O modelo é acessado pelo OpenRouter (Gemma 4 gratuito), com o Google AI Studio como
  reserva.
- Três versões das instructions: texto livre (Parte 3) → anatomia de 4 componentes, com instrução, contexto,
  exemplos e formato (Parte 4) → saída estruturada (Parte 5).

**Resultado:** o modelo classifica bem, mas **erra somas** de quatro ou mais parcelas. Com saída estruturada, ele
perdia e duplicava transações. Pôr a lista de transações antes dos totais no schema corrigiu a extração, mas não a
soma, e o RF2 ficou sem ser atendido. Essa falha medida guiou todo o resto do projeto.

**Onde está:** `agent1/spec/`, `agent1/prompts/parte*_instructions.md`, `agent1/prompts/analise_resultados.md`.

## TP2 — Tools, raciocínio, memória e avaliação

**Objetivo:** corrigir o limite do TP1 com a regra **"o LLM nunca calcula"**.

**O que foi feito:**
- **Leitura do CSV em Python** para um **SQLite**. O LLM só classifica as transações, com chain-of-thought na
  justificativa.
- **Tools** (`@function_tool`) para cada cálculo: total do mês, gasto por categoria, comparação entre meses,
  transações atípicas e listagem.
- **Diagnóstico mensal** em uma cadeia *least-to-most* de 4 etapas: levantamento em Python → pontos de atenção →
  confronto com o guia de orçamento → recomendações.
- **Memória** em duas camadas: `SQLiteSession` para a conversa e RAG com embeddings sobre o guia
  (`knowledge/guia_orcamento.md`) e sobre as interações anteriores.
- Todo número citado vai em `valores_citados`, junto com a tool que o calculou.
- Troca de modelo: o **Gemini** passa a ser a primeira opção, porque os Gemma ignoram tools quando há
  `output_type` e o plano gratuito deles foi instável. O Gemma fica como reserva dos agentes sem tools.
- **Avaliação:** comparação A/B, sem tools contra com tools, e ciclo PRRR (Prompt-Response-Reflect-Revise) com 7
  perguntas.

**Resultado:** precisão numérica de 1,00 com tools, contra 0,667 sem tools, no extrato de dois meses. O PRRR
mostrou o assistente somando duas categorias por conta própria, e a métrica original não percebeu: a métrica
também precisou ser corrigida.

**Onde está:** `agent1/agent/`, `agent1/evaluation/`, `docs/tp2/` (arquitetura, registro do planejamento e os 16
problemas resolvidos).

## TP3 — Serviços REST, segundo agente e primeiro workflow

**Objetivo:** transformar o agente em serviço e criar um segundo agente independente.

**O que foi feito:**
- **Agente 1 como API FastAPI** (porta 8001): `POST /run` responde `202` com um `task_id`, `GET /status/{id}`
  devolve `pending`, `done` ou `error`, e há também `GET /health`. O modelo é assíncrono porque o diagnóstico
  pode levar minutos.
- **Agente 2, o planejador de metas** (porta 8002), num projeto separado (`agent2/`, com `pyproject`, `.env` e
  `CLAUDE.md` próprios). Ele recebe a meta e os gastos do mês, o LLM escolhe os cortes, e o Python recalcula
  todo o plano (`montar_plano`).
- O contrato foi desenhado para o n8n repassar a saída do agente 1 ao agente 2 **sem transformar** os dados: o
  agente 2 ignora os campos extras.
- **Primeiro workflow n8n** (`tp3_diagnostico_agent1.json`): chama o diagnóstico do agente 1 e faz polling até
  o resultado sair.

**Onde está:** `agent1/api/`, `agent2/`, `integration/contrato_api.md`, `evaluation/avaliacao_final.md`.

## TP4 — Orquestração no n8n e especificação formal por agente

**Objetivo:** fazer o n8n orquestrar os dois agentes e formalizar como o Claude Code trabalha em cada um.

**O que foi feito:**
- **Pipeline principal**: entrada com mês, meta e CSV → importar → diagnosticar → roteamento → planejar → Merge →
  **Agent node redator** (Gemini), que escreve o relatório e pode consultar o agente 1 por uma tool.
- **Sub-workflow reutilizável** "Executar tarefa em agente" (POST + polling), usado na importação e nas perguntas.
- Falha do agente 2 não derruba o pipeline: o relatório sai com o diagnóstico e o motivo da falha.
- **Claude Code por agente** (`.claude/`):
  - permissões (`allow`, `ask`, `deny`);
  - um hook que pede confirmação antes de executar o LLM real;
  - um hook que roda o `pytest` após cada edição;
  - uma skill por agente: `nova-tool-financeira` e `nova-versao-do-prompt`;
  - um subagente `auditor-de-invariantes`.
- Extratos novos de maio e junho de 2024.

**Resultado:** nenhuma linha do código dos agentes mudou, porque os contratos do TP3 já bastavam. O auditor
encontrou divergências entre o código e o `CLAUDE.md`.

**Onde está:** `workflows/tp4_*.json`, `agent1/.claude/`, `agent2/.claude/`, `docs/tp4/`.

## TP5 — Qualidade, MCP, operação e retrospectiva

**Objetivo:** melhorar o que o uso real revelou, formalizar contratos e preparar o sistema para operar.

**O que foi feito:**
- **Agente 1:**
  - prompts v2 do diagnóstico, com reais no padrão brasileiro e critérios definidos;
  - correção da contradição "cita o guia, mas diz sem referência";
  - tool com mês inválido passa a devolver os meses disponíveis.
- **Agente 2:** a tool `simular_cortes` passa a devolver `mes_em_que_atinge_meta`, e o prompt v3 o cita no resumo.
- **Servidor MCP** (FastMCP, somente leitura) sobre as consultas do agente 1.
- **Segurança:**
  - descrições sanitizadas contra prompt injection e declaradas como dados nas instructions;
  - consultas em modo somente leitura.
- **Contratos** `AGENTS.md`, `TASK.md` e `TOOLS.md` em cada agente.
- **n8n operável:**
  - workflows do TP5 com configuração por variável de ambiente;
  - **error workflow** que avisa no Telegram e registra em arquivo;
  - falhas separadas em "do pedido" e "operacional", e só as operacionais notificam.
- **Testes regressivos** do pipeline (`tests/regressivos.py`, 4 cenários e mais um com o agente 2 desligado).
- Retrospectiva TP1 → TP5.

**Resultado:** a primeira versão da v2 do diagnóstico regrediu (perdeu Moradia), e só a execução real mostrou
isso. A regra ficou: mudar só a partir de um log real, medindo antes e depois.

**Onde está:** `docs/tp5/`, `agent1/mcp_server/`, `workflows/tp5_*.json`, `tests/`, seção 11 do relatório.

## Depois do TP5 — preparação da apresentação final

Em andamento no branch `apresentacao-final`:
- este histórico e o passo a passo do sistema;
- Docker Compose para rodar tudo na máquina do laboratório (desenho em
  `docs/superpowers/specs/2026-11-24-docker-compose-design.md`);
- depois, um bot do Telegram para fazer as perguntas de exemplo ao vivo.
