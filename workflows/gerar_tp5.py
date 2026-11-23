"""TP5 — João Pedro Jacob · 26E3_5

Gera os workflows do TP5 a partir dos exportados do TP4, sem alterar os do TP4:
configuração por variáveis de ambiente ($env), resposta ao webhook antes de encerrar,
classificação da falha (entrada do usuário × operacional) e error workflow com Telegram.

Uso: python3 workflows/gerar_tp5.py [--telegram-credencial ID]
"""

import argparse
import copy
import json
import uuid
from pathlib import Path

PASTA = Path(__file__).resolve().parent
ID_PIPELINE = "tp5PipelineFin01"
ID_SUBWORKFLOW = "tp5SubTarefaAg01"
ID_ERROS = "tp5TratamentoErr"
ID_SUB_TP4 = "5FDD2FRzLSaBFgWW"
CREDENCIAL_TELEGRAM = "Telegram - TP5"
ARQUIVO_NOTIFICACOES = "/home/node/.n8n-files/notificacoes.jsonl"
TENTATIVAS = "Number($env.POLLING_TENTATIVAS)"
ESPERA = "={{ Number($env.POLLING_INTERVALO_S) }}"
CONDICAO_OPERACIONAL = "={{ $json.tipo_falha === 'operacional' }}"


def _carregar(nome: str) -> dict:
    return json.loads((PASTA / nome).read_text(encoding="utf-8"))


def _texto_com_ambiente(texto: str) -> str:
    for porta, variavel in (("8001", "AGENT1_URL"), ("8002", "AGENT2_URL")):
        texto = texto.replace(f'"=http://local:{porta}', f'"={{{{ $env.{variavel} }}}}')
        texto = texto.replace(f'"http://local:{porta}', f'"={{{{ $env.{variavel} }}}}')
    texto = texto.replace(
        '"Tempo esgotado: a tarefa continuou pending depois de 120 consultas (10 min)"',
        '"=Tempo esgotado: a tarefa continuou pending depois de {{ $env.POLLING_TENTATIVAS }} consultas"',
    )
    texto = texto.replace("depois de 120 consultas", "depois de ' + $env.POLLING_TENTATIVAS + ' consultas")
    return texto.replace(ID_SUB_TP4, ID_SUBWORKFLOW).replace("TP4 — Executar tarefa em agente", "TP5 — Executar tarefa em agente")


def _com_ambiente(workflow: dict) -> dict:
    return json.loads(_texto_com_ambiente(json.dumps(workflow, ensure_ascii=False)))


def _no(workflow: dict, nome: str) -> dict:
    return next(no for no in workflow["nodes"] if no["name"] == nome)


def _polling_por_ambiente(workflow: dict) -> None:
    for no in workflow["nodes"]:
        if no["type"] == "n8n-nodes-base.wait":
            no["parameters"]["amount"] = ESPERA
        for regra in _condicoes(no):
            if regra.get("leftValue") == "={{ $runIndex }}":
                regra["rightValue"] = f"={{{{ {TENTATIVAS} - 1 }}}}"


def _condicoes(no: dict) -> list[dict]:
    parametros = no["parameters"]
    blocos = [parametros.get("conditions", {})]
    blocos += [regra.get("conditions", {}) for regra in parametros.get("rules", {}).get("values", [])]
    return [condicao for bloco in blocos if isinstance(bloco, dict) for condicao in bloco.get("conditions", [])]


def _atribuir(no: dict, nome: str, valor: str, tipo: str = "string") -> None:
    atribuicoes = no["parameters"]["assignments"]["assignments"]
    atribuicoes[:] = [item for item in atribuicoes if item["name"] != nome]
    atribuicoes.append({"id": f"tp5-{nome}", "name": nome, "value": valor, "type": tipo})


