import json
from pathlib import Path

import yaml

PASTA_CLAUDE = Path(__file__).resolve().parents[1] / ".claude"
FERRAMENTAS_DE_ESCRITA = {"Edit", "Write", "Bash", "NotebookEdit"}


def separar_frontmatter(arquivo: Path) -> tuple[dict, str]:
    texto = arquivo.read_text(encoding="utf-8")
    assert texto.startswith("---\n"), f"{arquivo} não começa com frontmatter"
    bloco, corpo = texto[4:].split("\n---\n", 1)
    dados = yaml.safe_load(bloco)
    assert isinstance(dados, dict), f"{arquivo} tem frontmatter que não é um mapa YAML"
    return dados, corpo


def test_skills_tem_frontmatter_valido():
    skills = sorted(PASTA_CLAUDE.glob("skills/*/SKILL.md"))
    assert skills
    for skill in skills:
        dados, corpo = separar_frontmatter(skill)
        assert dados.get("name") == skill.parent.name
        assert str(dados.get("description", "")).strip()
        assert len([linha for linha in corpo.splitlines() if linha.strip()]) >= 10


def test_subagentes_tem_name_model_tools():
    subagentes = sorted(PASTA_CLAUDE.glob("agents/*.md"))
    assert subagentes
    for subagente in subagentes:
        dados, _ = separar_frontmatter(subagente)
        assert dados.get("name") == subagente.stem
        assert dados.get("model")
        assert str(dados.get("description", "")).strip()
        ferramentas = {nome.strip() for nome in str(dados.get("tools", "")).split(",") if nome.strip()}
        assert ferramentas
        assert not ferramentas & FERRAMENTAS_DE_ESCRITA


def test_settings_tem_allow_deny_ask_e_hooks():
    configuracao = json.loads((PASTA_CLAUDE / "settings.json").read_text(encoding="utf-8"))
    for lista in ("allow", "ask", "deny"):
        assert configuracao["permissions"][lista]
    assert configuracao["hooks"]["PreToolUse"]
    assert configuracao["hooks"]["PostToolUse"]
    for evento in configuracao["hooks"].values():
        for grupo in evento:
            for hook in grupo["hooks"]:
                script = hook["command"].split('"$CLAUDE_PROJECT_DIR"/', 1)[1]
                assert (PASTA_CLAUDE.parent / script).exists()


def test_servidor_mcp_registrado_e_permitido():
    mcp = json.loads((PASTA_CLAUDE.parent / ".mcp.json").read_text(encoding="utf-8"))
    servidor = mcp["mcpServers"]["agent1-financas"]
    assert servidor["command"] == ".venv/bin/python" and servidor["args"] == ["-m", "mcp_server"]
    configuracao = json.loads((PASTA_CLAUDE / "settings.json").read_text(encoding="utf-8"))
    assert "mcp__agent1-financas" in configuracao["permissions"]["allow"]
    assert configuracao["enabledMcpjsonServers"] == ["agent1-financas"]


def test_contratos_do_agente_existem_e_nao_descrevem_o_agente_2():
    raiz = PASTA_CLAUDE.parent
    for nome in ("AGENTS.md", "TASK.md", "TOOLS.md"):
        texto = (raiz / nome).read_text(encoding="utf-8")
        assert "**Aluno:** João Pedro Jacob · **Disciplina:** 26E3_5" in texto, nome
        assert not any(termo in texto for termo in ("agent2", "agente 2", "planejador", "PlanoDeMeta")), nome
    tools = (raiz / "TOOLS.md").read_text(encoding="utf-8")
    for tool in ("gasto_total_mes", "gastos_por_categoria", "comparar_meses", "transacoes_atipicas",
                 "listar_transacoes", "buscar_conhecimento", "meses_disponiveis"):
        assert f"`{tool}`" in tools, tool
    claude = (raiz / "CLAUDE.md").read_text(encoding="utf-8")
    assert all(nome in claude for nome in ("AGENTS.md", "TASK.md", "TOOLS.md"))
