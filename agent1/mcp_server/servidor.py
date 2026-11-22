import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations

from agent import database
from agent.schema import TotalMes
from agent.tools import aviso_mes_sem_dados
from mcp_server.schemas import (
    EntradaComparacao,
    EntradaMes,
    SaidaAtipicas,
    SaidaComparacao,
    SaidaGastosPorCategoria,
    SaidaMesesDisponiveis,
)

PASTA_AGENTE = Path(__file__).resolve().parent.parent
SOMENTE_LEITURA = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


def caminho_banco() -> Path:
    return Path(os.environ.get("AGENT1_BANCO") or PASTA_AGENTE / database.CAMINHO_BANCO_PADRAO)


def criar_servidor(banco: Path) -> FastMCP:
    servidor = FastMCP("agent1-financas")

    def exigir_mes_com_dados(mes: str) -> None:
        aviso = aviso_mes_sem_dados(banco, mes)
        if aviso:
            raise ToolError(aviso)

    @servidor.tool(annotations=SOMENTE_LEITURA)
    def meses_disponiveis() -> SaidaMesesDisponiveis:
        """Lista os meses (AAAA-MM) que têm transações importadas."""
        return SaidaMesesDisponiveis(meses=database.meses_disponiveis(banco))

    @servidor.tool(annotations=SOMENTE_LEITURA)
    def gasto_total_mes(entrada: EntradaMes) -> TotalMes:
        """Total gasto, quantidade de despesas, renda, saldo (renda menos gasto) e percentual da renda gasto no mês."""
        exigir_mes_com_dados(entrada.mes)
        return database.gasto_total_mes(banco, entrada.mes)

    @servidor.tool(annotations=SOMENTE_LEITURA)
    def gastos_por_categoria(entrada: EntradaMes) -> SaidaGastosPorCategoria:
        """Valor gasto, quantidade de transações e percentuais do total e da renda de cada categoria no mês."""
        exigir_mes_com_dados(entrada.mes)
        return SaidaGastosPorCategoria(mes=entrada.mes, categorias=database.gastos_por_categoria(banco, entrada.mes))

    @servidor.tool(annotations=SOMENTE_LEITURA)
    def comparar_meses(entrada: EntradaComparacao) -> SaidaComparacao:
        """Compara os gastos por categoria entre dois meses: valores, diferença em reais e variação percentual."""
        exigir_mes_com_dados(entrada.mes_atual)
        exigir_mes_com_dados(entrada.mes_anterior)
        return SaidaComparacao(
            mes_atual=entrada.mes_atual,
            mes_anterior=entrada.mes_anterior,
            categorias=database.comparar_meses(banco, entrada.mes_atual, entrada.mes_anterior),
        )

    @servidor.tool(annotations=SOMENTE_LEITURA)
    def transacoes_atipicas(entrada: EntradaMes) -> SaidaAtipicas:
        """Transações do mês com valor mais de 10 vezes acima da média das demais da mesma categoria."""
        exigir_mes_com_dados(entrada.mes)
        return SaidaAtipicas(mes=entrada.mes, transacoes=database.transacoes_atipicas(banco, entrada.mes))

    return servidor