def _ligar(workflow: dict, origem: str, destino: str, saida: int = 0) -> None:
    saidas = workflow["connections"].setdefault(origem, {}).setdefault("main", [])
    while len(saidas) <= saida:
        saidas.append([])
    saidas[saida].append({"node": destino, "type": "main", "index": 0})


def _novo_no(nome: str, tipo: str, versao: float, posicao: list[int], parametros: dict, **extras) -> dict:
    return {
        "id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"tp5/{nome}")),
        "name": nome,
        "type": tipo,
        "typeVersion": versao,
        "position": posicao,
        "parameters": parametros,
        **extras,
    }


def _limpar(workflow: dict, identificador: str, nome: str) -> dict:
    return {
        "id": identificador,
        "name": nome,
        "nodes": workflow["nodes"],
        "connections": workflow["connections"],
        "settings": workflow["settings"],
        "pinData": {},
        "active": False,
    }


def _nota(workflow: dict, texto: str) -> None:
    for no in workflow["nodes"]:
        if no["type"] == "n8n-nodes-base.stickyNote":
            no["parameters"]["content"] = texto


def gerar_subworkflow() -> dict:
    workflow = _com_ambiente(_carregar("tp4_subworkflow_executar_tarefa.json"))
    _polling_por_ambiente(workflow)
    _nota(workflow, (
        "## TP5 — Executar tarefa em agente\n**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5\n\n"
        "Cópia do sub-workflow do TP4 com intervalo e tentativas do polling lidos de `$env.POLLING_INTERVALO_S` e "
        "`$env.POLLING_TENTATIVAS`. Recebe `base_url` e `corpo`, faz `POST /run`, consulta `GET /status/{task_id}` "
        "e devolve `{task_id, status, resultado, erro}`; 422, 404 e tempo esgotado viram `error` com mensagem. "
        "Não tem error workflow próprio: quem chama classifica a falha e notifica uma vez só."
    ))
    return _limpar(workflow, ID_SUBWORKFLOW, "TP5 — Executar tarefa em agente")


TIPO_FALHA_IMPORTACAO = (
    "={{ ($json.erro ?? '').startsWith('HTTP 422') || ($json.erro ?? '').includes('ErroDeImportacao') "
    "? 'entrada' : 'operacional' }}"
)
TIPO_FALHA_AGENTE_1 = (
    "={{ $json.error ? 'operacional' : ($json.erro ? ($json.erro.includes('Não há transações para') ? 'entrada' "
    ": 'operacional') : ($json.detail ? (Array.isArray($json.detail) ? 'entrada' : 'operacional') : 'operacional')) }}"
)
TIPO_FALHA_AGENTE_2 = "={{ $json.statusCode === 422 ? 'entrada' : 'operacional' }}"


