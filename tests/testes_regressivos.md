# Testes regressivos do pipeline TP5

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

## Objetivo

Garantir que o workflow `TP5 — Pipeline finanças → metas` continue entregando a mesma rota, os mesmos números
e a mesma decisão de notificar quando algo mudar nos agentes, nos prompts ou no próprio workflow. Os testes
unitários de cada agente (`agent1/tests`, `agent2/tests`) cobrem o código Python sem LLM. Estes cobrem o
sistema integrado: n8n, os dois agentes, o LLM real e o error workflow.

## O que é conferido (e o que não é)

**Conferido:** só o que é determinístico:
- a rota escolhida pelo n8n;
- os números calculados em Python (renda, gasto, saldo, economia necessária, mês em que a meta é atingida);
- o tipo da falha (`entrada` ou `operacional`);
- se o error workflow gravou uma notificação nova em `~/.n8n-files/notificacoes.jsonl`.

**Não conferido:** o texto escrito pelo LLM (resumo, recomendações, relatório), que muda a cada execução. A
qualidade desse texto foi avaliada à parte, em `evaluation/avaliacao_final.md`.

## Como rodar

Pré-requisitos:
- **Agentes no ar:** agente 1 na porta 8001 e agente 2 na 8002.
- **n8n:** container recriado com `workflows/n8n_container.sh` (variáveis do TP5) e os três workflows do TP5
  publicados.
- **Banco do agente 1:** com o mês 2024-05 importado (`agent1/samples/extrato_2024_05.csv`).

```bash
python3 tests/regressivos.py                          # quatro cenários (~1 min, usa o LLM real)
python3 tests/regressivos.py --cenario agente2_fora   # depois de desligar o agente 2
```

Cada rodada grava uma tabela em `tests/resultados/AAAA-MM-DD_HHMMSS.md`. O script sai com código 0 só se
todos os cenários passarem.

## Cenários

| # | Cenário | Input (corpo do webhook) | Output esperado | Notifica? |
|---|---|---|---|---|
| 1 | `mes_sem_dados` | `{"mes": "2023-01"}` | `rota: falha`; `erro` contém "Não há transações para 2023-01"; `tipo_falha: entrada` | não |
| 2 | `so_diagnostico` | `{"mes": "2024-05"}` | `rota: so_diagnostico`; `total_mes` com renda 5300.0, gasto 3045.95, saldo 2254.05; `relatorio` não vazio | não |
| 3 | `diagnostico_e_plano` | `{"mes": "2024-05", "meta": {"valor": 6000, "prazo": "2024-12"}}` | `rota: diagnostico_e_plano`; totais de maio; `plano.viavel: true`; `economia_mensal_necessaria: 857.15`; `mes_em_que_atinge_meta: "2024-08"` | não |
| 4 | `meta_invalida` | `{"mes": "2024-05", "meta": {"valor": 6000, "prazo": "2024-01"}}` | `rota: diagnostico_sem_plano`; `erro` contém "HTTP 422"; totais de maio | não |
| 5 | `agente2_fora` | igual ao 3, com o agente 2 desligado | `rota: diagnostico_sem_plano`; `erro` cita "agente 2"; `tipo_falha: operacional`; totais de maio | **sim** |

Por que estes cinco:
- Os cenários 1 e 4 provam que um erro do pedido do usuário não dispara alarme. A separação entre "mês sem
  dados" e "erro do agente" depende do texto "Não há transações para", e o cenário 1 quebra se esse texto mudar.
- Os cenários 2 e 3 cobrem as duas rotas felizes e fixam os números de maio.
- O cenário 3 também fixa o campo novo do TP5, `mes_em_que_atinge_meta`.
- O cenário 5 prova o caminho Stop and Error → error workflow → Telegram + registro.

## Resultados registrados

| Rodada | Cenários | Resultado | Registro |
|---|---|---|---|
| 2026-11-22 21:05 | 1–4 | 4/4 passaram (5 s, 20 s, 28 s, 20 s) | [`resultados/2026-11-22_210544.md`](resultados/2026-11-22_210544.md) |
| 2026-11-22 21:06 (agente 2 desligado) | 5 | 1/1 passou; notificação gravada e entregue no Telegram | [`resultados/2026-11-22_210626.md`](resultados/2026-11-22_210626.md) |

Cópia das notificações gravadas pelo error workflow nessa sessão: [`resultados/notificacoes_2026-11-22.jsonl`](resultados/notificacoes_2026-11-22.jsonl).

Verificação manual feita antes das rodadas, com o agente 1 desligado: o pipeline respondeu
`rota: falha`, `tipo_falha: operacional`, e o error workflow gravou a notificação e a entregou no Telegram
(execuções 21 e 23 do n8n). A primeira tentativa revelou que a mensagem do Stop and Error chega ao Error
Trigger em `execution.error.messages[0]`, e não em `message`, que guarda o erro HTTP original. O error
workflow foi corrigido para ler as duas.

Na revisão final, uma execução com o agente 1 desligado e um CSV no pedido gerou duas notificações (sub-workflow
e pipeline). O sub-workflow deixou de ter error workflow próprio, e a mesma execução passou a gerar uma só
(execução 37 do n8n). A estrutura dos workflows gerados tem teste próprio:
`agent1/.venv/bin/pytest -q -p no:cacheprovider tests/test_gerar_tp5.py`.
