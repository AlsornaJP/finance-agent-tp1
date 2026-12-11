# Roteiro do vídeo — TP3 (cerca de 3 min)

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

**Antes de gravar:** n8n no ar, `agent1` rodando na porta 8001 e `agent2` na 8002, e uma execução do
workflow "TP3 — Diagnóstico mensal via Agente 1" já concluída no n8n.
Os comandos usam caminhos relativos ao repositório: abra o terminal da gravação na raiz dele
(`cd ~/Documents/AntigravityProjects/finance-agent-pb`).

## 1. Visão geral (0:00–0:20)

**Tela:** árvore do repositório, destacando `agent1/`, `agent2/` e `workflows/`.

**Fala:** "No TP3, o agente de finanças do TP1 e do TP2 virou um serviço com API, e criei um segundo agente,
o planejador de metas. Os dois são projetos independentes, cada um com sua API, e nenhum chama o outro: quem
liga os dois é o n8n."

## 2. Agente 1 como serviço (0:20–1:10)

**Tela:** terminal com os comandos abaixo, mostrando a resposta de cada um. O primeiro mostra o 202 com o `task_id`
e guarda o id em `$ID`. A resposta leva cerca de 20 s: se o status vier `pending`, repita o segundo comando.

```
ID=$(curl -s -w '\n' -X POST localhost:8001/run -H 'Content-Type: application/json' -d '{"acao":"perguntar","pergunta":"Quanto gastei com alimentação em março de 2024?"}' | tee /dev/stderr | python3 -c 'import sys,json;print(json.load(sys.stdin)["task_id"])')
curl -s -w '\n' localhost:8001/status/$ID
```

**Fala:** "O `POST /run` responde 202 na hora, com um `task_id`, e o agente trabalha em segundo plano. Consultando
o `/status`, a tarefa passa de `pending` para `done`. A resposta traz a lista `valores_citados`, que liga cada
número do texto à ferramenta que o calculou, e assim mantém a rastreabilidade do TP2."

## 3. Agente 2, o planejador de metas (1:10–1:50)

**Tela:** o arquivo `integration/exemplos/agent2_run_request.json` aberto rapidamente; depois, o terminal.

```
ID=$(curl -s -w '\n' -X POST localhost:8002/run -H 'Content-Type: application/json' -d @integration/exemplos/agent2_run_request.json | tee /dev/stderr | python3 -c 'import sys,json;print(json.load(sys.stdin)["task_id"])')
curl -s -w '\n' localhost:8002/status/$ID
```

**Fala:** "O pedido do agente 2 é o diagnóstico do agente 1: abril de 2024 fechou com saldo de menos R$ 1.073,35,
e a meta é guardar R$ 1.200 até dezembro. O LLM decide em quais categorias cortar; as contas ficam com as tools
e com um recálculo em código. Então, se o modelo errar um número, o resultado vira `error`, e não um plano
errado."

## 4. Integração com o n8n (1:50–2:30)

**Tela:** n8n, execução concluída do workflow TP3, clicando nos nós em ordem: `POST run` → `Aguardar` →
`GET status` → `Ainda pendente?` → `Resultado do agente 1`.

**Fala:** "Este é o primeiro workflow: o n8n pede ao agente 1 o diagnóstico de abril de 2024, espera 15 segundos, consulta o status
e repete enquanto a tarefa estiver pendente. O último nó tem o diagnóstico pronto. No TP4, esse mesmo padrão
encadeia os dois agentes."

## 5. Avaliação (2:30–3:00)

**Tela:** `evaluation/avaliacao_final.md`, rolando da tabela "Variantes testadas" até "Segundo ciclo de revisão".

**Fala:** "As variantes de prompt foram comparadas por um critério objetivo: números corretos e rastreáveis. No
TP3, a v1 do planejador acertava as contas, mas mostrava os valores em formato de código. A v2 mudou só o
formato de saída, passou a escrever os valores em reais e foi a versão adotada."

## Depois de gravar

Publicado no YouTube: <https://youtu.be/iV3jK6Ob0gc>.
