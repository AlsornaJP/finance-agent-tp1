from pathlib import Path

import pytest

from agent import database
from evaluation.gabarito import criar_banco_gabarito

EXTRATO_MAIO = Path("samples/extrato_2024_05.csv")
EXTRATO_JUNHO = Path("samples/extrato_2024_06.csv")


@pytest.fixture
def banco_quatro_meses(banco: Path) -> Path:
    for extrato in (Path("samples/extrato_2_meses.csv"), EXTRATO_MAIO, EXTRATO_JUNHO):
        criar_banco_gabarito(banco, extrato)
    return banco


def test_extratos_extras_somam_aos_meses_existentes(banco_quatro_meses):
    assert database.meses_disponiveis(banco_quatro_meses) == ["2024-03", "2024-04", "2024-05", "2024-06"]


def test_maio_tem_sobra_com_renda_extra(banco_quatro_meses):
    total = database.gasto_total_mes(banco_quatro_meses, "2024-05")
    assert total.renda == 5300.00
    assert total.total_gasto == 3045.95
    assert total.saldo == 2254.05
    assert total.quantidade_transacoes == 17


def test_junho_tem_deficit_por_compra_grande(banco_quatro_meses):
    total = database.gasto_total_mes(banco_quatro_meses, "2024-06")
    assert total.renda == 4500.00
    assert total.total_gasto == 6394.75
    assert total.saldo == -1894.75
    por_categoria = {gasto.categoria: gasto.valor_total for gasto in database.gastos_por_categoria(banco_quatro_meses, "2024-06")}
    assert por_categoria["Compras"] == 2899.00
    assert por_categoria["Alimentação"] == 909.55


def test_maio_agrupa_alimentacao_de_quatro_lugares(banco_quatro_meses):
    por_categoria = {gasto.categoria: gasto for gasto in database.gastos_por_categoria(banco_quatro_meses, "2024-05")}
    assert por_categoria["Alimentação"].valor_total == 575.85
    assert por_categoria["Alimentação"].quantidade_transacoes == 4


def test_junho_sinaliza_compra_atipica(banco_quatro_meses):
    atipicas = database.transacoes_atipicas(banco_quatro_meses, "2024-06")
    assert "MAGAZINE LUIZA" in {transacao.descricao for transacao in atipicas}
