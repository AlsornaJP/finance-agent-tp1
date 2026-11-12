# TP4 — Orquestração dos dois agentes no n8n e especificação formal por agente

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5 · **Projeto de Bloco — Agentes Inteligentes**
**Repositório:** <https://github.com/AlsornaJP/finance-agent-tp1>
**Vídeo:** _(link a preencher depois da gravação)_

## 1. Introdução

Até o TP3, o projeto tinha dois agentes independentes expostos como serviços REST: o **agente 1** (finanças
pessoais: importa extratos, responde perguntas e diagnostica o mês) e o **agente 2** (planejador de metas de
poupança). O n8n só chamava o agente 1.

O TP4 faz duas coisas:

1. o n8n vira o **orquestrador real** dos dois agentes, com ciclo assíncrono completo (submissão, polling,
   roteamento, Merge), um **sub-workflow** reutilizável e um **Agent node** que redige o relatório final;
2. cada agente ganha uma **especificação formal para o Claude Code**: `settings.json` com permissões, hooks
   verificáveis, uma skill e um subagente, além do `CLAUDE.md` atualizado com o mapeamento de requisitos.

Os agentes continuam sem se conhecer. Nenhuma linha de `agent1/agent/`, `agent1/api/`, `agent2/planner/` ou
`agent2/api/` mudou neste TP: tudo o que o n8n precisava já estava nos contratos do TP3.

| Pasta | O que mudou no TP4 |
|---|---|
| `agent1/` | `.claude/` (settings, 2 hooks, skill `nova-tool-financeira`, subagente `auditor-de-invariantes`), `CLAUDE.md`, extratos de maio e junho de 2024, testes novos |
| `agent2/` | `.claude/` (settings, 2 hooks, skill `nova-versao-do-prompt`, subagente `auditor-de-invariantes`), `CLAUDE.md`, testes novos |
| `workflows/` | `tp4_pipeline_principal.json` e `tp4_subworkflow_executar_tarefa.json` (o do TP3 ficou intacto) |
| `integration/` | seção de orquestração no `contrato_api.md` e a resposta real em `exemplos/tp4_pipeline_resposta.json` |
| `docs/tp4/` | resultado das auditorias de consistência feitas pelos subagentes |

## 2. Ambiente e uso do Claude Code

O Claude Code roda no terminal integrado do Antigravity, sobre o mesmo repositório aberto no editor. Neste TP
ele foi usado em três papéis:

| Papel | Como |
|---|---|
| Implementação a partir de plano | enunciado e decisões em `docs/superpowers/specs/2026-11-12-tp4-design.md`; plano em tarefas com teste antes do código em `docs/superpowers/plans/2026-11-12-tp4.md` |
| Construção dos workflows | pelo **MCP do n8n** conectado ao Claude Code: leitura da referência do SDK e dos tipos de cada nó, validação, criação, testes com *pin data*, execuções reais e export pelo CLI do n8n |
| Criação e revisão das configurações de cada agente | `settings.json`, hooks, skills e subagentes escritos com testes que validam o formato (`tests/test_claude_config.py`) e o comportamento (`tests/test_hooks.py`); validação final rodando o Claude Code **de dentro de cada agente** (`claude -p`), que é onde essas configurações valem |

Como a configuração do Claude Code é por projeto, cada agente é aberto separadamente:
`cd agent1 && claude` ou `cd agent2 && claude`. Aberto na raiz, nenhum dos dois `.claude/` é carregado. Isso
reforça a independência pedida desde o TP3.

![Antigravity com o Claude Code no terminal integrado](capturas/tp4_antigravity_claude_code.png)

## 3. Orquestração no n8n

### 3.1 Fluxo do workflow principal

`TP4 — Pipeline finanças → metas` (30 nós e uma nota):

