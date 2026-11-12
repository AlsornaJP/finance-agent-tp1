import json
import os
import subprocess
import sys
from pathlib import Path

PASTA_AGENTE = Path(__file__).resolve().parents[1]
RAIZ = PASTA_AGENTE.parent
HOOK_PRE = PASTA_AGENTE / ".claude" / "hooks" / "confirmar_llm_real.py"
HOOK_POS = PASTA_AGENTE / ".claude" / "hooks" / "testes_apos_edicao.py"


def executar_hook(script: Path, entrada: str, comando_testes: str | None = None) -> subprocess.CompletedProcess:
    ambiente = dict(os.environ)
    if comando_testes is not None:
        ambiente["HOOK_COMANDO_TESTES"] = comando_testes
    return subprocess.run(
        [sys.executable, str(script)], input=entrada, capture_output=True, text=True, env=ambiente, timeout=30
    )


def evento_bash(comando: str) -> str:
    return json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": comando}})


def evento_edicao(caminho: Path) -> str:
    return json.dumps({"hook_event_name": "PostToolUse", "tool_name": "Edit", "tool_input": {"file_path": str(caminho)}})


def decisao(resultado: subprocess.CompletedProcess) -> str:
    return json.loads(resultado.stdout)["hookSpecificOutput"]["permissionDecision"]


def test_pre_pede_confirmacao_para_diagnostico_real():
    resultado = executar_hook(HOOK_PRE, evento_bash(".venv/bin/python main.py diagnosticar --mes 2024-04"))
    assert resultado.returncode == 0
    assert decisao(resultado) == "ask"


def test_pre_pede_confirmacao_para_importacao_e_pergunta():
    for comando in ("python main.py importar samples/extrato_2_meses.csv", "python main.py perguntar 'quanto?'"):
        assert decisao(executar_hook(HOOK_PRE, evento_bash(comando))) == "ask"


def test_pre_pede_confirmacao_para_avaliacao():
    assert decisao(executar_hook(HOOK_PRE, evento_bash(".venv/bin/python evaluation/avaliar_ab.py"))) == "ask"


def test_pre_pede_confirmacao_para_curl_no_run():
    resultado = executar_hook(HOOK_PRE, evento_bash("curl -s -X POST http://localhost:8001/run -d '{}'"))
    assert decisao(resultado) == "ask"


def test_pre_libera_pytest():
    resultado = executar_hook(HOOK_PRE, evento_bash(".venv/bin/pytest -q"))
    assert resultado.returncode == 0
    assert resultado.stdout == ""


def test_pre_libera_curl_no_status():
    resultado = executar_hook(HOOK_PRE, evento_bash("curl -s http://localhost:8001/status/abc"))
    assert resultado.stdout == ""


def test_pre_ignora_evento_sem_comando():
    for entrada in (json.dumps({"tool_name": "Read", "tool_input": {}}), "", "não é json"):
        resultado = executar_hook(HOOK_PRE, entrada)
        assert resultado.returncode == 0
        assert resultado.stdout == ""


def test_pos_ignora_arquivo_que_nao_e_python():
    resultado = executar_hook(HOOK_POS, evento_edicao(PASTA_AGENTE / "CLAUDE.md"), comando_testes="false")
    assert resultado.returncode == 0


def test_pos_ignora_python_fora_do_agente():
    resultado = executar_hook(HOOK_POS, evento_edicao(RAIZ / "agent2" / "planner" / "schema.py"), comando_testes="false")
    assert resultado.returncode == 0


def test_pos_ignora_evento_sem_arquivo():
    for entrada in (json.dumps({"tool_name": "Edit", "tool_input": {}}), ""):
        assert executar_hook(HOOK_POS, entrada, comando_testes="false").returncode == 0


def test_pos_devolve_falha_dos_testes():
    resultado = executar_hook(HOOK_POS, evento_edicao(PASTA_AGENTE / "agent" / "tools.py"), comando_testes="false")
    assert resultado.returncode == 2
    assert "pytest" in resultado.stderr or "testes" in resultado.stderr


def test_pos_passa_quando_testes_passam():
    resultado = executar_hook(HOOK_POS, evento_edicao(PASTA_AGENTE / "agent" / "tools.py"), comando_testes="true")
    assert resultado.returncode == 0
