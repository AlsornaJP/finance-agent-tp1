import asyncio, json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    params = StdioServerParameters(command=".venv/bin/python", args=["-m", "mcp_server"])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = (await s.list_tools()).tools
            meses = await s.call_tool("meses_disponiveis", {})
            total = await s.call_tool("gasto_total_mes", {"entrada": {"mes": "2024-05"}})
            erro = await s.call_tool("gasto_total_mes", {"entrada": {"mes": "2023-01"}})
            print(json.dumps({
                "tools": [t.name for t in tools],
                "meses_disponiveis": meses.structuredContent,
                "gasto_total_mes_2024_05": total.structuredContent,
                "gasto_total_mes_2023_01": {"isError": erro.isError, "mensagem": erro.content[0].text},
            }, ensure_ascii=False, indent=2))

asyncio.run(main())