```text
Iniciar (manual) → Dados de demonstração ┐
Receber pedido (webhook POST /tp4-pipeline) ┴→ Entrada {mes, meta?, csv?}
   → Tem CSV? ─ sim → Importar extrato (sub-workflow) → Importação concluída? ─ não → Falha na importação
        │ não                                                    │ sim
        └──────────────→ Diagnosticar (POST :8001/run) ←─────────┘
                          → Diagnóstico aceito? ─ não (422 ou sem resposta) → Falha no agente 1
                          → Aguardar 5 s → Status agente 1 (GET /status) → Ainda pendente? ─ sim ⟲
                          → Roteamento
                               ├ status ≠ done ............ Falha no agente 1
                               ├ sem meta ................. Contexto do relatório
                               └ com meta ─┬ Diagnóstico do agente 1 ─────────────────→ Merge (entrada 0)
                                           └ Pedido do agente 2 → Planejar (POST :8002/run)
                                               → Pedido aceito (202)? ─ não → Falha no agente 2 ─→ Merge (entrada 1)
                                               → Aguardar 5 s → Status agente 2 → Ainda pendente? ─ sim ⟲
                                               → Plano concluído? ─ sim → Merge (entrada 1) │ não → Falha no agente 2
   Merge (por posição) → Contexto do relatório → Redator do relatório (Agent node) → Relatório final
                                                     ├ modelo: Gemini (gemini-3.5-flash-lite)
                                                     └ tool: consultar_agente_financas (sub-workflow)
```

![Workflow principal no n8n](capturas/tp4_n8n_principal.png)

### 3.2 Ciclo assíncrono

- **Submissão:** HTTP Request `POST /run` com `Content-Type: application/json`; o corpo do agente 1 é
  `{"acao": "diagnosticar", "mes"}` e o do agente 2 é o `PedidoPlano` montado no n8n.
- **Polling:** `Wait` de 5 s → `GET /status/{task_id}` → `IF` "ainda pendente?" volta ao `Wait`. O mesmo `IF`
  limita o laço a 120 consultas (10 min) usando `$runIndex`, e uma tarefa que nunca sai de `pending` cai no
  ramo de falha com "tempo esgotado".
- **Erros HTTP e de rede:** os nós HTTP usam "nunca falhar", então um **422** ou um **404** vira dado e é
  roteado, em vez de derrubar a execução. Os nós HTTP, o sub-workflow de importação e o Agent node também têm
  saída de erro (`continueErrorOutput`) ligada ao ramo de falha da etapa, para cobrir serviço fora do ar ou
  falha do LLM. Casos verificados: `mes: "maio"` → 422 do agente 1 (execução 14); 404 no status dos dois
  agentes (execuções 15 e 16, com *pin data*); agente 1 desligado → `ECONNREFUSED` (execução 17). Todos
  terminam em `rota: falha` ou `diagnostico_sem_plano` com a mensagem, e o webhook nunca responde vazio.
  Esse tratamento no workflow principal foi acrescentado depois da revisão final; antes dela, só o sub-workflow
  tratava esses casos.

### 3.3 Roteamento: quando cada agente é acionado

| Situação | Agente 1 | Agente 2 | Rota de saída |
|---|---|---|---|
| Pedido com `csv` | `importar` e depois `diagnosticar` | conforme as linhas abaixo | — |
| Diagnóstico terminou `error` (ex.: mês sem dados) ou esgotou o tempo | sim | **não** | `falha` (etapa e mensagem do agente) |
| Diagnóstico `done`, sem `meta` | sim | **não** | `so_diagnostico` |
| Diagnóstico `done`, com `meta` | sim | sim | `diagnostico_e_plano` |
| Agente 2 recusou (422), falhou ou esgotou o tempo | sim | tentado | `diagnostico_sem_plano` (diagnóstico + motivo) |

**Como os outputs se relacionam:** a saída do agente 1 alimenta o agente 2 sem transformação numérica.
`total_mes` e `gastos_por_categoria` do diagnóstico viram o corpo do agente 2, ao lado da `meta` e de
`mes_referencia = mes`. O agente 2 aceita os campos extras do agente 1 (`quantidade_transacoes`, percentuais)
e os ignora. Nenhum nó do n8n faz contas: ele só escolhe o caminho e repassa os números.

### 3.4 Merge e próximo nó

`Juntar diagnóstico e plano` (Merge por posição) recebe o diagnóstico na entrada 0 e, na entrada 1, a
resposta do agente 2, seja o plano ou a falha. `Contexto do relatório` normaliza as três rotas que chegam ao
redator num formato único `{mes, rota, diagnostico, plano, erro}`. Ligar a falha do agente 2 ao Merge foi uma
correção feita durante os testes: antes, uma recusa do agente 2 deixava o Merge vazio como último nó, e o
webhook respondia em branco.

