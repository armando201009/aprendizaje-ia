import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    parametros = StdioServerParameters(
        command=sys.executable,
        args=["scripts/mcp_erp.py"],
    )
    async with stdio_client(parametros) as (lectura, escritura):
        async with ClientSession(lectura, escritura) as sesion:
            await sesion.initialize()

            herramientas = await sesion.list_tools()
            print("Herramientas del servidor:")
            for h in herramientas.tools:
                print(f"- {h.name}: {h.description}")

            resultado = await sesion.call_tool(
                "consultar_existencias", {"nombre": "varilla"}
            )
            print("\nconsultar_existencias('varilla'):")
            for bloque in resultado.content:
                print(bloque.text)


if __name__ == "__main__":
    asyncio.run(main())
