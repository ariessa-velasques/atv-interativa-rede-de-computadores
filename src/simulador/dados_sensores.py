"""
Simulador de dados de sensores industriais.

Gera leituras fictícias (mas realistas) para três máquinas de uma linha
de produção, cobrindo três estados: normal, alerta e crítico.
Usado pelo servidor MCP como fonte de dados das ferramentas expostas.
"""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta
from typing import Any

# Semente fixa para resultados reproduzíveis nas demonstrações
_RNG = random.Random(42)


# ---------------------------------------------------------------------------
# Dados estáticos das máquinas
# ---------------------------------------------------------------------------

MAQUINAS: dict[str, dict[str, Any]] = {
    "maquina_01": {
        "nome": "Torno CNC Alpha-5",
        "setor": "Usinagem",
        "fabricante": "Romi",
        "ano_instalacao": 2019,
        "ultima_manutencao": "2026-05-10",
        "horas_operacao": 3280,
    },
    "maquina_02": {
        "nome": "Prensa Hidráulica PH-200",
        "setor": "Estamparia",
        "fabricante": "Schuler",
        "ano_instalacao": 2017,
        "ultima_manutencao": "2026-02-28",
        "horas_operacao": 8915,
    },
    "maquina_03": {
        "nome": "Robô de Solda RS-7",
        "setor": "Montagem",
        "fabricante": "KUKA",
        "ano_instalacao": 2021,
        "ultima_manutencao": "2026-06-01",
        "horas_operacao": 1640,
    },
}


# ---------------------------------------------------------------------------
# Leituras de sensores (simuladas por estado)
# ---------------------------------------------------------------------------

def _leitura_normal(seed_offset: int = 0) -> dict[str, Any]:
    rng = random.Random(42 + seed_offset)
    return {
        "temperatura_c": round(rng.uniform(55.0, 72.0), 1),
        "vibracao_mm_s": round(rng.uniform(1.0, 3.5), 2),
        "corrente_a": round(rng.uniform(15.0, 22.0), 1),
        "pressao_bar": round(rng.uniform(4.8, 5.2), 2),
        "status": "normal",
    }


def _leitura_alerta(seed_offset: int = 0) -> dict[str, Any]:
    rng = random.Random(99 + seed_offset)
    return {
        "temperatura_c": round(rng.uniform(82.0, 91.0), 1),
        "vibracao_mm_s": round(rng.uniform(4.0, 6.5), 2),
        "corrente_a": round(rng.uniform(27.0, 31.0), 1),
        "pressao_bar": round(rng.uniform(6.0, 7.1), 2),
        "status": "alerta",
    }


def _leitura_critica(seed_offset: int = 0) -> dict[str, Any]:
    rng = random.Random(777 + seed_offset)
    return {
        "temperatura_c": round(rng.uniform(95.0, 110.0), 1),
        "vibracao_mm_s": round(rng.uniform(8.5, 14.0), 2),
        "corrente_a": round(rng.uniform(35.0, 42.0), 1),
        "pressao_bar": round(rng.uniform(8.0, 9.5), 2),
        "status": "critico",
    }


# Estado fixo por máquina para a demonstração ser didática
_ESTADO_POR_MAQUINA = {
    "maquina_01": _leitura_normal(seed_offset=1),
    "maquina_02": _leitura_alerta(seed_offset=2),
    "maquina_03": _leitura_critica(seed_offset=3),
}


def obter_leitura(maquina_id: str) -> dict[str, Any]:
    """Retorna leitura atual dos sensores da máquina requisitada."""
    if maquina_id not in MAQUINAS:
        raise ValueError(f"Máquina '{maquina_id}' não encontrada.")

    base = dict(MAQUINAS[maquina_id])
    sensores = dict(_ESTADO_POR_MAQUINA[maquina_id])
    sensores["timestamp"] = datetime.now().isoformat(timespec="seconds")
    base.update(sensores)
    return base


