from pydantic import BaseModel, Field

from agent.schema import ComparacaoMensal, GastoCategoria, TransacaoAtipica

PADRAO_MES = r"^\d{4}-(0[1-9]|1[0-2])$"


class EntradaMes(BaseModel):
    mes: str = Field(pattern=PADRAO_MES, description="Mês no formato AAAA-MM, por exemplo 2024-04")


class EntradaComparacao(BaseModel):
    mes_atual: str = Field(pattern=PADRAO_MES, description="Mês mais recente, no formato AAAA-MM")
    mes_anterior: str = Field(pattern=PADRAO_MES, description="Mês de referência, no formato AAAA-MM")


class SaidaMesesDisponiveis(BaseModel):
    meses: list[str]


class SaidaGastosPorCategoria(BaseModel):
    mes: str
    categorias: list[GastoCategoria]


class SaidaComparacao(BaseModel):
    mes_atual: str
    mes_anterior: str
    categorias: list[ComparacaoMensal]


class SaidaAtipicas(BaseModel):
    mes: str
    transacoes: list[TransacaoAtipica]