def gerar_pipeline() -> dict:
    workflow = _com_ambiente(_carregar("tp4_pipeline_principal.json"))
    _polling_por_ambiente(workflow)
    workflow["settings"]["errorWorkflow"] = ID_ERROS

    webhook = _no(workflow, "Receber pedido (webhook)")
    webhook["parameters"]["path"] = "tp5-pipeline"
    webhook["parameters"]["responseMode"] = "responseNode"
    webhook["webhookId"] = str(uuid.uuid5(uuid.NAMESPACE_URL, "tp5/webhook"))

    _atribuir(_no(workflow, "Falha na importação"), "tipo_falha", TIPO_FALHA_IMPORTACAO)
    _atribuir(_no(workflow, "Falha no agente 1"), "tipo_falha", TIPO_FALHA_AGENTE_1)
    _atribuir(_no(workflow, "Falha no agente 2"), "tipo_falha", TIPO_FALHA_AGENTE_2)
    _atribuir(
        _no(workflow, "Contexto do relatório"),
        "tipo_falha",
        "={{ $json.diagnostico && $json.etapa ? $json.tipo_falha : null }}",
    )
    _atribuir(
        _no(workflow, "Relatório final"),
        "tipo_falha",
        "={{ $json.error ? 'operacional' : $('Contexto do relatório').first().json.tipo_falha }}",
    )

    x, y = _no(workflow, "Relatório final")["position"]
    workflow["nodes"] += [
        _novo_no(
            "Responder ao pedido", "n8n-nodes-base.respondToWebhook", 1.1, [x + 260, y],
            {"respondWith": "firstIncomingItem", "options": {}},
        ),
        _novo_no(
            "Falha operacional?", "n8n-nodes-base.if", 2.2, [x + 520, y],
            {
                "conditions": {
                    "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
                    "conditions": [{
                        "id": "tp5-operacional",
                        "leftValue": CONDICAO_OPERACIONAL,
                        "rightValue": "",
                        "operator": {"type": "boolean", "operation": "true", "singleValue": True},
                    }],
                    "combinator": "and",
                },
                "options": {},
            },
        ),
        _novo_no(
            "Encerrar com erro (notifica)", "n8n-nodes-base.stopAndError", 1, [x + 780, y],
            {"errorMessage": "={{ $json.etapa ? $json.etapa + ': ' + $json.erro : $json.erro }}"},
        ),
    ]
    for terminal in ("Falha na importação", "Falha no agente 1", "Relatório final"):
        _ligar(workflow, terminal, "Responder ao pedido")
    _ligar(workflow, "Responder ao pedido", "Falha operacional?")
    _ligar(workflow, "Falha operacional?", "Encerrar com erro (notifica)")

    _nota(workflow, (
        "## TP5 — Pipeline finanças → metas\n**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5\n\n"
        "Cópia do pipeline do TP4 com: URLs dos agentes e polling por `$env` (AGENT1_URL, AGENT2_URL, "
        "POLLING_INTERVALO_S, POLLING_TENTATIVAS); webhook `POST /webhook/tp5-pipeline` respondido pelo nó "
        "**Responder ao pedido**; cada falha recebe `tipo_falha` (`entrada` = erro do pedido, sem notificação; "
        "`operacional` = agente fora do ar, 5xx, 404, tempo esgotado, erro interno ou falha do redator). Depois de "
        "responder, uma falha operacional termina em **Stop and Error**, que aciona o error workflow "
        "`TP5 — Tratamento de erros` (Telegram + registro em notificacoes.jsonl)."
    ))
    return _limpar(workflow, ID_PIPELINE, "TP5 — Pipeline finanças → metas")


MENSAGEM_DO_ERRO = "$json.execution?.error?.messages?.[0] ?? $json.execution?.error?.message ?? 'sem mensagem'"