# ---------------------------------------------------------------------------
# Histórico de alertas (gerado deterministicamente)
# ---------------------------------------------------------------------------

_HISTORICO: dict[str, list[dict[str, Any]]] = {
    "maquina_01": [
        {
            "data": "2026-06-15",
            "tipo": "vibração elevada",
            "valor": 4.2,
            "unidade": "mm/s",
            "resolvido": True,
            "acao_tomada": "Rebalanceamento de eixo",
        }
    ],
    "maquina_02": [
        {
            "data": "2026-06-10",
            "tipo": "superaquecimento",
            "valor": 88.7,
            "unidade": "°C",
            "resolvido": True,
            "acao_tomada": "Limpeza do sistema de refrigeração",
        },
        {
            "data": "2026-06-20",
            "tipo": "superaquecimento",
            "valor": 91.3,
            "unidade": "°C",
            "resolvido": False,
            "acao_tomada": None,
        },
        {
            "data": "2026-06-24",
            "tipo": "corrente elevada",
            "valor": 29.8,
            "unidade": "A",
            "resolvido": False,
            "acao_tomada": None,
        },
    ],
    "maquina_03": [
        {
            "data": "2026-06-22",
            "tipo": "vibração crítica",
            "valor": 11.2,
            "unidade": "mm/s",
            "resolvido": False,
            "acao_tomada": None,
        },
        {
            "data": "2026-06-25",
            "tipo": "superaquecimento crítico",
            "valor": 107.4,
            "unidade": "°C",
            "resolvido": False,
            "acao_tomada": None,
        },
    ],
}


def obter_historico(maquina_id: str, dias: int = 30) -> list[dict[str, Any]]:
    """Retorna alertas dos últimos `dias` dias para a máquina."""
    if maquina_id not in MAQUINAS:
        raise ValueError(f"Máquina '{maquina_id}' não encontrada.")

    corte = date.today() - timedelta(days=dias)
    return [
        alerta
        for alerta in _HISTORICO.get(maquina_id, [])
        if date.fromisoformat(alerta["data"]) >= corte
    ]


# ---------------------------------------------------------------------------
# Estoque de peças de reposição
# ---------------------------------------------------------------------------

ESTOQUE_PECAS: dict[str, dict[str, Any]] = {
    "rolamento_6205": {"descricao": "Rolamento rígido de esferas 6205", "quantidade": 8, "lead_time_dias": 2},
    "filtro_oleo_hf6": {"descricao": "Filtro de óleo hidráulico HF-6", "quantidade": 3, "lead_time_dias": 1},
    "resistencia_aquecimento": {"descricao": "Resistência de aquecimento 2kW", "quantidade": 0, "lead_time_dias": 5},
    "sensor_temperatura_pt100": {"descricao": "Sonda PT100 de temperatura", "quantidade": 5, "lead_time_dias": 3},
    "correia_dentada_ht3": {"descricao": "Correia dentada HT3 2000mm", "quantidade": 2, "lead_time_dias": 4},
}


def consultar_estoque(peca: str) -> dict[str, Any]:
    """Verifica disponibilidade de uma peça no estoque."""
    peca_norm = peca.lower().replace(" ", "_")
    if peca_norm not in ESTOQUE_PECAS:
        return {"encontrado": False, "peca": peca}
    dados = dict(ESTOQUE_PECAS[peca_norm])
    dados["encontrado"] = True
    dados["disponivel"] = dados["quantidade"] > 0
    return dados


# ---------------------------------------------------------------------------
# Execução direta: imprime snapshot dos dados
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import json

    print("=== Snapshot do Sistema de Sensores ===\n")
    for mid in MAQUINAS:
        print(f"[{mid}]")
        print(json.dumps(obter_leitura(mid), indent=2, ensure_ascii=False))
        historico = obter_historico(mid, dias=30)
        print(f"  Alertas (últimos 30 dias): {len(historico)}")
        print()
