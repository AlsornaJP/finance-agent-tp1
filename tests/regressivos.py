"""TP5 — João Pedro Jacob · 26E3_5

Testes regressivos do pipeline TP5 no n8n. Cada cenário chama o webhook, confere só campos
determinísticos (rota, números calculados em Python, presença de notificação) e grava a rodada
em tests/resultados/. Usa só a biblioteca padrão.

Uso:
  python3 tests/regressivos.py                       # cenários que não exigem desligar nada
  python3 tests/regressivos.py --cenario agente2_fora  # com o agente 2 desligado
"""

import argparse
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

RAIZ = Path(__file__).resolve().parent
WEBHOOK_PADRAO = "http://localhost:5678/webhook/tp5-pipeline"
AGENTE_2_PADRAO = "http://localhost:8002"
NOTIFICACOES = Path.home() / ".n8n-files" / "notificacoes.jsonl"
ESPERA_NOTIFICACAO_S = 15
META_MAIO = {"valor": 6000, "prazo": "2024-12"}

Verificacao = Callable[[dict], list[str]]


@dataclass
class Cenario:
    nome: str
    descricao: str
    entrada: dict
    esperado: str
    verificar: Verificacao
    notifica: bool
    requer_agente_2_fora: bool = False


@dataclass
class Resultado:
    cenario: Cenario
    obtido: str
    falhas: list[str] = field(default_factory=list)
    segundos: float = 0.0

    @property
    def passou(self) -> bool:
        return not self.falhas


def _campo(resposta: dict, caminho: str) -> Any:
    valor: Any = resposta
    for parte in caminho.split("."):
        valor = valor.get(parte) if isinstance(valor, dict) else None
    return valor


def _igual(resposta: dict, caminho: str, esperado: Any) -> list[str]:
    obtido = _campo(resposta, caminho)
    return [] if obtido == esperado else [f"{caminho}: esperado {esperado!r}, obtido {obtido!r}"]


def _contem(resposta: dict, caminho: str, trecho: str) -> list[str]:
    obtido = _campo(resposta, caminho) or ""
    return [] if trecho in str(obtido) else [f"{caminho}: esperado conter {trecho!r}, obtido {obtido!r}"]


def _totais_de_maio(resposta: dict) -> list[str]:
    return (
        _igual(resposta, "diagnostico.total_mes.renda", 5300.0)
        + _igual(resposta, "diagnostico.total_mes.total_gasto", 3045.95)
        + _igual(resposta, "diagnostico.total_mes.saldo", 2254.05)
    )


CENARIOS = [
    Cenario(
        "mes_sem_dados",
        "Mês sem transações: o agente 1 termina em error; é erro do pedido, não do sistema",
        {"mes": "2023-01"},
        "rota falha; erro cita 'Não há transações para 2023-01'; sem notificação",
        lambda r: _igual(r, "rota", "falha") + _contem(r, "erro", "Não há transações para 2023-01")
        + _igual(r, "tipo_falha", "entrada"),
        notifica=False,
    ),
    Cenario(
        "so_diagnostico",
        "Pedido sem meta: só o agente 1 é acionado",
        {"mes": "2024-05"},
        "rota so_diagnostico; renda 5300.0, gasto 3045.95, saldo 2254.05; relatório redigido",
        lambda r: _igual(r, "rota", "so_diagnostico") + _totais_de_maio(r)
        + ([] if r.get("relatorio") else ["relatorio vazio"]),
        notifica=False,
    ),
    Cenario(
        "diagnostico_e_plano",
        "Pedido com meta viável: agente 1 → agente 2 → redator",
        {"mes": "2024-05", "meta": META_MAIO},
        "rota diagnostico_e_plano; plano viável, necessária 857.15, meta atingida em 2024-08",
        lambda r: _igual(r, "rota", "diagnostico_e_plano") + _totais_de_maio(r)
        + _igual(r, "plano.viavel", True) + _igual(r, "plano.economia_mensal_necessaria", 857.15)
        + _igual(r, "plano.mes_em_que_atinge_meta", "2024-08"),
        notifica=False,
    ),
    Cenario(
        "meta_invalida",
        "Prazo anterior ao mês de referência: o agente 2 recusa com 422; é erro do pedido",
        {"mes": "2024-05", "meta": {"valor": 6000, "prazo": "2024-01"}},
        "rota diagnostico_sem_plano; erro cita 'HTTP 422'; sem notificação",
        lambda r: _igual(r, "rota", "diagnostico_sem_plano") + _contem(r, "erro", "HTTP 422")
        + _totais_de_maio(r),
        notifica=False,
    ),
    Cenario(
        "agente2_fora",
        "Agente 2 desligado: o pipeline responde com o diagnóstico e o error workflow notifica",
        {"mes": "2024-05", "meta": META_MAIO},
        "rota diagnostico_sem_plano; erro cita 'agente 2'; tipo_falha operacional; nova notificação",
        lambda r: _igual(r, "rota", "diagnostico_sem_plano") + _contem(r, "erro", "agente 2")
        + _igual(r, "tipo_falha", "operacional") + _totais_de_maio(r),
        notifica=True,
        requer_agente_2_fora=True,
    ),
]


