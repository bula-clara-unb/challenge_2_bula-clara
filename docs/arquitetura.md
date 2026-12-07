# Arquitetura

Esta página vai do geral ao detalhe: primeiro quem usa o Bula Clara e de onde vêm as bulas, depois onde cada parte
roda, como os seis agentes se dividem e, por fim, o caminho de uma pergunta do começo ao fim. As decisões e os
limites de capacidade estão em [System design](system-design.md).

## Contexto

A pessoa pergunta por texto, foto da caixa ou voz. O Bula Clara responde só com o que está na bula oficial da ANVISA
e, quando o caso pede, encaminha para um farmacêutico, um médico ou um serviço de emergência.

```mermaid
flowchart LR
    P([Pessoa que toma remédio]) -->|pergunta por texto, foto ou voz| BC[Bula Clara]
    BC -->|resposta simples com a fonte| P
    ANVISA[(Bulário Eletrônico e<br/>Dados Abertos da ANVISA)] -->|bulas oficiais em PDF| BC
    BC -.->|encaminha| PROF([Farmacêutico ou médico])
    BC -.->|emergência| SAMU([SAMU 192 · Disque-Intoxicação<br/>CVV 188])
```

## Contêineres e implantação

O app é um PWA em React servido pela Vercel. A Vercel entrega só os arquivos estáticos: a pergunta, a foto e o áudio
vão do navegador direto para a nossa VM na Azure, por HTTPS, sem passar por ela ([Ética](etica.md)). Na VM, o Caddy é
a única porta de entrada. A API e o Ollama ficam numa rede Docker interna (`internal: true` no
`deploy/compose.prod.yml`), sem saída para a internet.

```mermaid
flowchart TB
    subgraph Celular
        APP[App web PWA<br/>React]
    end
    subgraph Vercel
        EST[Arquivos estáticos<br/>HTML, JS, CSS]
    end
    subgraph VM["VM na Azure · Standard_B2ls_v2 · 2 vCPUs, 4 GB, sem GPU"]
        CADDY[Caddy<br/>HTTPS]
        subgraph interna["rede interna, sem saída para a internet"]
            API[API FastAPI<br/>6 agentes · ChromaDB<br/>Tesseract · Whisper]
            OLL[Ollama<br/>Qwen2.5-1.5B + LoRA<br/>GGUF Q4_K_M]
        end
    end
    GHCR[(GHCR<br/>imagens da API e do Ollama)]
    EST -->|passo 1: baixa o app| APP
    APP -->|passo 2: pergunta, foto e voz · HTTPS direto| CADDY
    CADDY --> API --> OLL
    GHCR -.->|deploy| VM
```

Detalhes de imagens, variáveis e deploy em [Docker, deploy e CI/CD](docker.md).

## Os seis agentes

Só um agente escreve texto com LLM: o Simplificador. Os outros cinco são regras, busca ou embeddings, o que deixa a
segurança e a identificação do remédio previsíveis e fáceis de testar. Foto e voz não são agentes da pergunta: viram
texto antes (OCR e Whisper, dentro da própria API) e a pessoa confirma o que foi lido ou ouvido antes de perguntar.

```mermaid
flowchart TD
    FOTO[Foto da caixa] --> OCR[OCR Tesseract] --> CONF{A pessoa confirma?}
    VOZ[Pergunta falada] --> WH[Whisper small] --> CONF
    TXT[Pergunta digitada] --> S1
    CONF -->|sim| S1
    S1[1 · Segurança pré<br/>regras] -->|emergência, autolesão,<br/>mudança de dose ou<br/>grupo especial| BLOQ[[Resposta de bloqueio<br/>SAMU, CVV ou profissional]]
    S1 --> ID[2 · Identificador<br/>apelidos + difflib]
    ID --> REC[3 · Recuperador<br/>embeddings + ChromaDB]
    REC --> INT[4 · Interações<br/>busca determinística]
    INT --> SIM[5 · Simplificador<br/>LLM: Qwen + LoRA]
    SIM --> S6[6 · Segurança pós<br/>regras]
    S6 --> RESP[[Resposta com citações<br/>e avisos]]
    classDef llm stroke:#1D56B8,stroke-width:4px
    classDef seg stroke:#D1242F,stroke-width:3px,stroke-dasharray:6 3
    class SIM llm
    class S1,S6 seg
```

| # | Agente | O que faz | Modelo |
|---|---|---|---|
| 1 | Segurança pré | Para a consulta em emergência, autolesão, pedido de mudar a dose ou grupo especial (gestantes, lactantes, crianças e idosos) | Nenhum: expressões regulares |
| 2 | Identificador | Descobre o remédio, aceitando nome comercial e erro de digitação | Nenhum: apelidos + `difflib` (semelhança ≥ 0,8) |
| 3 | Recuperador | Escolhe as seções da bula pela intenção da pergunta e busca os trechos | `paraphrase-multilingual-MiniLM-L12-v2` + ChromaDB (TF-IDF como reserva) |
| 4 | Interações | Procura um remédio na seção de interações da bula do outro | Nenhum: busca determinística no texto |
| 5 | Simplificador | Escreve a resposta simples a partir dos trechos, citando `[n]` | Qwen2.5-1.5B-Instruct + LoRA do grupo (Ollama, GGUF) |
| 6 | Segurança pós | Confere doses contra a bula, tira frases de risco e põe os avisos | Nenhum: regras |

O código de cada um está em `bula_clara/agentes/`, e a ordem é a do `Orquestrador`
(`bula_clara/agentes/orquestrador.py`). Se a Segurança pré bloquear, o pipeline para ali e nenhum outro agente roda.

## Uma pergunta do começo ao fim

A chamada passa pelo Caddy, que repassa `/api/perguntar` para o `/perguntar` da API; ele ficou fora do
diagrama para caber na tela.

```mermaid
sequenceDiagram
    autonumber
    actor P as Pessoa
    participant A as App
    participant API as API
    participant CH as ChromaDB
    participant LLM as Ollama
    P->>A: Posso tomar ibuprofeno<br/>com varfarina?
    A->>API: POST /api/perguntar
    Note over API: Segurança pré<br/>Identificador
    API->>CH: busca trechos
    CH-->>API: trechos [1] a [4]
    Note over API: Interações<br/>(frase da bula)
    API->>LLM: trechos + interações
    LLM-->>API: texto simples com [n]
    Note over API: Segurança pós<br/>(doses, avisos)
    API-->>A: resposta, avisos e fontes
    A-->>P: frase curta + aviso + fonte
```

## Para continuar

- [System design](system-design.md): requisitos, capacidade, decisões e como escalar.
- [Pipeline de ingestão](pipeline-ingestao.md): como as bulas viram trechos no ChromaDB.
- [Treino LoRA](treino-lora.md): de onde vem o modelo do Simplificador.
- [Docker, deploy e CI/CD](docker.md): imagens, VM e automações.
