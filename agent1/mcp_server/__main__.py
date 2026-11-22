import sys

from mcp_server.servidor import caminho_banco, criar_servidor


def main() -> None:
    banco = caminho_banco()
    if not banco.exists():
        print(f"Banco não encontrado: {banco}; importe um extrato antes de iniciar o servidor MCP.", file=sys.stderr)
        raise SystemExit(1)
    criar_servidor(banco).run()


if __name__ == "__main__":
    main()
