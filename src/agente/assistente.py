"""
Cliente MCP — Assistente de Manutenção Preditiva.

Este módulo implementa o lado cliente do protocolo MCP: conecta-se ao
servidor via stdio, descobre as ferramentas disponíveis e as invoca para
tomar decisões de manutenção de forma autônoma.

Em um sistema real, este agente seria guiado por um LLM (ex.: Claude).
Aqui a lógica de decisão é explícita para fins didáticos, permitindo
visualizar exatamente quais mensagens JSON-RPC 2.0 são trocadas.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Helpers de apresentação
# ---------------------------------------------------------------------------

def _cabecalho(texto: str) -> None:
    largura = 60
    print("\n" + "=" * largura)
    print(f"  {texto}")
    print("=" * largura)


def _secao(texto: str) -> None:
    print(f"\n--- {texto} ---")


def _json_pretty(dado: Any) -> None:
    if isinstance(dado, str):
        try:
            dado = json.loads(dado)
        except json.JSONDecodeError:
            print(dado)
            return
    print(json.dumps(dado, indent=4, ensure_ascii=False))


# ---------------------------------------------------------------------------
# Lógica de diagnóstico (simula raciocínio do agente IA)
# ---------------------------------------------------------------------------

def analisar_status(maquina_id: str, leitura: dict[str, Any]) -> tuple[str, list[str]]:
    """
    Determina o diagnóstico e as ações recomendadas com base nas leituras.
    Retorna (diagnóstico, [ações]).
    """
    status = leitura.get("status", "desconhecido")
    acoes: list[str] = []

    if status == "normal":
        diagnostico = "Operação dentro dos parâmetros normais."

    elif status == "alerta":
        diagnostico = "Anomalias detectadas — intervenção preventiva recomendada."
        if leitura.get("temperatura_c", 0) > 80:
            acoes.append("Verificar e limpar sistema de refrigeração")
        if leitura.get("vibracao_mm_s", 0) > 4.0:
            acoes.append("Inspecionar rolamentos e balanceamento de eixo")
        if leitura.get("corrente_a", 0) > 25:
            acoes.append("Verificar sobrecarga elétrica e estado do motor")

    elif status == "critico":
        diagnostico = "FALHA CRÍTICA — parada imediata e manutenção corretiva urgente!"
        acoes.append("Desligar máquina imediatamente para evitar danos maiores")
        acoes.append("Acionar equipe de manutenção corretiva com urgência máxima")
        acoes.append("Verificar peças de reposição necessárias no estoque")

    else:
        diagnostico = f"Status desconhecido: {status}"

    return diagnostico, acoes


def determinar_urgencia(status: str) -> str:
    return {
        "normal": "baixa",
        "alerta": "media",
        "critico": "critica",
    }.get(status, "media")


def determinar_tipo_manutencao(status: str) -> str:
    return {
        "normal": "preventiva",
        "alerta": "preditiva",
        "critico": "corretiva",
    }.get(status, "preventiva")


# ---------------------------------------------------------------------------
# Sessão MCP assíncrona
# ---------------------------------------------------------------------------

async def executar_agente(session: Any) -> None:
    """
    Fluxo principal do agente: descobre ferramentas, analisa cada máquina
    e cria ordens de serviço quando necessário.

    Recebe uma `ClientSession` MCP já inicializada.
    """

    _cabecalho("AGENTE DE MANUTENÇÃO PREDITIVA — MCP")

    # ------------------------------------------------------------------
    # 1. Descoberta de ferramentas (tools/list → JSON-RPC 2.0)
    # ------------------------------------------------------------------
    _secao("1. Descoberta de ferramentas disponíveis no servidor MCP")
    resposta_tools = await session.list_tools()
    ferramentas = resposta_tools.tools

    print(f"\n  Servidor expõe {len(ferramentas)} ferramenta(s):\n")
    for ferramenta in ferramentas:
        print(f"    • {ferramenta.name}")
        if ferramenta.description:
            primeira_linha = ferramenta.description.strip().split("\n")[0]
            print(f"      {primeira_linha}")

    # ------------------------------------------------------------------
    # 2. Listar máquinas (tools/call: listar_maquinas)
    # ------------------------------------------------------------------
    _secao("2. Listando máquinas monitoradas")
    resp_lista = await session.call_tool("listar_maquinas", {})
    maquinas_raw = resp_lista.content[0].text
    maquinas: dict[str, Any] = json.loads(maquinas_raw)

    print(f"\n  {len(maquinas)} máquina(s) encontrada(s):\n")
    for mid, info in maquinas.items():
        print(f"    [{mid}] {info['nome']} — Setor: {info['setor']}")

    ordens_criadas: list[str] = []

    # ------------------------------------------------------------------
    # 3. Ciclo de análise por máquina
    # ------------------------------------------------------------------
    for maquina_id in maquinas:
        _cabecalho(f"Analisando: {maquinas[maquina_id]['nome']}")

        # 3a. Ler sensores
        _secao(f"Leituras de sensor ({maquina_id})")
        resp_sensor = await session.call_tool("ler_sensores", {"maquina_id": maquina_id})
        leitura: dict[str, Any] = json.loads(resp_sensor.content[0].text)
        _json_pretty(leitura)

        # 3b. Diagnóstico baseado nas leituras
        _secao("Diagnóstico do agente")
        diagnostico, acoes = analisar_status(maquina_id, leitura)
        print(f"\n  Status  : {leitura.get('status', '?').upper()}")
        print(f"  Análise : {diagnostico}")
        if acoes:
            print("  Ações   :")
            for acao in acoes:
                print(f"    → {acao}")

        # 3c. Consultar histórico de alertas
        _secao(f"Histórico de alertas — últimos 30 dias ({maquina_id})")
        resp_hist = await session.call_tool(
            "historico_alertas", {"maquina_id": maquina_id, "dias": 30}
        )
        historico: dict[str, Any] = json.loads(resp_hist.content[0].text)
        total_alertas = historico.get("total", 0)
        print(f"\n  Total de alertas: {total_alertas}")
        for alerta in historico.get("alertas", []):
            resolvido = "✓" if alerta["resolvido"] else "✗"
            print(
                f"    [{resolvido}] {alerta['data']} — {alerta['tipo']} "
                f"({alerta['valor']} {alerta['unidade']})"
            )

        # 3d. Criar OS se necessário (alerta ou crítico)
        status = leitura.get("status", "normal")
        if status in ("alerta", "critico"):
            _secao(f"Programando manutenção — {maquina_id}")

            urgencia = determinar_urgencia(status)
            tipo = determinar_tipo_manutencao(status)
            descricao = f"{diagnostico} Alertas recorrentes: {total_alertas}."

            resp_os = await session.call_tool(
                "programar_manutencao",
                {
                    "maquina_id": maquina_id,
                    "tipo": tipo,
                    "urgencia": urgencia,
                    "descricao": descricao,
                },
            )
            os_resultado: dict[str, Any] = json.loads(resp_os.content[0].text)
            os_id = os_resultado.get("os", {}).get("os_id", "?")
            print(f"\n  {os_resultado.get('mensagem', '')}")
            ordens_criadas.append(os_id)

    # ------------------------------------------------------------------
    # 4. Resumo final
    # ------------------------------------------------------------------
    _cabecalho("RESUMO DA INSPEÇÃO")
    print(f"\n  Máquinas inspecionadas : {len(maquinas)}")
    print(f"  Ordens de serviço criadas: {len(ordens_criadas)}")
    if ordens_criadas:
        for os_id in ordens_criadas:
            print(f"    • {os_id}")
    print()
