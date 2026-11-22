import pytest

from agent import agents, prompts, tools
from agent.schema import ClassificacaoLote, RespostaFinanceira


def test_aviso_mes_sem_dados_lista_meses_disponiveis(banco_classificado):
    aviso = tools.aviso_mes_sem_dados(banco_classificado, "2024-07")
    assert "2024-07" in aviso and "2024-03, 2024-04" in aviso
    assert tools.aviso_mes_sem_dados(banco_classificado, "2024-04") is None


def test_aviso_mes_com_formato_invalido_lista_meses_disponiveis(banco_classificado):
    aviso = tools.aviso_mes_sem_dados(banco_classificado, "2024/05")
    assert "Use o formato AAAA-MM" in aviso
    assert "Meses disponíveis: 2024-03, 2024-04" in aviso


def test_ferramentas_registradas():
    assert [ferramenta.name for ferramenta in tools.FERRAMENTAS] == [
        "gasto_total_mes",
        "gastos_por_categoria",
        "comparar_meses",
        "transacoes_atipicas",
        "listar_transacoes",
        "buscar_conhecimento",
    ]


def test_schema_das_tools_nao_expoe_contexto():
    gasto_total = tools.FERRAMENTAS[0]
    assert list(gasto_total.params_json_schema["properties"]) == ["mes"]


def test_agentes_combinam_tools_e_output_type():
    assistente = agents.construir_assistente("modelo-qualquer")
    assert assistente.output_type.output_type is RespostaFinanceira
    assert len(assistente.tools) == 6
    classificador = agents.construir_classificador("modelo-qualquer")
    assert classificador.output_type.output_type is ClassificacaoLote and classificador.tools == []


def test_instructions_seguem_anatomia_de_4_componentes():
    for instructions in (
        prompts.INSTRUCTIONS_CLASSIFICADOR,
        prompts.INSTRUCTIONS_ASSISTENTE,
        prompts.INSTRUCTIONS_PONTOS_DE_ATENCAO,
        prompts.INSTRUCTIONS_CONFRONTO_GUIA,
        prompts.INSTRUCTIONS_RECOMENDACOES,
    ):
        for secao in ("# INSTRUÇÃO", "# CONTEXTO", "# EXEMPLOS", "# FORMATO DE SAÍDA"):
            assert secao in instructions


def test_instructions_v2_pedem_reais_no_padrao_brasileiro():
    for instructions in (prompts.INSTRUCTIONS_RECOMENDACOES, prompts.INSTRUCTIONS_PONTOS_DE_ATENCAO):
        assert "R$ 3.045,95" in instructions and "57,47%" in instructions
        assert "não calcule" in instructions or "sem calcular" in instructions
    assert prompts.INSTRUCTIONS_RECOMENDACOES_V1 != prompts.INSTRUCTIONS_RECOMENDACOES
    assert prompts.INSTRUCTIONS_PONTOS_DE_ATENCAO_V1 != prompts.INSTRUCTIONS_PONTOS_DE_ATENCAO
    assert prompts.INSTRUCTIONS_CONFRONTO_GUIA_V1 != prompts.INSTRUCTIONS_CONFRONTO_GUIA


def test_confronto_v2_nao_marca_sem_referencia_quando_cita_trecho():
    assert (
        "Se citar um trecho do guia que trata do assunto, não use sem referência no guia"
        in prompts.INSTRUCTIONS_CONFRONTO_GUIA
    )


def test_pontos_v2_definem_grande_peso_na_renda_com_limiar():
    assert "`percentual_da_renda` de 30 ou mais" in prompts.INSTRUCTIONS_PONTOS_DE_ATENCAO
    assert "percentual da renda de 30,93%" in prompts.INSTRUCTIONS_PONTOS_DE_ATENCAO