### 3.5 Execução real

Execução 11, pelo webhook, com o extrato novo de maio de 2024 e meta de R$ 6.000,00 até 2024-12. Durou 22 s,
passando por importar → diagnosticar → planejar → Merge → redator. Resposta completa em
`integration/exemplos/tp4_pipeline_resposta.json`; logs dos agentes em `agent1/prompts/outputs/` e
`agent2/prompts/outputs/`.

| Etapa | Resultado |
|---|---|
| Importação | `meses_disponiveis` passou a incluir `2024-05` |
| Diagnóstico (agente 1) | renda R$ 5.300,00; gasto R$ 3.045,95; saldo R$ 2.254,05; Moradia em 30,93% da renda, acima dos 30% do guia |
| Plano (agente 2) | viável sem cortes: economia necessária R$ 857,15/mês, sobra atual R$ 2.254,05, acumulado de R$ 15.778,35 em 2024-12 |
| Relatório (Agent node) | três seções; todos os valores citados aparecem na entrada (nenhum número novo) |

A primeira tentativa (execução 9) mostrou o valor do ramo de falha e dos logs: o pipeline todo rodou, mas o
Agent node falhou porque o modelo `gemini-2.5-flash` não está mais disponível para contas novas. A correção
foi usar no redator o mesmo modelo dos agentes (`gemini-3.5-flash-lite`).

Rotas verificadas sem LLM: mês sem dados (execução 4, agentes reais, rota `falha`) e, com *pin data*, 422 do
agente 2 (`diagnostico_sem_plano`), plano concluído (`diagnostico_e_plano`) e pedido sem meta
(`so_diagnostico`).

![Execução ponta a ponta no n8n](capturas/tp4_n8n_execucao.png)

## 4. Componentes do pipeline n8n

| Componente | Tipo | Responsabilidade | Conexões |
|---|---|---|---|
| `TP4 — Pipeline finanças → metas` | workflow principal | recebe o pedido, decide quais agentes acionar, repassa dados, trata falhas, entrega o relatório | chama o sub-workflow (importação) e usa-o como tool |
| `TP4 — Executar tarefa em agente` | **sub-workflow** | dado `base_url` e `corpo`, faz `POST /run` + polling e devolve `{task_id, status, resultado, erro}`; 422, 404 e tempo esgotado viram `status: "error"` com mensagem | chamado pelo nó `Importar extrato`, pela tool do Agent node e, sozinho, pelo gatilho `Testar sozinho` |
| `Redator do relatório` | **Agent node** | redige o relatório em Markdown usando só os números recebidos | modelo e tool abaixo |
| `Gemini (modelo do redator)` | **LLM node** (Google Gemini Chat Model) | modelo do Agent node, temperatura 0,2 | credencial do n8n |
| `consultar_agente_financas` | **tool** (Call n8n Workflow Tool) | permite ao redator fazer uma pergunta ao agente 1 (`acao: "perguntar"`) se faltar um dado; o argumento `pergunta` vem de `$fromAI` | executa o sub-workflow com `base_url = http://local:8001` |

O sub-workflow foi executado de forma isolada contra os agentes reais pelo gatilho `Testar sozinho`. Com
`diagnosticar 2023-01` no agente 1, voltou `status: "error"` com a mensagem do agente (execução 2); com corpo
vazio no agente 2, voltou "Tarefa recusada" com o 422 (execução 3).

![Sub-workflow](capturas/tp4_n8n_subworkflow.png)

**Por que o Agent node não quebra a regra "o LLM nunca calcula":** ele só redige. A *system message* proíbe
contas, e todos os números do relatório vêm do diagnóstico, do plano ou da tool, que por sua vez chama o
agente 1, que calcula em Python.

## 5. Contratos formais por agente

Cada agente tem três camadas de contrato:

