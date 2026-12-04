# Como o sistema funciona, passo a passo

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

Este documento acompanha um pedido do começo ao fim, no estado atual do projeto (TP5). Ele substitui, para o
sistema completo, o [`agent1/spec/fluxo_de_execucao.md`](../agent1/spec/fluxo_de_execucao.md), que descreve só o
agente do TP1 e fica como registro histórico.

## A ideia em uma frase

O usuário manda um extrato e uma meta. O **n8n** pede ao **agente 1** um diagnóstico do mês e ao **agente 2** um
plano para a meta, e um terceiro LLM, dentro do n8n, escreve o relatório final. **Toda conta é feita em Python.**
Os LLMs só classificam, escolhem e redigem.

## As peças

| Peça | Onde roda | O que faz |
|---|---|---|
| n8n | Docker, porta 5678 | Recebe o pedido, chama os agentes, espera os resultados, monta o relatório, avisa falhas |
| Agente 1 — Finanças | Python/FastAPI, porta 8001 | Importa o CSV para um SQLite, classifica as transações, responde perguntas, gera o diagnóstico |
| Agente 2 — Planejador | Python/FastAPI, porta 8002 | Recebe a meta e os gastos do mês, propõe cortes e projeta o acumulado |
| Gemini (Google AI Studio) | nuvem | Modelo principal de todos os agentes; Gemma (OpenRouter) é reserva dos que não usam tools |

Para a apresentação final, as três peças locais sobem juntas com Docker Compose; veja a seção "Rodar com Docker
Compose" do README.

Os dois agentes **não se conhecem**: não compartilham código nem banco e não se chamam. Quem liga um ao outro é o
n8n.

```text
Pedido (webhook)
   │
   ├─ tem CSV? ──► Agente 1: importar ─────────────┐
   │                                              ▼
   └────────────────────────────────► Agente 1: diagnosticar o mês
                                                  │
                         sem meta ◄── Roteamento ──► com meta ──► Agente 2: planejar
                            │                                          │
                            └──────────────► Juntar diagnóstico e plano ◄┘
                                                  │
                                    Redator (Gemini no n8n) ──► Resposta
```

## Passo 0 — Como os agentes conversam com o n8n

Os dois agentes seguem o mesmo contrato ([`integration/contrato_api.md`](../integration/contrato_api.md)):

1. `POST /run` com o pedido → responde na hora `202 {task_id, status: "pending"}`. O trabalho segue em segundo
   plano, porque uma chamada ao LLM pode levar de segundos a minutos.
2. `GET /status/{task_id}` → `pending` enquanto trabalha, e depois `done` com o `resultado` ou `error` com o motivo.
3. O n8n repete o `GET` a cada 5 s, até 120 vezes (`POLLING_INTERVALO_S` e `POLLING_TENTATIVAS` em
   `workflows/n8n.env`).

As tarefas ficam na memória do serviço e são executadas **uma de cada vez** (`api/tarefas.py`). Se o serviço for
reiniciado, as tarefas se perdem, mas o banco SQLite continua salvo.

## Passo 1 — O pedido chega ao n8n

`POST http://localhost:5678/webhook/tp5-pipeline` com:

```json
{"mes": "2024-05", "meta": {"valor": 6000, "prazo": "2024-12"}, "csv": "<conteúdo do extrato>"}
```

`meta` e `csv` são opcionais. O nó **Entrada** normaliza os três campos, tanto para o webhook quanto para o
gatilho manual, que usa dados de demonstração.

## Passo 2 — Importar o extrato (agente 1, só se houver CSV)

O n8n chama o sub-workflow **TP5 — Executar tarefa em agente** com `{"acao": "importar", "csv": ...}`. Esse
sub-workflow é o mesmo "POST + espera" usado em todo o pipeline. Dentro do agente 1 (`agent/importacao.py`):

1. **Python lê o CSV** (`database.importar_csv`): data, descrição, valor e tipo. As descrições são *sanitizadas*
   contra prompt injection: caracteres de controle são removidos, espaços em excesso são compactados e o texto é
   cortado em 120 caracteres. Transações repetidas são ignoradas.
2. **O LLM só classifica**: recebe as transações sem categoria e devolve, para cada uma, uma das 9 categorias
   fixas e uma justificativa, no schema `ClassificacaoTransacao`.
3. O que o modelo não devolver ganha uma segunda tentativa. Se continuar sem resposta, vira `Não identificado`.
4. As categorias vão para o SQLite (`data/`).

Se a importação falhar, o pipeline para aqui e responde com a rota `falha`.

## Passo 3 — Diagnosticar o mês (agente 1)

`POST :8001/run {"acao": "diagnosticar", "mes": "2024-05"}`. É uma **cadeia de 4 etapas** (prompt chaining
*least-to-most*, `agent/diagnostico.py`):

| Etapa | Quem faz | O quê |
|---|---|---|
| 1. Levantamento | **Python**, sem LLM | Total do mês (renda, gasto, saldo), gasto por categoria, comparação com o mês anterior e transações atípicas (valor maior que 10× a média das outras da mesma categoria) |
| 2. Pontos de atenção | LLM | Olha o levantamento e escolhe o que merece atenção |
| 3. Confronto com o guia | RAG + LLM | Para cada ponto, busca os 2 trechos mais parecidos de `knowledge/guia_orcamento.md` (embeddings do Gemini e similaridade de cosseno) e avalia: dentro do recomendado, fora do recomendado ou sem referência no guia |
| 4. Recomendações | LLM | Escreve o resumo e as recomendações priorizadas (`DiagnosticoMensal`) |