def gerar_tratamento_de_erros(id_credencial_telegram: str | None) -> dict:
    agente = (
        f"={{{{ (({MENSAGEM_DO_ERRO}).startsWith('agente 1') ? 'agente 1' : "
        f"(({MENSAGEM_DO_ERRO}).startsWith('agente 2') ? 'agente 2' : "
        f"(({MENSAGEM_DO_ERRO}).startsWith('Redator') ? 'redator' : 'desconhecido'))) }}}}"
    )
    campos = [
        ("quando", "={{ $now.toISO() }}"),
        ("workflow", "={{ $json.workflow?.name }}"),
        ("execucao_id", "={{ $json.execution?.id }}"),
        ("execucao_url", "={{ $json.execution?.url }}"),
        ("no", "={{ $json.execution?.lastNodeExecuted }}"),
        ("agente", agente),
        ("mensagem", f"={{{{ {MENSAGEM_DO_ERRO} }}}}"),
        ("erro_original", "={{ $json.execution?.error?.message }}"),
    ]
    montar = _novo_no(
        "Montar notificação", "n8n-nodes-base.set", 3.4, [260, 0],
        {
            "mode": "manual",
            "includeOtherFields": False,
            "assignments": {"assignments": [
                {"id": f"tp5-n-{nome}", "name": nome, "value": valor, "type": "string"} for nome, valor in campos
            ]},
            "options": {},
        },
    )
    linha = _novo_no(
        "Linha do registro", "n8n-nodes-base.set", 3.4, [520, -120],
        {
            "mode": "manual",
            "includeOtherFields": False,
            "assignments": {"assignments": [
                {"id": "tp5-linha", "name": "linha", "value": "={{ JSON.stringify($json) + '\\n' }}", "type": "string"}
            ]},
            "options": {},
        },
    )
    arquivo = _novo_no(
        "Converter em texto", "n8n-nodes-base.convertToFile", 1.1, [780, -120],
        {"operation": "toText", "sourceProperty": "linha", "options": {"fileName": "notificacao.jsonl"}},
    )
    gravar = _novo_no(
        "Registrar em notificacoes.jsonl", "n8n-nodes-base.readWriteFile", 1, [1040, -120],
        {"operation": "write", "fileName": ARQUIVO_NOTIFICACOES, "dataPropertyName": "data", "options": {"append": True}},
    )
    telegram = _novo_no(
        "Avisar no Telegram", "n8n-nodes-base.telegram", 1.2, [520, 120],
        {
            "chatId": "={{ $env.TELEGRAM_CHAT_ID }}",
            "text": (
                "=⚠️ Falha no {{ $json.workflow }}\nAgente: {{ $json.agente }}\nNó: {{ $json.no }}\n"
                "Mensagem: {{ $json.mensagem }}\nExecução: {{ $json.execucao_url ?? $json.execucao_id }}"
            ),
            "additionalFields": {"appendAttribution": False},
        },
        onError="continueRegularOutput",
    )
    if id_credencial_telegram:
        telegram["credentials"] = {"telegramApi": {"id": id_credencial_telegram, "name": CREDENCIAL_TELEGRAM}}
    gatilho = _novo_no("Quando um workflow do TP5 falhar", "n8n-nodes-base.errorTrigger", 1, [0, 0], {})
    nota = _novo_no(
        "Nota", "n8n-nodes-base.stickyNote", 1, [0, -360],
        {
            "content": (
                "## TP5 — Tratamento de erros\n**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5\n\n"
                "Error workflow do pipeline do TP5. Monta a notificação (workflow, execução, nó, "
                "agente, mensagem), avisa no Telegram (token na credencial `Telegram - TP5`, chat em "
                "`$env.TELEGRAM_CHAT_ID`) e grava uma linha JSON em `/home/node/.n8n-files/notificacoes.jsonl` "
                "(no host, `~/.n8n-files/`), que os testes regressivos leem. Falha do Telegram não impede o registro."
            ),
            "color": 3, "width": 640, "height": 240,
        },
    )
    workflow = {
        "nodes": [nota, gatilho, montar, linha, arquivo, gravar, telegram],
        "connections": {},
        "settings": {"executionOrder": "v1"},
    }
    _ligar(workflow, gatilho["name"], montar["name"])
    _ligar(workflow, montar["name"], linha["name"])
    _ligar(workflow, montar["name"], telegram["name"])
    _ligar(workflow, linha["name"], arquivo["name"])
    _ligar(workflow, arquivo["name"], gravar["name"])
    return _limpar(workflow, ID_ERROS, "TP5 — Tratamento de erros")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[2])
    parser.add_argument("--telegram-credencial", help="id da credencial Telegram — TP5 no n8n")
    argumentos = parser.parse_args()
    saidas = {
        "tp5_tratamento_de_erros.json": gerar_tratamento_de_erros(argumentos.telegram_credencial),
        "tp5_subworkflow_executar_tarefa.json": gerar_subworkflow(),
        "tp5_pipeline_principal.json": gerar_pipeline(),
    }
    for nome, workflow in saidas.items():
        (PASTA / nome).write_text(json.dumps(workflow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"workflows/{nome}: {len(workflow['nodes'])} nós")


if __name__ == "__main__":
    main()