1. **API** (TP3, inalterada): `POST /run` → 202, `GET /status/{task_id}`, `GET /health` (`integration/contrato_api.md`);
2. **`CLAUDE.md`**: invariantes, escopo, estrutura, comandos e mapeamento de requisitos;
3. **`.claude/settings.json`**: o que o Claude Code pode fazer dentro do projeto, com hooks que automatizam
   as convenções.

### 5.1 Permissões

| Regra | Agente 1 | Agente 2 | Decisão |
|---|---|---|---|
| `allow` | `pytest`, `uv sync`, `git status/diff/log`, ler o projeto, editar `agent/`, `api/`, `tests/`, `prompts/` | idem, editando `planner/`, `api/`, `tests/` | o ciclo normal (editar, testar, olhar o diff) não deve interromper |
| `ask` | `git commit`, `git push`, `uvicorn`, `uv add`, editar `CLAUDE.md`, `knowledge/`, `evaluation/` | `git commit`, `git push`, `uvicorn`, `uv add`, editar `CLAUDE.md` e `prompts/` | mudam contrato, base do RAG, avaliação registrada, dependências ou o que sai da máquina |
| `deny` | ler/editar `.env`, ler/editar `data/`, editar `uv.lock`, ler/editar `../agent2/**`, `rm -rf`, `git push --force` | ler/editar `.env`, editar `uv.lock`, ler/editar `../agent1/**`, `rm -rf`, `git push --force` | segredos, banco com dados pessoais, arquivo gerado, **independência entre agentes**, ações irreversíveis |

No agente 2, editar `prompts/` pede confirmação porque o prompt em uso é contrato: muda o texto que o `/run`
devolve. No agente 1, `prompts/` está liberado porque ali ficam documentação e logs, e o texto das
instructions vive em `agent/prompts.py`, coberto por teste.

### 5.2 Hooks

| Hook | Agente | Comportamento esperado | Como verificar |
|---|---|---|---|
| `PreToolUse` em `Bash` → `confirmar_llm_real.py` | 1 e 2 (padrões próprios) | se o comando executa o LLM de verdade (agente 1: `main.py importar/perguntar/diagnosticar`, `evaluation/avaliar_*`, `curl … /run`; agente 2: `curl … /run`, `planejar(`), devolve `permissionDecision: "ask"` com o motivo; nos demais, não faz nada | `tests/test_hooks.py` (casos que pedem confirmação e casos liberados, inclusive entrada vazia ou inválida); execução real em `entrega/capturas/tp4_hook_pre_agent1.json` |
| `PostToolUse` em `Edit\|Write` → `testes_apos_edicao.py` | 1 e 2 | depois de editar um `.py` do próprio agente, roda `pytest -q -x`; se falhar, devolve as últimas 40 linhas ao Claude (exit 2) para corrigir antes de seguir; ignora Markdown, JSON e arquivos de fora do agente | `tests/test_hooks.py` (comando de teste substituído por `true`/`false` via `HOOK_COMANDO_TESTES`) |

O primeiro hook automatiza um invariante que até o TP3 era só texto no `CLAUDE.md`: "execução real de LLM
fora do ciclo de desenvolvimento". Na verificação real, o Claude Code foi aberto em `agent1/` com
`claude -p "Rode … main.py diagnosticar --mes 2023-01"`. O comando não rodou, e a resposta do Claude e o campo
`permission_denials` da captura trazem o texto exato do motivo que o hook devolve, o que mostra que a
confirmação veio do hook.

## 6. Skills e subagentes

| Item | Agente | Arquivo | Para que serve |
|---|---|---|---|
| Skill `nova-tool-financeira` | 1 | `agent1/.claude/skills/nova-tool-financeira/SKILL.md` | receita para acrescentar uma tool sem quebrar invariantes: cálculo em `database.py` com teste primeiro, `@function_tool` com aviso de mês sem dados, registro em `FERRAMENTAS`, instructions, `CLAUDE.md`, e uma lista de verificação final |
| Skill `nova-versao-do-prompt` | 2 | `agent2/.claude/skills/nova-versao-do-prompt/SKILL.md` | receita para criar `planejador_v3.md` a partir de um problema visto num log, mantendo a anatomia de 4 componentes, sem pedir contas ao LLM e registrando o ciclo como no v1 → v2 |
| Subagente `auditor-de-invariantes` | 1 e 2 (um por agente) | `agentN/.claude/agents/auditor-de-invariantes.md` | `model: sonnet`, `tools: Read, Grep, Glob`; confere cada invariante e o `CLAUDE.md` contra o código e devolve só uma tabela `invariante → situação → evidência (arquivo:linha)` |