O resultado traz o diagnóstico e também `total_mes` e `gastos_por_categoria`, **já no formato que o agente 2
aceita**. O n8n repassa esses campos sem transformar nada.

## Passo 4 — Roteamento

| Situação | Rota |
|---|---|
| O agente 1 terminou em `error` ou o tempo esgotou | `falha` |
| O pedido não tem meta | `so_diagnostico` |
| Tem meta | segue para o agente 2 |

## Passo 5 — Planejar a meta (agente 2)

O n8n monta o pedido com `meta`, `mes_referencia`, `total_mes` e `gastos_por_categoria` e chama `POST :8002/run`.
Dentro do agente 2 (`planner/`):

1. O LLM chama a tool `calcular_necessidade_da_meta` (Python): quantos meses faltam, quanto guardar por mês,
   quanto a sobra atual já cobre e quanto falta cobrir com cortes.
2. O LLM **escolhe onde cortar**, seguindo a prioridade Lazer/Compras/Assinaturas → Alimentação/Transporte →
   Moradia/Saúde/Educação, e testa a escolha com a tool `simular_cortes` (Python), que devolve a projeção mês a
   mês e o mês em que a meta é atingida.
3. O LLM devolve só a **proposta** (cortes + resumo, `PropostaDePlano`).
4. `montar_plano` **recalcula todos os números** em Python a partir dos cortes propostos. Se o LLM propuser algo
   inválido, como uma categoria inexistente ou um corte maior que o gasto, a tarefa termina em `error`: o plano
   nunca sai com um número errado.

Se o agente 2 falhar, o pipeline **não cai**: o relatório sai com o diagnóstico e o motivo (`diagnostico_sem_plano`).

## Passo 6 — Redigir o relatório (n8n)

O nó **Redator do relatório** é um Agent node do n8n com Gemini. Ele recebe o diagnóstico e o plano e escreve o
texto final. Se precisar de um dado que não está ali (por exemplo, o gasto de uma categoria em outro mês), usa a
tool `consultar_agente_financas`, que chama o agente 1 com `{"acao": "perguntar", ...}` (passo 8).

Se o redator falhar, a resposta sai com `relatorio: null`, mas mantém o diagnóstico e o plano.

## Passo 7 — Resposta e tratamento de erros

O webhook devolve `{mes, rota, relatorio, diagnostico, plano, erro}`.

Falhas **operacionais** (agente fora do ar, tempo esgotado, erro interno) passam por um *Stop and Error*. Ele aciona
o workflow **TP5 — Tratamento de erros**, que avisa no Telegram e grava uma linha em
`~/.n8n-files/notificacoes.jsonl`, uma vez por incidente. Erros do **pedido** (mês sem dados, meta inválida) só
voltam na resposta, sem notificação.

## Passo 8 — Fazer uma pergunta livre (agente 1)

É o caminho das "perguntas de exemplo" da apresentação. Hoje ele é acessado pela CLI
(`main.py perguntar --sessao <id> "<pergunta>"`), pelo `POST :8001/run {"acao": "perguntar", "pergunta", "sessao_id"}`
ou pela tool do redator (`agent/consulta.py`):

1. O assistente recebe a pergunta e decide quais **tools** chamar. Todas calculam em Python a partir do SQLite:
   `gasto_total_mes`, `gastos_por_categoria`, `comparar_meses`, `transacoes_atipicas`, `listar_transacoes`. Para
   perguntas conceituais, usa `buscar_conhecimento` (RAG no guia de orçamento e nas memórias de conversas
   anteriores).
2. A conversa fica numa **sessão** (`SQLiteSession`): o assistente lembra das perguntas anteriores com o mesmo
   `sessao_id`.
3. A resposta sai no schema `RespostaFinanceira`: o texto, mais **cada número citado com a tool de origem**
   (`valores_citados`) e as fontes do guia usadas.
4. A pergunta e a resposta viram uma memória de longo prazo (embedding salvo no SQLite).

Exemplos:
- **Estruturada** (dados do SQLite): "Quanto gastei com Alimentação em abril de 2024?" → R$ 2.853,25, via
  `gastos_por_categoria`.
- **Não estruturada** (guia em markdown, RAG): "Quanto da renda o guia recomenda gastar com moradia?" → até 30%,
  via `buscar_conhecimento`.

## O que acontece quando o LLM falha

Em todos os agentes, `runner.py` tenta os modelos em sequência: primeiro a lista `GEMINI_MODELS` e depois, nos
agentes sem tools, o Gemma pelo OpenRouter. Cada tentativa que falha é desfeita na sessão, para não deixar
histórico pela metade. Se todas falharem, a tarefa termina em `error` com o relatório de cada tentativa, e um log é
salvo.

## Onde ficam as evidências

Toda execução gera um log em Markdown com instructions, entradas, saídas, provedor e modelo:
`agent1/prompts/outputs/` e `agent2/prompts/outputs/`. Os testes regressivos do pipeline ficam em
`tests/resultados/`.
