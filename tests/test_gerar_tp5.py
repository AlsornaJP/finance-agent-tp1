import importlib.util
import json
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "workflows"
especificacao = importlib.util.spec_from_file_location("gerar_tp5", PASTA / "gerar_tp5.py")
gerar_tp5 = importlib.util.module_from_spec(especificacao)
especificacao.loader.exec_module(gerar_tp5)


def _textos(valor):
    if isinstance(valor, str):
        yield valor
    elif isinstance(valor, dict):
        for item in valor.values():
            yield from _textos(item)
    elif isinstance(valor, list):
        for item in valor:
            yield from _textos(item)


def _nos_sem_notas(workflow):
    return [no for no in workflow["nodes"] if no["type"] != "n8n-nodes-base.stickyNote"]


def test_todo_texto_com_chaves_duplas_e_expressao():
    for workflow in (gerar_tp5.gerar_pipeline(), gerar_tp5.gerar_subworkflow(), gerar_tp5.gerar_tratamento_de_erros(None)):
        for no in _nos_sem_notas(workflow):
            literais = [texto for texto in _textos(no["parameters"]) if "{{" in texto and not texto.startswith("=")]
            assert not literais, (workflow["name"], no["name"], literais)


def test_so_o_pipeline_aciona_o_error_workflow():
    assert gerar_tp5.gerar_pipeline()["settings"]["errorWorkflow"] == gerar_tp5.ID_ERROS
    assert "errorWorkflow" not in gerar_tp5.gerar_subworkflow()["settings"]


def test_workflows_versionados_estao_atualizados():
    for nome, workflow in (
        ("tp5_pipeline_principal.json", gerar_tp5.gerar_pipeline()),
        ("tp5_subworkflow_executar_tarefa.json", gerar_tp5.gerar_subworkflow()),
    ):
        assert json.loads((PASTA / nome).read_text(encoding="utf-8")) == workflow, nome