O frontmatter YAML de skills e subagentes é validado por `tests/test_claude_config.py`: `name` igual à pasta
ou ao arquivo, `description` não vazia, subagente com `model` e `tools` e sem ferramentas de escrita.

**Isolamento de contexto do subagente.** A auditoria lê quase todo o projeto: código, prompts, schemas e
`CLAUDE.md`. Feita na conversa principal, essa leitura ocuparia o contexto de quem está desenvolvendo e
misturaria "auditar" com "corrigir". No subagente:

- a leitura fica no contexto dele, e a conversa principal recebe só a tabela;
- sem `Edit`, `Write` e `Bash`, ele **não consegue alterar** o que audita nem disparar o LLM, então o veredito
  é independente de quem escreveu o código;
- usa `sonnet` porque o trabalho é ler e comparar texto, sem precisar do modelo mais caro.

## 7. Validação de consistência código × especificação

Os `CLAUDE.md` dos dois agentes foram atualizados com o estado do TP4: seção de configuração do Claude Code,
uso pelo n8n, mapeamento de requisitos e "Mudanças do TP4". Em seguida, o subagente de cada projeto auditou o
código contra o próprio `CLAUDE.md`, rodando com `claude -p` de dentro da pasta do agente. Resultados
completos em `docs/tp4/auditoria_agent1.md` e `docs/tp4/auditoria_agent2.md`.

| Agente | Itens conferidos | Resultado | Encaminhamento |
|---|---|---|---|
| 1 | 12 (invariantes, rotas, tools, ações do `/run`, estrutura, hooks) | 11 ok, 1 "violado" | o item marcado é `INSTRUCTIONS_PARTE_5` / `construir_variante_sem_tools`, que pedem soma ao LLM. É o braço de controle "sem tools" da avaliação A/B do TP2, usado só por `evaluation/avaliar_ab.py` para medir esse erro. Não era defeito de código, e sim uma lacuna de documentação: o invariante do `agent1/CLAUDE.md` passou a registrar a exceção |
| 2 | 13 | todos ok | nenhuma divergência; a observação sobre o passo 3 do prompt ("cortes que somem pelo menos…") já é coberta pela validação com `simular_cortes` e pelo recálculo em `montar_plano` |

O caso do agente 1 mostra para que serve o auditor isolado. A exceção existia desde o TP2, mas o
`CLAUDE.md` afirmava a regra sem ressalva. Um Claude Code novo lendo esse arquivo poderia tanto "corrigir" o
braço de controle da avaliação quanto reaproveitá-lo num fluxo de produção.

## 8. Mapeamento de requisitos

O mapeamento completo, com arquivo e teste de cada item, está no `CLAUDE.md` de cada agente (seção
"Mapeamento de requisitos → implementação"). Em resumo:

| Agente | Requisitos iniciais | Situação |
|---|---|---|
| 1 | RF1 classificar · RF2 total por categoria · RF3 anomalias · RF4 comparação mensal (`agent1/spec/TP1_spec_partes_1_2.md`) | os quatro implementados e testados; RF2, que falhava no TP1 com o LLM somando, passou a ser calculado em Python no TP2 |
| 1 | restrições do TP1 (CSV bruto ao LLM, só OpenRouter) | **revistas**: leitura determinística do CSV e Gemini como primeira opção, decisões registradas na nota pós-implementação da spec |
| 2 | viabilidade, cortes, projeção, validações de entrada, aceitar a saída do agente 1, números só da simulação (`docs/superpowers/specs/2026-10-19-tp3-design.md`) | todos implementados e testados; integração confirmada na execução 11 do n8n |
| 1 e 2 | TP4: permissões, hooks, skill, subagente | `.claude/` + `tests/test_hooks.py` + `tests/test_claude_config.py` |

