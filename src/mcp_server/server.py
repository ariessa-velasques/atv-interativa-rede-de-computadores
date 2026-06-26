"""
Servidor MCP — Sistema de Manutenção Preditiva Industrial.

Expõe cinco ferramentas (tools) que um agente de IA pode invocar via
Model Context Protocol (JSON-RPC 2.0 sobre stdio) para monitorar
máquinas, consultar histórico, verificar estoque e agendar manutenções.

Execução:
    python src/mcp_server/server.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

# Garante que o pacote src/ seja encontrado independentemente de onde o
# script é executado.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mcp.server.fastmcp import FastMCP

from src.simulador.dados_sensores import (
    MAQUINAS,
    consultar_estoque,
    obter_historico,
    obter_leitura,
)

# ---------------------------------------------------------------------------
# Instância FastMCP
# ---------------------------------------------------------------------------

mcp = FastMCP(
    "manutencao-industrial",
    instructions=(
        "Você é um assistente de manutenção preditiva. "
        "Use as ferramentas disponíveis para monitorar as máquinas, "
        "identificar anomalias e agendar intervenções quando necessário."
    ),
)

# Simula um banco de ordens de serviço em memória
_ordens_servico: list[dict[str, Any]] = []
_contador_os = 4871  # próximo número de OS


# ---------------------------------------------------------------------------
# Ferramenta 1: listar máquinas
# ---------------------------------------------------------------------------

@mcp.tool()
def listar_maquinas() -> str:
    """
    Retorna a lista de todas as máquinas monitoradas com seus setores
    e dados de identificação.
    """
    resultado = {
        mid: {
            "nome": dados["nome"],
            "setor": dados["setor"],
            "horas_operacao": dados["horas_operacao"],
            "ultima_manutencao": dados["ultima_manutencao"],
        }
        for mid, dados in MAQUINAS.items()
    }
    return json.dumps(resultado, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Ferramenta 2: ler sensores de uma máquina
# ---------------------------------------------------------------------------

@mcp.tool()
def ler_sensores(maquina_id: str) -> str:
    """
    Lê as métricas atuais dos sensores de uma máquina: temperatura (°C),
    vibração (mm/s), corrente elétrica (A) e pressão hidráulica (bar).
    Retorna também o status geral: 'normal', 'alerta' ou 'critico'.

    Args:
        maquina_id: Identificador da máquina (ex.: 'maquina_01').
    """
    try:
        leitura = obter_leitura(maquina_id)
        return json.dumps(leitura, ensure_ascii=False, indent=2)
    except ValueError as exc:
        return json.dumps({"erro": str(exc)})


# ---------------------------------------------------------------------------
# Ferramenta 3: histórico de alertas
# ---------------------------------------------------------------------------

@mcp.tool()
def historico_alertas(maquina_id: str, dias: int = 30) -> str:
    """
    Retorna os alertas registrados para uma máquina nos últimos N dias.
    Útil para detectar padrões de falha recorrentes.

    Args:
        maquina_id: Identificador da máquina.
        dias: Janela de tempo em dias (padrão: 30).
    """
    try:
        alertas = obter_historico(maquina_id, dias=dias)
        return json.dumps(
            {"maquina_id": maquina_id, "dias": dias, "total": len(alertas), "alertas": alertas},
            ensure_ascii=False,
            indent=2,
        )
    except ValueError as exc:
        return json.dumps({"erro": str(exc)})


# ---------------------------------------------------------------------------
# Ferramenta 4: consultar estoque de peças
# ---------------------------------------------------------------------------

@mcp.tool()
def consultar_estoque_pecas(peca: str) -> str:
    """
    Verifica a disponibilidade de uma peça de reposição no estoque local
    e o prazo de entrega caso precise ser requisitada ao fornecedor.

    Args:
        peca: Nome ou código da peça (ex.: 'rolamento_6205').
    """
    resultado = consultar_estoque(peca)
    return json.dumps(resultado, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Ferramenta 5: programar manutenção
# ---------------------------------------------------------------------------

@mcp.tool()
def programar_manutencao(
    maquina_id: str,
    tipo: str,
    urgencia: str,
    descricao: str = "",
) -> str:
    """
    Cria uma Ordem de Serviço (OS) para manutenção de uma máquina e a
    registra na fila de atendimento da equipe de manutenção.

    Args:
        maquina_id: Identificador da máquina a ser atendida.
        tipo: Tipo de manutenção — 'preventiva', 'corretiva' ou 'preditiva'.
        urgencia: Nível de urgência — 'baixa', 'media', 'alta' ou 'critica'.
        descricao: Descrição opcional do problema ou da intervenção planejada.
    """
    global _contador_os

    if maquina_id not in MAQUINAS:
        return json.dumps({"erro": f"Máquina '{maquina_id}' não encontrada."})

    _contador_os += 1
    os_id = f"OS-{_contador_os}"

    os_criada = {
        "os_id": os_id,
        "maquina_id": maquina_id,
        "maquina_nome": MAQUINAS[maquina_id]["nome"],
        "tipo": tipo,
        "urgencia": urgencia,
        "descricao": descricao or f"Manutenção {tipo} programada pelo agente IA.",
        "criado_em": datetime.now().isoformat(timespec="seconds"),
        "status": "aguardando_tecnico",
    }

    _ordens_servico.append(os_criada)

    return json.dumps(
        {"sucesso": True, "mensagem": f"Ordem de serviço {os_id} criada com sucesso.", "os": os_criada},
        ensure_ascii=False,
        indent=2,
    )


# ---------------------------------------------------------------------------
# Ponto de entrada
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Transporte stdio: o cliente (agente IA) se comunica via stdin/stdout
    # usando JSON-RPC 2.0 — padrão MCP para processos locais.
    mcp.run(transport="stdio")
