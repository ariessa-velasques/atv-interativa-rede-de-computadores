"""
Demonstração completa do fluxo MCP.

Este script é o ponto de entrada da prova de conceito:
  1. Inicia o servidor MCP (src/mcp_server/server.py) como subprocesso.
  2. Conecta-se a ele via transporte stdio (JSON-RPC 2.0).
  3. Executa o agente de manutenção (src/agente/assistente.py).

Uso:
    python src/demo/demo_completa.py

Requisito:
    pip install mcp
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

# Adiciona a raiz do projeto ao sys.path para que os imports funcionem
# independentemente do diretório de trabalho atual.
RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from src.agente.assistente import executar_agente


async def main() -> None:
    # Caminho absoluto do servidor MCP
    servidor = RAIZ / "src" / "mcp_server" / "server.py"

    # StdioServerParameters: diz ao cliente como lançar o servidor.
    # O cliente inicia o subprocesso e se comunica via stdin/stdout —
    # exatamente o modelo de transporte stdio do MCP.
    params = StdioServerParameters(
        command=sys.executable,   # mesmo Python que está rodando este demo
        args=[str(servidor)],
        env=None,
    )

    print("\n[MCP] Iniciando servidor via stdio...")
    async with stdio_client(params) as (leitura, escrita):
        async with ClientSession(leitura, escrita) as session:
            # Handshake MCP: troca de capacidades (initialize / initialized)
            await session.initialize()
            print("[MCP] Handshake concluído. Servidor pronto.\n")

            # Executa o agente completo
            await executar_agente(session)


if __name__ == "__main__":
    asyncio.run(main())
