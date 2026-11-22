# TASK.md — Tarefas do Agente 1

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

O agente executa três tarefas, pela API (`POST /run` com `acao`) ou pela CLI (`main.py`). Na API, todas
seguem o mesmo ciclo assíncrono:

| Passo | Pedido | Resposta |
|---|---|---|
| 1 | `POST /run` com o corpo da tarefa | `202 {task_id, status: "pending"}`; `422` se o corpo for inválido |
| 2 | `GET /status/{task_id}` até sair de `pending` | `200 {task_id, status, resultado, erro}`; `404` se o id não existir |

Estados: `pending` → `done` (com `resultado`) ou `error` (com `erro` no formato `"<Exceção>: <mensagem>"`).
Tarefas ficam em memória e executam uma por vez. `GET /health` → `{"status": "ok", "agente": "agent1-financas"}`.

## `importar` — gravar e classificar um extrato

| | |
|---|---|
| **Input** | `{"acao": "importar", "csv": "<conteúdo do arquivo>"}` (`csv` não vazio). CLI: `main.py importar <arquivo.csv>` |
| **Formato do CSV** | colunas `data` (AAAA-MM-DD), `descrição` ou `descricao`, `valor` (negativo = saída) e, opcional, `tipo` (`entrada`/`saída`) |
| **Processamento** | leitura e validação em Python; descrições sanitizadas; linhas repetidas em outro envio são ignoradas; só as saídas sem categoria vão ao classificador LLM (até duas tentativas; o que não voltar recebe `Não identificado`) |
| **Output (`done`)** | `{"log": "<caminho do log>", "meses_disponiveis": ["2024-03", ...]}` |
| **Erros** | `error` com `ErroDeImportacao: <arquivo>, linha N: data inválida…/descrição vazia/valor inválido/tipo inválido` ou `colunas obrigatórias ausentes`; falha do LLM em todas as tentativas |

## `perguntar` — responder sobre os gastos

| | |
|---|---|
| **Input** | `{"acao": "perguntar", "pergunta": "<texto>", "sessao_id": "api"}` (`sessao_id` opcional). CLI: `main.py perguntar --sessao <id> "<pergunta>"` |
| **Processamento** | assistente com as seis tools de [TOOLS.md](TOOLS.md) e memória por sessão (a conversa vira memória pesquisável em sessões seguintes) |
| **Output (`done`)** | `{"resposta": RespostaFinanceira, "log": "<caminho>"}`, com `RespostaFinanceira = {resposta, valores_citados: [{descricao, valor, ferramenta}], fontes_conhecimento: [str]}` |
| **Erros** | `error` quando o LLM falha em todos os provedores; mês sem dados não é erro: a resposta diz quais meses existem |
| **Exemplo** | `../integration/exemplos/agent1_run_perguntar_request.json` → `../integration/exemplos/agent1_status_perguntar_done.json` |

## `diagnosticar` — diagnóstico mensal em quatro etapas

| | |
|---|---|
| **Input** | `{"acao": "diagnosticar", "mes": "AAAA-MM"}` (`422` se o mês não seguir o padrão). CLI: `main.py diagnosticar --mes 2024-04` |
| **Processamento** | 1. levantamento em Python (totais, categorias, comparação com o mês anterior, atípicas); 2. LLM aponta até cinco pontos de atenção; 3. RAG busca trechos do guia e o LLM confronta cada ponto; 4. LLM escreve resumo e até quatro recomendações |
| **Output (`done`)** | `{"diagnostico": DiagnosticoMensal, "total_mes": TotalMes, "gastos_por_categoria": [GastoCategoria], "log": "<caminho>"}` |
| **Schemas** | `DiagnosticoMensal = {mes, resumo, avaliacoes: [{assunto, situacao, trecho_guia, explicacao}], recomendacoes: [{prioridade, acao, justificativa}]}`; `situacao` ∈ `dentro do recomendado`, `fora do recomendado`, `sem referência no guia`. `TotalMes` e `GastoCategoria` em [TOOLS.md](TOOLS.md) |
| **Garantia** | `total_mes` e `gastos_por_categoria` vêm do levantamento em Python, não do texto do LLM |
| **Erros** | `error` com `ValueError: Não há transações para 2023-01. Meses disponíveis: 2024-03, 2024-04.` (exemplo em `../integration/exemplos/agent1_status_error.json`); falha do LLM |

Contrato HTTP completo, com exemplos reais: `../integration/contrato_api.md`.
