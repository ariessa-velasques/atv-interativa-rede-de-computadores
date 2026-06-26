# Manutenção Preditiva com Agente IA — Prova de Conceito MCP

> **Disciplina:** Redes de Computadores — Universidade Federal do Pampa (Unipampa)
>
> **Tema base:** Avaliação Comparativa de Protocolos de Comunicação em IoT:
> MQTT, HTTP, CoAP e MCP sob a Perspectiva de Desempenho

---

## Sumário

1. [Situação Prática](#1-situação-prática)
2. [Por que MCP foi escolhido](#2-por-que-mcp-foi-escolhido)
3. [Comparação dos Quatro Protocolos](#3-comparação-dos-quatro-protocolos)
4. [Diagrama de Fluxo de Comunicação](#4-diagrama-de-fluxo-de-comunicação)
5. [Estrutura do Repositório](#5-estrutura-do-repositório)
6. [Como Executar](#6-como-executar)
7. [Base Teórica — Referência ao Slide Original](#7-base-teórica--referência-ao-slide-original)
8. [Referências](#8-referências)

---

## 1. Situação Prática

### Cenário: Sistema de Manutenção Preditiva com Agente IA em Indústria 4.0

Uma planta industrial de médio porte possui três máquinas críticas — um torno CNC, uma prensa
hidráulica e um robô de solda — cada uma equipada com sensores de temperatura, vibração, corrente
elétrica e pressão hidráulica. Um **agente de inteligência artificial** é responsável por:

1. **Monitorar** as leituras dos sensores em tempo real.
2. **Detectar anomalias** (superaquecimento, vibração excessiva, sobrecarga elétrica).
3. **Consultar o histórico** de alertas para identificar padrões de falha recorrentes.
4. **Verificar o estoque** de peças de reposição antes de acionar a equipe.
5. **Criar automaticamente** Ordens de Serviço (OS) com prioridade e tipo adequados.

O agente não é um script fixo — ele descobre dinamicamente o que pode fazer (quais "ferramentas"
estão disponíveis), invoca essas ferramentas com os parâmetros corretos e interpreta as respostas
estruturadas para tomar decisões. Essa capacidade de **orquestração dinâmica** é o diferencial
que define a escolha do protocolo.

---

## 2. Por que MCP foi escolhido

> **Protocolo escolhido: MCP (Model Context Protocol)**

### Justificativa técnica

O **Model Context Protocol** é um protocolo aberto criado pela Anthropic em novembro de 2024
para padronizar a comunicação entre agentes de IA (LLMs) e ferramentas/serviços externos.
Ele funciona sobre **JSON-RPC 2.0** e suporta dois transportes: **stdio** (para processos locais,
latência < 15 ms) e **HTTP com SSE** (para servidores remotos).

#### Por que os outros três foram descartados neste cenário:

| Protocolo | Motivo do descarte para o cenário |
|-----------|-----------------------------------|
| **MQTT** | Excelente para telemetria sensor→broker, mas não possui conceito de "ferramentas" com esquema tipado. Um agente precisaria de um protocolo customizado adicional por cima do MQTT. |
| **HTTP/REST** | Funcional, mas sem descoberta dinâmica de capacidades — o agente precisaria hardcodar cada endpoint. Alto consumo de recursos (11,94% CPU, 65 MB conforme benchmark do slide). |
| **CoAP** | Projetado para dispositivos com bateria em redes instáveis. Sem suporte a esquema de invocação de ferramentas. UDP traz risco de perda de mensagens em comandos críticos como "criar OS". |

#### Por que MCP vence:

1. **Descoberta dinâmica de ferramentas (`tools/list`):** o agente descobre o que pode fazer sem configuração manual, adaptando-se a diferentes ambientes industriais.

2. **Esquema JSON tipado por ferramenta:** cada ferramenta expõe nome, descrição e `inputSchema` (JSON Schema). O agente sabe exatamente quais parâmetros são esperados.

3. **Request-response estruturado:** diferente de MQTT (pub/sub assíncrono), MCP garante que cada chamada de ferramenta tenha uma resposta diretamente associada — essencial para operações como "programar manutenção" que exigem confirmação.

4. **Agnóstico de LLM:** o mesmo servidor MCP industrial funciona com Claude, GPT-4o, Gemini ou qualquer agente compatível com o padrão aberto.

5. **Latência desprezível em stdio:** para comunicação local agente-servidor, o transporte stdio elimina qualquer overhead de rede, resultando em latência < 15 ms.

6. **Padrão de fato para agentes IA:** adotado por Anthropic, OpenAI, Google, Microsoft e dezenas de ferramentas em 2025–2026, tornando o investimento em servidores MCP altamente reutilizável.

### Quando os outros protocolos seriam a escolha certa

- **MQTT** continuaria sendo ideal na **camada de sensores** (telemetria bruta sensor→broker). Uma arquitetura completa poderia combinar MQTT para coleta de dados e MCP para orquestração do agente.
- **HTTP/REST** seria adequado para **integrações com sistemas externos** (ERP, dashboards web) onde a ubiquidade e a infraestrutura HTTP existente superam o overhead.
- **CoAP** seria a escolha em cenários com **sensores de bateria em campo aberto** (agricultura de precisão, monitoramento ambiental remoto) onde cada byte conta.

---

## 3. Comparação dos Quatro Protocolos

A comparação detalhada, com tabelas de pontuação e análise individual de cada protocolo
aplicada ao cenário, está em [`docs/comparacao_protocolos.md`](docs/comparacao_protocolos.md).

### Resumo rápido (cenário: manutenção preditiva com agente IA)

| Critério                              | MQTT  | HTTP  | CoAP  | **MCP** |
|---------------------------------------|:-----:|:-----:|:-----:|:-------:|
| Telemetria contínua de sensores       | ✅✅✅   | ✅✅    | ✅✅✅   | ✅✅     |
| Invocação estruturada de ações        | ❌     | ✅✅    | ❌     | **✅✅✅** |
| Descoberta dinâmica de capacidades    | ❌     | ❌     | ❌     | **✅✅✅** |
| Integração nativa com agentes IA      | ❌     | ✅     | ❌     | **✅✅✅** |
| Eficiência em dispositivos restritos  | ✅✅✅   | ✅✅    | ✅✅✅   | ✅✅     |
| Confiabilidade de entrega             | ✅✅✅   | ✅✅✅   | ✅✅    | ✅✅✅    |
| **Adequação ao cenário**              | ✅✅✅   | ✅✅✅   | ✅✅    | **✅✅✅✅✅** |

### Dados de benchmark do slide de referência

| Métrica         | MQTT     | HTTP      | CoAP     |
|-----------------|----------|-----------|----------|
| CPU             | 7,45%    | 11,94%    | 99,5%*   |
| Memória         | 34,89 MB | 65,12 MB  | —        |
| Latência média  | 98,3 ms  | 243,5 ms  | 87,9 ms  |
| Tráfego total   | 521,7 KB | 1.543,2 KB | —       |
| Taxa de sucesso | 99,8%    | 100%      | —        |

> \* CPU anormalmente alta do CoAP — provavelmente atribuída ao overhead de tratamento de
> confiabilidade em UDP pelo aiocoap no cenário de 50 clientes simultâneos.

> MCP não foi incluído no benchmark original (protocolo de 2024, fora do escopo do slide),
> mas a latência local via stdio é estimada em < 15 ms para chamadas de ferramenta.

---

## 4. Diagrama de Fluxo de Comunicação

O diagrama abaixo ilustra o ciclo completo de uma inspeção pelo agente MCP:

```mermaid
sequenceDiagram
    participant Agente as Agente IA<br/>(Cliente MCP)
    participant Servidor as Servidor MCP<br/>(Ferramentas Industriais)
    participant Simulador as Sensores /<br/>Banco de Dados

    Note over Agente,Servidor: Handshake MCP (JSON-RPC 2.0 via stdio)
    Agente->>Servidor: initialize { capabilities }
    Servidor-->>Agente: { serverInfo, capabilities }

    Note over Agente,Servidor: Fase 1 — Descoberta de Ferramentas
    Agente->>Servidor: tools/list
    Servidor-->>Agente: [listar_maquinas, ler_sensores,<br/>historico_alertas,<br/>consultar_estoque_pecas,<br/>programar_manutencao]

    Note over Agente,Servidor: Fase 2 — Inspeção da Máquina 02 (alerta)
    Agente->>Servidor: tools/call: ler_sensores("maquina_02")
    Servidor->>Simulador: obter_leitura("maquina_02")
    Simulador-->>Servidor: { temperatura: 88.7°C, status: "alerta" }
    Servidor-->>Agente: { temperatura: 88.7°C, vibracao: 5.3 mm/s, ... }

    Agente->>Servidor: tools/call: historico_alertas("maquina_02", dias=30)
    Servidor->>Simulador: obter_historico("maquina_02", 30)
    Simulador-->>Servidor: [3 alertas, 2 não resolvidos]
    Servidor-->>Agente: { total: 3, alertas: [...] }

    Note over Agente: Agente analisa padrão:<br/>reincidência de superaquecimento
    Agente->>Servidor: tools/call: consultar_estoque_pecas("filtro_oleo_hf6")
    Servidor->>Simulador: consultar_estoque("filtro_oleo_hf6")
    Simulador-->>Servidor: { disponivel: true, quantidade: 3 }
    Servidor-->>Agente: { encontrado: true, disponivel: true }

    Note over Agente,Servidor: Fase 3 — Ação: Criação de Ordem de Serviço
    Agente->>Servidor: tools/call: programar_manutencao<br/>("maquina_02", tipo="preditiva", urgencia="media")
    Servidor->>Simulador: registrar OS no banco
    Servidor-->>Agente: { sucesso: true, os_id: "OS-4872" }

    Note over Agente: Resumo: 3 máquinas inspecionadas,<br/>2 OS criadas automaticamente
```

---

## 5. Estrutura do Repositório

```
.
├── .gitignore
├── requirements.txt
├── README.md                        ← Este arquivo
│
├── docs/
│   └── comparacao_protocolos.md    ← Análise detalhada dos 4 protocolos
│
└── src/
    ├── simulador/
    │   └── dados_sensores.py       ← Gerador de leituras e histórico de sensores
    │
    ├── mcp_server/
    │   └── server.py               ← Servidor MCP com 5 ferramentas industriais
    │
    ├── agente/
    │   └── assistente.py           ← Lógica do agente (cliente MCP)
    │
    └── demo/
        └── demo_completa.py        ← Ponto de entrada: demo end-to-end
```

---

## 6. Como Executar

### Pré-requisitos

- Python 3.10 ou superior
- pip

### Instalação

```bash
# Clone o repositório
git clone <url-do-repositorio>
cd atv-interativa-rede-de-computadores

# Crie e ative um ambiente virtual (recomendado)
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
# .venv\Scripts\activate    # Windows

# Instale as dependências
pip install -r requirements.txt
```

### Executar a demonstração completa

```bash
python src/demo/demo_completa.py
```

A demo irá:
1. Iniciar o servidor MCP como subprocesso (via stdio).
2. Realizar o handshake JSON-RPC 2.0.
3. Descobrir as 5 ferramentas disponíveis.
4. Inspecionar as 3 máquinas (uma normal, uma em alerta, uma crítica).
5. Criar automaticamente 2 Ordens de Serviço.
6. Exibir o resumo final.

### Executar o simulador isoladamente

```bash
python src/simulador/dados_sensores.py
```

Imprime um snapshot das leituras de todas as máquinas.

### Executar o servidor MCP manualmente

```bash
python src/mcp_server/server.py
```

O servidor aguarda conexões MCP via stdin. Em condições normais,
é iniciado automaticamente pela demo.

---

## 7. Base Teórica — Referência ao Slide Original

Este trabalho se baseia no slide **"Avaliação Comparativa de Protocolos de Comunicação em IoT:
MQTT, HTTP e CoAP sob a Perspectiva de Desempenho"**, cujo cenário de benchmark foi:

- **Aplicação testada:** rastreamento de entregas
- **Clientes simultâneos:** 1 / 10 / 50
- **Tamanhos de payload:** 50 / 200 / 1.024 bytes

### Resultados sintetizados do benchmark (cenário 50 clientes, 200 bytes)

| Protocolo | CPU      | Memória   | Latência | Tráfego   | Sucesso |
|-----------|----------|-----------|----------|-----------|---------|
| MQTT      | 7,45%    | 34,89 MB  | 98,3 ms  | 521,7 KB  | 99,8%   |
| HTTP      | 11,94%   | 65,12 MB  | 243,5 ms | 1.543,2 KB | 100%   |
| CoAP      | 99,5%*   | —         | 87,9 ms  | —         | —       |

> O slide não incluía MCP (protocolo lançado em nov/2024, após a produção do material).
> Este trabalho o adiciona como quarto candidato, comparando-o com base nas especificações
> oficiais e no contexto do cenário proposto.

### Conexão entre benchmark e escolha do protocolo

O benchmark demonstrou que MQTT tem o **melhor equilíbrio** entre CPU, memória e latência
para IoT tradicional. Porém, o cenário deste trabalho vai além da telemetria: exige um agente
capaz de **orquestrar ações** sobre múltiplos sistemas. Nessa nova dimensão — integração de
agentes IA com ferramentas —, MCP é a evolução natural, complementando (não substituindo)
MQTT na pilha de protocolos de uma planta industrial moderna.

---

## 8. Referências

- **Model Context Protocol — Especificação Oficial:** https://modelcontextprotocol.io/specification/2025-11-25
- **MCP Python SDK:** https://github.com/modelcontextprotocol/python-sdk
- **Wikipedia — Model Context Protocol:** https://en.wikipedia.org/wiki/Model_Context_Protocol
- **Wandb — MCP: Origins, functionality, and impact:** https://wandb.ai/onlineinference/mcp/reports/The-Model-Context-Protocol-MCP-by-Anthropic-Origins-functionality-and-impact--VmlldzoxMTY5NDI4MQ
- **IBM — What is MCP:** https://www.ibm.com/think/topics/model-context-protocol
- **MQTT.org — Especificação MQTT 5.0:** https://mqtt.org/mqtt-specification/
- **RFC 7252 — CoAP:** https://datatracker.ietf.org/doc/html/rfc7252
- **RFC 2616 — HTTP/1.1:** https://datatracker.ietf.org/doc/html/rfc2616
- **JSON-RPC 2.0 Specification:** https://www.jsonrpc.org/specification
