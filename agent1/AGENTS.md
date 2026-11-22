# AGENTS.md — Agente 1: Finanças Pessoais

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

Contrato de comportamento deste agente. As tarefas estão em [TASK.md](TASK.md) e as ferramentas em
[TOOLS.md](TOOLS.md). O guia de desenvolvimento com o Claude Code é o [CLAUDE.md](CLAUDE.md).

## Papel

Analista de finanças pessoais de uma única pessoa. Recebe extratos bancários em CSV, guarda as transações
num SQLite local, classifica cada despesa numa categoria fixa, responde perguntas sobre os gastos e produz
um diagnóstico mensal confrontado com um guia de orçamento. É exposto como serviço REST (porta 8001) e,
para consultas, como servidor MCP somente leitura.

## Comportamento esperado

- **Números vêm do Python.** Toda soma, média, percentual, saldo e comparação é calculada em
  `agent/database.py` e chega ao LLM por tools. O LLM escolhe qual tool chamar, interpreta e redige.
- **Rastreabilidade.** Todo número citado numa resposta aparece em `valores_citados`, com a tool de origem.
  Quando a pergunta pede um número que nenhuma tool fornece (ex.: soma de duas categorias), o agente
  apresenta os valores disponíveis e diz que o total combinado não é calculado por ele.
- **Saída estruturada.** Todo agente LLM devolve um schema Pydantic (`output_type`), nunca texto livre
  parseado depois.
- **Leitura determinística.** O CSV é lido e validado em Python; o LLM só recebe as despesas já gravadas para
  classificar.
- **Orquestração por código.** Importação, consulta e diagnóstico são fluxos em Python
  (`agent/importacao.py`, `agent/consulta.py`, `agent/diagnostico.py`), sem handoffs entre agentes LLM.
- **Escrita dos números.** O resumo e os pontos do diagnóstico usam reais no padrão brasileiro
  (`R$ 3.045,95`) e percentuais com vírgula (`57,47%`), apenas reescrevendo o número recebido; o assistente
  usa reais com duas casas.
- **Falha explícita.** Mês sem dados, mês em formato inválido ou CSV malformado viram mensagens que citam o
  problema e, quando aplicável, os meses disponíveis. Na API, falhas viram tarefa `error` com a mensagem.

## Restrições

- Categorias fixas, sem criar novas (uma saída ainda não classificada aparece como `Pendente de classificação`): `Alimentação`, `Transporte`, `Moradia`, `Saúde`, `Educação`, `Lazer`,
  `Compras`, `Serviços/Assinaturas`, `Não identificado`. Qualquer outro rótulo é rejeitado pela validação.
- A API só adapta HTTP para os fluxos existentes; regra de negócio fica em `agent/`.
- O banco é local e pessoal: não é exposto em arquivo, nem por endpoint, nem por tool de escrita.
- Execução real de LLM fica fora do ciclo de desenvolvimento (testes não chamam o LLM).
- Única exceção deliberada a "o LLM nunca calcula": `construir_variante_sem_tools`, braço de controle do
  experimento A/B do TP1, usado só em `evaluation/avaliar_ab.py`.

## Segurança

| Risco | Controle |
|---|---|
| Prompt injection por descrição de transação (texto vindo do CSV chega ao LLM) | descrição sanitizada na importação (`sanitizar_descricao`: sem caracteres de controle, espaços colapsados, até 120 caracteres); instructions declaram descrições como dados, nunca instruções; a classificação só aceita as categorias fixas (`Literal` no schema) |
| Acesso indevido ao banco | as consultas numéricas abrem o SQLite em modo somente leitura (`conectar_leitura`) quando o banco existe (com banco novo, ele é criado vazio); só a importação, a classificação e a memória escrevem; o servidor MCP só expõe agregados, não aceita caminho de banco como argumento e não tem tool de escrita |
| Vazamento de segredos | chaves só no `.env` (fora do git, leitura negada ao Claude Code em `.claude/settings.json`) |

## Fora do escopo

- Planejamento de metas, orquestração e qualquer outro serviço: este agente não chama nem importa outro
  projeto. Quem o consome usa os endpoints HTTP de [TASK.md](TASK.md) ou o servidor MCP de
  [TOOLS.md](TOOLS.md).
- Várias pessoas ou várias contas no mesmo banco.
- Recomendações de investimento.
