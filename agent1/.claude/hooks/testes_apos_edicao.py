import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

PASTA_AGENTE = Path(__file__).resolve().parents[2]
COMANDO_PADRAO = ".venv/bin/pytest -q -x"
LINHAS_DE_SAIDA = 40


def ler_arquivo_editado(entrada: str) -> Path | None:
    try:
        evento = json.loads(entrada)
    except json.JSONDecodeError:
        return None
    if not isinstance(evento, dict):
        return None
    caminho = (evento.get("tool_input") or {}).get("file_path")
    return Path(caminho).resolve() if isinstance(caminho, str) and caminho else None


def e_python_do_agente(arquivo: Path) -> bool:
    return arquivo.suffix == ".py" and arquivo.is_relative_to(PASTA_AGENTE)


def main() -> int:
    arquivo = ler_arquivo_editado(sys.stdin.read())
    if arquivo is None or not e_python_do_agente(arquivo):
        return 0
    comando = shlex.split(os.environ.get("HOOK_COMANDO_TESTES", COMANDO_PADRAO))
    resultado = subprocess.run(comando, cwd=PASTA_AGENTE, capture_output=True, text=True)
    if resultado.returncode == 0:
        return 0
    saida = (resultado.stdout + resultado.stderr).splitlines()[-LINHAS_DE_SAIDA:]
    print(f"Os testes do agente falharam depois de editar {arquivo.name} ({' '.join(comando)}):", file=sys.stderr)
    print("\n".join(saida), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
