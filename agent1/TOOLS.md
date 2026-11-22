# TOOLS.md — Ferramentas do Agente 1

**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5

Duas superfícies expõem ferramentas deste agente, ambas sobre as mesmas funções de `agent/database.py`:

1. **Tools do assistente** (`agent/tools.py`, `@function_tool` do OpenAI Agents SDK), usadas pelo LLM na
   tarefa `perguntar`.
2. **Servidor MCP** (`mcp_server/`, FastMCP), somente leitura, para clientes MCP como o Claude Code.

Regra comum: nenhuma ferramenta calcula no LLM; todas devolvem dados calculados em Python e nenhuma escreve
transações. As consultas numéricas abrem o banco em modo somente leitura; `buscar_conhecimento` lê guia e
memórias pela conexão comum.

## Tipos de saída compartilhados (`agent/schema.py`)

| Tipo | Campos |
|---|---|
| `TotalMes` | `mes: str`, `total_gasto: float`, `quantidade_transacoes: int`, `renda: float`, `saldo: float` (renda − gasto), `percentual_renda_gasto: float \| null` |
| `GastoCategoria` | `categoria: str`, `valor_total: float`, `quantidade_transacoes: int`, `percentual_do_total: float \| null`, `percentual_da_renda: float \| null` |
| `ComparacaoMensal` | `categoria: str`, `valor_atual: float`, `valor_anterior: float`, `diferenca: float`, `variacao_percentual: float \| null` |
| `TransacaoAtipica` | `data: str`, `descricao: str`, `valor: float`, `categoria: str`, `media_categoria: float`, `razao: float` |
| `Transacao` | `id: int`, `data: str`, `descricao: str`, `valor: float`, `tipo: str` (`entrada` ou `saida`, garantido pelo `CHECK` do banco), `categoria: str \| null` |
| `TrechoRecuperado` | `origem: str`, `texto: str`, `similaridade: float` |

Valores em reais com duas casas; percentuais com duas casas; `razao` com uma casa; `null` quando o
denominador é zero. Saídas ainda sem categoria aparecem como `Pendente de classificação`.

## 1. Tools do assistente

Entrada validada pelo SDK a partir da assinatura; saída é uma string JSON (ou um aviso em texto, que o LLM
repassa ao usuário).

**Aviso de mês** (`aviso_mes_sem_dados`, aplicado antes de toda tool com mês):

| Situação | Retorno em texto |
|---|---|
| formato inválido (`2024/05`) | `Mês inválido: '2024/05'. Use o formato AAAA-MM, por exemplo 2024-04. Meses disponíveis: 2024-03, 2024-04.` |
| mês sem transações | `Não há transações para 2023-01. Meses disponíveis: 2024-03, 2024-04.` |

| Tool | Entrada | Saída (JSON) |
|---|---|---|
| `gasto_total_mes` | `mes: str` (AAAA-MM) | `TotalMes` |
| `gastos_por_categoria` | `mes: str` | `list[GastoCategoria]`, só categorias com gasto, maior primeiro |
| `comparar_meses` | `mes_atual: str`, `mes_anterior: str` | `list[ComparacaoMensal]`, união das categorias dos dois meses |
| `transacoes_atipicas` | `mes: str` | `list[TransacaoAtipica]`: valor > 10× a média das demais saídas da categoria em todos os meses (exige ao menos 2 outras; categoria com média zero é ignorada) |
| `listar_transacoes` | `mes: str`, `categoria: str \| null` | `list[Transacao]` do mês por data, com filtro opcional; categoria fora da lista vira erro devolvido ao LLM |
| `buscar_conhecimento` | `consulta: str` | `list[TrechoRecuperado]` (até 4): trechos do guia de orçamento e memórias de sessões anteriores, por similaridade de embeddings (exige `GOOGLE_API_KEY`) |

## 2. Servidor MCP `agent1-financas`

| Item | Valor |
|---|---|
| Implementação | `mcp_server/servidor.py` (`criar_servidor(banco) -> FastMCP`), schemas em `mcp_server/schemas.py` |
| Biblioteca | SDK oficial `mcp` 1.x (`mcp.server.fastmcp.FastMCP`); fixado em `<2` porque a 2.0 renomeou o FastMCP |
| Transporte | `stdio` |
| Comando | `.venv/bin/python -m mcp_server` (de dentro de `agent1/`) |
| Banco | `AGENT1_BANCO` do ambiente ou `data/financas.db`; se não existir, o processo sai com código 1 e `Banco não encontrado: …` em stderr, sem criar o arquivo |
| Registro no Claude Code | `.mcp.json` (servidor `agent1-financas`); `.claude/settings.json` habilita o servidor (`enabledMcpjsonServers`) e permite `mcp__agent1-financas` |
| Anotações | todas as tools: `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false` |
| Exemplo de cliente | `mcp_server/cliente_exemplo.py`; saída real em `../integration/exemplos/agent1_mcp_stdio.json` |

**Schemas de entrada (Pydantic):**

| Modelo | Campos |
|---|---|
| `EntradaMes` | `mes: str`, `pattern ^\d{4}-(0[1-9]\|1[0-2])$` |
| `EntradaComparacao` | `mes_atual: str`, `mes_anterior: str`, mesmo padrão |

Os argumentos vão aninhados no nome do parâmetro: `{"entrada": {"mes": "2024-05"}}`.

**Tools:**

| Tool | Entrada | Saída estruturada (Pydantic) |
|---|---|---|
| `meses_disponiveis` | — | `SaidaMesesDisponiveis {meses: list[str]}` |
| `gasto_total_mes` | `entrada: EntradaMes` | `TotalMes` |
| `gastos_por_categoria` | `entrada: EntradaMes` | `SaidaGastosPorCategoria {mes, categorias: list[GastoCategoria]}` |
| `comparar_meses` | `entrada: EntradaComparacao` | `SaidaComparacao {mes_atual, mes_anterior, categorias: list[ComparacaoMensal]}` |
| `transacoes_atipicas` | `entrada: EntradaMes` | `SaidaAtipicas {mes, transacoes: list[TransacaoAtipica]}` |

**Erros:** formato inválido é rejeitado pela validação do schema; mês sem dados vira resultado com
`isError: true` e o texto do aviso de mês (com os meses disponíveis).

**Fora do MCP, por decisão:** `listar_transacoes` (descrições individuais são dados pessoais e o canal de
prompt injection) e `buscar_conhecimento` (exige chave de embeddings e lê memórias de conversas).

**Controles de acesso:** banco aberto em modo somente leitura (`conectar_leitura`); caminho do banco fixo
por configuração, nunca argumento de tool; nenhuma tool de escrita. Verificados em `tests/test_mcp_server.py`
(conjunto exato de tools, nenhum argumento de caminho, hash do banco inalterado depois de todas as chamadas,
recusa de banco inexistente) e `tests/test_seguranca.py`.
