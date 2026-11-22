import asyncio
import hashlib
from pathlib import Path

import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from agent import database
from mcp_server import __main__ as entrada_mcp
from mcp_server.servidor import criar_servidor

TOOLS_ESPERADAS = {"meses_disponiveis", "gasto_total_mes", "gastos_por_categoria", "comparar_meses", "transacoes_atipicas"}


async def _com_cliente(banco: Path, acao):
    async with create_connected_server_and_client_session(criar_servidor(banco)) as cliente:
        return await acao(cliente)


def _listar_tools(banco: Path):
    async def acao(cliente):
        return (await cliente.list_tools()).tools

    return asyncio.run(_com_cliente(banco, acao))


def _chamar(banco: Path, nome: str, argumentos: dict):
    async def acao(cliente):
        return await cliente.call_tool(nome, argumentos)

    return asyncio.run(_com_cliente(banco, acao))


def _chaves(schema: object) -> set[str]:
    if isinstance(schema, dict):
        proprias = set(schema.get("properties", {}))
        return proprias.union(*(_chaves(valor) for valor in schema.values()))
    if isinstance(schema, list):
        return set().union(*(_chaves(item) for item in schema))
    return set()


def test_lista_exatamente_as_cinco_tools_de_consulta(banco_classificado):
    assert {tool.name for tool in _listar_tools(banco_classificado)} == TOOLS_ESPERADAS


def test_nenhuma_tool_aceita_caminho_de_banco(banco_classificado):
    for tool in _listar_tools(banco_classificado):
        proibidas = {chave for chave in _chaves(tool.inputSchema) if any(p in chave.lower() for p in ("banco", "caminho", "path"))}
        assert not proibidas, tool.name


def test_schema_de_entrada_valida_formato_do_mes(banco_classificado):
    tool = next(tool for tool in _listar_tools(banco_classificado) if tool.name == "gasto_total_mes")
    assert tool.inputSchema["$defs"]["EntradaMes"]["properties"]["mes"]["pattern"] == r"^\d{4}-(0[1-9]|1[0-2])$"


def test_tools_declaram_schema_de_saida(banco_classificado):
    assert all(tool.outputSchema for tool in _listar_tools(banco_classificado))


def test_gasto_total_mes_devolve_os_mesmos_numeros_do_banco(banco_classificado):
    resultado = _chamar(banco_classificado, "gasto_total_mes", {"entrada": {"mes": "2024-04"}})
    assert not resultado.isError
    assert resultado.structuredContent == database.gasto_total_mes(banco_classificado, "2024-04").model_dump()


def test_comparar_meses_devolve_as_categorias_do_banco(banco_classificado):
    resultado = _chamar(
        banco_classificado, "comparar_meses", {"entrada": {"mes_atual": "2024-04", "mes_anterior": "2024-03"}}
    )
    esperado = [item.model_dump() for item in database.comparar_meses(banco_classificado, "2024-04", "2024-03")]
    assert resultado.structuredContent["categorias"] == esperado


def test_meses_disponiveis(banco_classificado):
    resultado = _chamar(banco_classificado, "meses_disponiveis", {})
    assert resultado.structuredContent == {"meses": ["2024-03", "2024-04"]}


def test_mes_sem_dados_vira_erro_de_tool_com_meses_disponiveis(banco_classificado):
    resultado = _chamar(banco_classificado, "gastos_por_categoria", {"entrada": {"mes": "2023-01"}})
    assert resultado.isError
    assert "Meses disponíveis: 2024-03, 2024-04" in resultado.content[0].text


def test_mes_em_formato_invalido_e_rejeitado(banco_classificado):
    resultado = _chamar(banco_classificado, "transacoes_atipicas", {"entrada": {"mes": "abril"}})
    assert resultado.isError


def test_servidor_nao_altera_o_banco(banco_classificado):
    antes = hashlib.sha256(banco_classificado.read_bytes()).hexdigest()
    _chamar(banco_classificado, "meses_disponiveis", {})
    for nome in ("gasto_total_mes", "gastos_por_categoria", "transacoes_atipicas"):
        _chamar(banco_classificado, nome, {"entrada": {"mes": "2024-04"}})
    _chamar(banco_classificado, "comparar_meses", {"entrada": {"mes_atual": "2024-04", "mes_anterior": "2024-03"}})
    assert hashlib.sha256(banco_classificado.read_bytes()).hexdigest() == antes


def test_main_recusa_banco_inexistente(tmp_path, monkeypatch, capsys):
    inexistente = tmp_path / "nao_existe.db"
    monkeypatch.setenv("AGENT1_BANCO", str(inexistente))
    with pytest.raises(SystemExit) as saida:
        entrada_mcp.main()
    assert saida.value.code == 1
    assert "Banco não encontrado" in capsys.readouterr().err
    assert not inexistente.exists()
