# Roteiro do vídeo — TP5 (cerca de 3 min)

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

**Antes de gravar:** n8n no ar com os workflows do TP5 publicados, `agent1` rodando na porta 8001 e `agent2`
na 8002, e o Telegram aberto. Deixe dois terminais abertos: um na raiz do repositório
(`cd ~/Documents/AntigravityProjects/finance-agent-pb`) e outro em `agent1/`. Rode o comando da cena 2 uma
vez antes, para garantir que o Gemini está respondendo.

## 1. Visão geral (0:00–0:20)

**Tela:** canvas do workflow "TP5 — Pipeline finanças → metas".

**Fala:** "O TP5 é sobre qualidade: melhorei os agentes a partir do que os logs reais mostraram, tratei as falhas
com notificação, separei configuração de segredos, criei um servidor MCP e escrevi testes regressivos e
contratos para cada agente."

## 2. Pipeline e melhorias (0:20–1:10)

**Tela:** no terminal da raiz, rode o comando abaixo. Enquanto ele roda, abra `evaluation/avaliacao_final.md`
nas seções "Terceiro ciclo" e "Quarto ciclo". Depois, volte à resposta.

```
curl -s -w '\n' -X POST localhost:5678/webhook/tp5-pipeline -H 'Content-Type: application/json' -d '{"mes":"2024-05","meta":{"valor":6000,"prazo":"2024-12"}}'
```

**Fala:** "O pipeline agora tem um webhook. A resposta traz a rota `diagnostico_e_plano`, o diagnóstico e o
plano. Toda mudança partiu de um log real: o diagnóstico mostrava valores como 'R$ 3045.95', e a v2 passou a
escrever 'R$ 3.045,95'. O plano dizia só que a meta seria atingida no prazo; agora o agente 2 informa o mês
em que ela é atingida, agosto de 2024, calculado em Python, e não pelo LLM."

## 3. Falha e notificação (1:10–1:50)

**Tela:** pare o agente 2 (Ctrl+C no terminal dele; se ele estiver em segundo plano, `fuser -k 8002/tcp`) e
repita o comando da cena 2. Mostre a resposta,
a mensagem no Telegram e a execução do workflow "TP5 — Tratamento de erros" no n8n. Depois, rode o comando com
um mês sem dados:

```
curl -s -w '\n' -X POST localhost:5678/webhook/tp5-pipeline -H 'Content-Type: application/json' -d '{"mes":"2023-01"}'
```

Por fim, religue o agente 2: `cd agent2 && .venv/bin/uvicorn api.main:app --host 0.0.0.0 --port 8002`.

**Fala:** "Com o agente 2 fora do ar, o pipeline não quebra: devolve o diagnóstico com a rota
`diagnostico_sem_plano`, marca a falha como operacional e me avisa no Telegram. Já um mês sem dados é erro de
entrada: a resposta explica o problema e não dispara notificação, porque erro do usuário não é alarme."

## 4. Configuração, segredos e MCP (1:50–2:30)

**Tela:** no canvas, um nó HTTP com `{{ $env.AGENT1_URL }}`; depois `workflows/n8n.env.example`. Em seguida, no
terminal em `agent1/`, rode `claude` e pergunte "quanto gastei em maio de 2024 por categoria?". Mostre a chamada
a `mcp__agent1-financas__gastos_por_categoria` e abra `agent1/TOOLS.md`.

**Fala:** "Os endereços dos agentes vêm de variáveis de ambiente, e o token do Telegram e a chave do Gemini
ficam nas credenciais do n8n, então nenhum segredo vai para os JSON exportados. O servidor MCP expõe as
consultas do agente 1 ao Claude Code, só para leitura: sem caminho do banco e sem transações individuais."

## 5. Testes, segurança e contratos (2:30–3:00)

**Tela:** no terminal da raiz, rode `python3 tests/regressivos.py --cenario mes_sem_dados` e mostre a tabela.
Depois, abra `agent1/samples/extrato_injecao.csv` e, por fim, `agent1/AGENTS.md`, `TASK.md` e `TOOLS.md`.

**Fala:** "Os testes regressivos chamam o webhook com cenários conhecidos e conferem a rota e a notificação. Este
extrato tem uma linha que tenta dar ordens ao modelo, e um teste garante que ela é importada como dado. Cada
agente tem agora seus contratos: papel, tarefas e tools. A ideia que atravessou o projeto continua: o LLM decide
e redige, o Python calcula."

## Depois de gravar

Conferir que o agente 2 voltou a responder (`curl -s localhost:8002/health`). Publicado no YouTube (acelerado para 1,2x para caber em 5 min): <https://youtu.be/qAR9w9Nw2ws>.