def _linhas_de_notificacao() -> int:
    if not NOTIFICACOES.exists():
        return 0
    return len(NOTIFICACOES.read_text(encoding="utf-8").splitlines())


def _chamar_webhook(url: str, entrada: dict) -> dict:
    pedido = urllib.request.Request(
        url, data=json.dumps(entrada).encode(), headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(pedido, timeout=900) as resposta:
            return json.loads(resposta.read() or b"{}")
    except urllib.error.HTTPError as erro:
        return {"_http": erro.code, "_corpo": erro.read().decode(errors="replace")}


def _agente_no_ar(url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{url}/health", timeout=3):
            return True
    except (urllib.error.URLError, OSError):
        return False


def _notificacao_nova(antes: int) -> bool:
    limite = time.monotonic() + ESPERA_NOTIFICACAO_S
    while time.monotonic() < limite:
        if _linhas_de_notificacao() > antes:
            return True
        time.sleep(1)
    return _linhas_de_notificacao() > antes


def executar(cenario: Cenario, webhook: str) -> Resultado:
    antes = _linhas_de_notificacao()
    inicio = time.monotonic()
    resposta = _chamar_webhook(webhook, cenario.entrada)
    segundos = time.monotonic() - inicio
    falhas = cenario.verificar(resposta)
    if cenario.notifica:
        notificou = _notificacao_nova(antes)
    else:
        time.sleep(3)
        notificou = _linhas_de_notificacao() > antes
    if notificou != cenario.notifica:
        falhas.append(f"notificação: esperado {'sim' if cenario.notifica else 'não'}, obtido {'sim' if notificou else 'não'}")
    obtido = (
        f"rota {resposta.get('rota')!r}; tipo_falha {resposta.get('tipo_falha')!r}; "
        f"notificação {'sim' if notificou else 'não'}; erro {str(resposta.get('erro'))[:120]!r}"
    )
    return Resultado(cenario, obtido, falhas, segundos)


def registrar(resultados: list[Resultado], webhook: str) -> Path:
    agora = datetime.now()
    destino = RAIZ / "resultados" / f"{agora:%Y-%m-%d_%H%M%S}.md"
    destino.parent.mkdir(exist_ok=True)
    linhas = [
        f"# Rodada de testes regressivos — {agora:%Y-%m-%d %H:%M:%S}",
        "",
        "**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5",
        "",
        f"Webhook: `{webhook}`. Aprovados: {sum(r.passou for r in resultados)}/{len(resultados)}.",
        "",
        "| Cenário | Input | Esperado | Obtido | Tempo | Resultado |",
        "|---|---|---|---|---|---|",
    ]
    for r in resultados:
        situacao = "✅ passou" if r.passou else "❌ falhou: " + "; ".join(r.falhas)
        linhas.append(
            f"| `{r.cenario.nome}` | `{json.dumps(r.cenario.entrada, ensure_ascii=False)}` | {r.cenario.esperado} "
            f"| {r.obtido.replace('|', '/')} | {r.segundos:.0f} s | {situacao.replace('|', '/')} |"
        )
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return destino


def main() -> int:
    parser = argparse.ArgumentParser(description="Testes regressivos do pipeline TP5")
    parser.add_argument("--cenario", action="append", choices=[c.nome for c in CENARIOS])
    parser.add_argument("--webhook", default=WEBHOOK_PADRAO)
    parser.add_argument("--agente2", default=AGENTE_2_PADRAO)
    argumentos = parser.parse_args()
    escolhidos = [c for c in CENARIOS if c.nome in argumentos.cenario] if argumentos.cenario else [
        c for c in CENARIOS if not c.requer_agente_2_fora
    ]
    resultados = []
    for cenario in escolhidos:
        if cenario.requer_agente_2_fora and _agente_no_ar(argumentos.agente2):
            print(f"{cenario.nome}: pulado — desligue o agente 2 ({argumentos.agente2}) antes")
            continue
        resultado = executar(cenario, argumentos.webhook)
        print(f"{cenario.nome}: {'passou' if resultado.passou else 'FALHOU ' + '; '.join(resultado.falhas)}", flush=True)
        resultados.append(resultado)
    if resultados:
        print(f"registro: {registrar(resultados, argumentos.webhook).relative_to(RAIZ.parent)}")
    return 0 if resultados and all(r.passou for r in resultados) else 1


if __name__ == "__main__":
    raise SystemExit(main())