| Enunciado do TP4 | Onde |
|---|---|
| HTTP nodes `POST /run` com body e headers | `Diagnosticar (POST /run agente 1)`, `Planejar (POST /run agente 2)`, `Enviar tarefa (POST /run)` |
| Polling em `GET /status/{task_id}` | laços `Aguardar → Status → Ainda pendente?` nos dois agentes e no sub-workflow |
| Roteamento entre os agentes | `Tem CSV?`, `Roteamento`, `Pedido aceito (202)?`, `Plano concluído?` (seção 3.3) |
| Merge e fluxo para o próximo nó | `Juntar diagnóstico e plano` → `Contexto do relatório` → `Redator` |
| Workflow exportado em JSON | `workflows/tp4_pipeline_principal.json`, `workflows/tp4_subworkflow_executar_tarefa.json` |
| `settings.json` com allow/deny/ask | `agent1/.claude/settings.json`, `agent2/.claude/settings.json` |
| Hook verificável | `confirmar_llm_real.py` e `testes_apos_edicao.py` nos dois agentes, com testes |
| `SKILL.md` com frontmatter válido | uma skill por agente |
| Subagente com `name`, `model`, `tools` | `auditor-de-invariantes` nos dois agentes |
| Agent node + LLM node + tool | `Redator do relatório` + `Gemini` + `consultar_agente_financas` |
| Sub-workflow chamável isoladamente | `TP4 — Executar tarefa em agente` (gatilho `Testar sozinho`) |
| `CLAUDE.md` atualizados e validados | `agent1/CLAUDE.md`, `agent2/CLAUDE.md`, `docs/tp4/` |

## 9. Extratos novos e testes

Para exercitar as duas saídas do agente 2 e a rota de importação, foram criados
`agent1/samples/extrato_2024_05.csv` (renda extra, sobra de R$ 2.254,05) e
`agent1/samples/extrato_2024_06.csv` (compra de R$ 2.899,00, déficit de R$ 1.894,75), com três descrições
novas no gabarito e `tests/test_extratos_extras.py`, cujos totais foram conferidos à mão no CSV.

| Agente | Testes antes do TP4 | Testes agora |
|---|---|---|
| 1 | 84 | 104 |
| 2 | 34 | 47 |

## 10. Decisões técnicas

| Decisão | Justificativa |
|---|---|
| Nenhuma mudança nos agentes | os contratos do TP3 já tinham sido desenhados para o n8n repassar sem transformar |
| HTTP e polling explícitos no principal, e também um sub-workflow genérico | o ciclo assíncrono fica visível no workflow avaliado, e o sub-workflow é reaproveitado na importação e na tool |
| Falha do agente 2 entra no Merge | o usuário recebe o diagnóstico mesmo sem plano, e o webhook nunca responde vazio |
| Agent node só redige | mantém "o LLM nunca calcula" também na camada do n8n |
| Hooks em Python com testes, um conjunto por agente | comportamento verificável sem depender do Claude Code; cópias próprias preservam a independência |
| `ask` (e não `deny`) para LLM real | a execução real é necessária uma vez por entrega; o hook só impede que ela aconteça sem querer |
| Subagente só leitura com `sonnet` | auditoria independente e barata, sem poluir o contexto principal |

## 11. Limitações

- O polling ocupa a execução do n8n enquanto espera; com agentes mais lentos, o ideal seria um callback
  (webhook de retorno) em vez de consultas periódicas.
- As tarefas continuam em memória nos agentes: se um serviço reiniciar no meio, o pipeline termina em falha
  com "tarefa não encontrada" (404), mas não tenta de novo.
- O 404 foi verificado com *pin data*, e não reiniciando um serviço durante uma execução real.
- A tool `consultar_agente_financas` está configurada, mas o redator não precisou dela na execução real (todos
  os dados já estavam na entrada), então o caminho da tool não foi exercitado de ponta a ponta.
- As regras `deny` valem para as ferramentas de arquivo do Claude Code. Um `cat .env` pelo Bash cai na
  confirmação padrão, não no bloqueio, e `Bash(rm -rf:*)` não cobre variações como `rm -fr`.
- As configurações de Claude Code só valem quando ele é aberto dentro da pasta de cada agente.

## 12. Links

- Repositório: <https://github.com/AlsornaJP/finance-agent-tp1>
- Vídeo: _(a preencher)_
