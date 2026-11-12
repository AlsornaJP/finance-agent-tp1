import json
import re
import sys

PADROES_LLM_REAL = [
    r"main\.py\s+(importar|perguntar|diagnosticar)\b",
    r"evaluation[/.]avaliar_\w+",
    r"curl\b.*?/run\b",
]

MOTIVO = (
    "Este comando executa o LLM de verdade (agente 1). Pelo CLAUDE.md, execuções reais de LLM ficam fora do "
    "ciclo de desenvolvimento: rodar uma vez por entrega, em segundo plano. Confirme se é essa execução."
)


def ler_comando(entrada: str) -> str:
    try:
        evento = json.loads(entrada)
    except json.JSONDecodeError:
        return ""
    if not isinstance(evento, dict):
        return ""
    comando = (evento.get("tool_input") or {}).get("command")
    return comando if isinstance(comando, str) else ""


def executa_llm_real(comando: str) -> bool:
    return any(re.search(padrao, comando) for padrao in PADROES_LLM_REAL)


def main() -> int:
    comando = ler_comando(sys.stdin.read())
    if comando and executa_llm_real(comando):
        resposta = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "ask",
                "permissionDecisionReason": MOTIVO,
            }
        }
        print(json.dumps(resposta, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
