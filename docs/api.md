# API

A API é um FastAPI (`bula_clara/api.py`) servido pelo uvicorn com **um worker só**. Em produção ela fica atrás do
Caddy, que recebe `https://<domínio>/api/...`, tira o `/api` e repassa para a porta 8000. Por isso o app chama
`/api/perguntar` e a rota no código é `/perguntar`.

## Rotas

| Rota | Entrada | Limites | Saída | Passa pela fila |
|---|---|---|---|---|
| `GET /saude` | — | leve | `ok`, nome do modelo (`llm`), `dados_de_exemplo`, `aviso_legal` e os contatos de emergência | não |
| `GET /medicamentos` | — | leve | Lista de `{id, nome}` dos remédios da base, em ordem alfabética | não |
| `GET /medicamentos/{id}` | `id` no formato `^[a-z0-9_+]{1,60}$` (ex.: `losartana`, `drospirenona+etinilestradiol`); nomes comerciais conhecidos também valem | leve · `404` fora da base · `422` fora do formato | Ficha: nome, versão da bula (`MM/AAAA`) e as seções na ordem da RDC 47/2009 | não |
| `POST /perguntar` | JSON: `pergunta` (1 a 500 caracteres) e `medicamentos_em_uso` (até 20 nomes de 1 a 80 caracteres) | pesada | Uma das quatro respostas do [contrato](#contrato-da-resposta) | sim |
| `POST /ler-caixa` | multipart: `imagem` | pesada · 5 MB · 25 milhões de pixels · proporção até 20:1 | O remédio mais provável, outros candidatos, concentrações lidas (`50mg`), `fora_da_base` e uma mensagem | sim |
| `POST /transcrever` | multipart: `audio` (wav, mp3, ogg/opus, m4a, webm, mp4) | pesada · 2 MB · 60 s | `texto` e `duracao_s` | sim |
| `POST /perguntar-multimodal` | multipart: `pergunta`, `medicamentos_em_uso` (separados por vírgula), `imagem`, `audio` | pesada · mesmos limites da foto e do áudio | Responde direto, sem confirmação. Fica para a CLI e demonstrações; o app não usa | sim |
| `POST /falar` | JSON: `texto` (1 a 3.000 caracteres) | leve | Áudio gerado pela voz offline do sistema (pyttsx3). **Desligada em produção** (`BULA_FALAR=0`, responde `404`): o app fala com a voz do próprio aparelho | não |
| `GET /docs`, `GET /openapi.json` | — | — | Só existem com `BULA_DEBUG=1`, que também devolve o trace dos agentes. Nunca em produção | — |

!!! note "Foto e áudio juntos no `/perguntar-multimodal`"
    A API aceita até 5 MB de foto mais 2 MB de áudio nessa rota, mas o Caddy recusa qualquer corpo acima de 6 MB.
    Em produção, um envio com foto e áudio grandes ao mesmo tempo para no Caddy com `413`. O app não é afetado: ele
    manda a foto e o áudio separados, pelo `/ler-caixa` e pelo `/transcrever`.

### Códigos de erro

| Código | Quando | Quem responde |
|---|---|---|
| `404` | Remédio fora da base na ficha; `/falar` desligada; qualquer caminho fora de `/api/*` | API ou Caddy |
| `413` | Corpo acima de 6 MB (Caddy); arquivo acima do limite da rota, pelo `Content-Length` ou lido em blocos; imagem acima de 25 milhões de pixels; áudio acima de 60 s | Caddy ou API |
| `422` | Corpo fora do contrato (Pydantic); arquivo vazio; arquivo que não é imagem; proporção acima de 20:1; áudio que o decodificador não entende | API |
| `429` | Limite por IP estourado. Vem com `Retry-After` em segundos | API |
| `503` | Fila cheia. Vem com `Retry-After: 10` | API |

Toda resposta da API sai com `Cache-Control: no-store`, inclusive os erros.

## O caminho de um pedido

Do lado de fora para dentro, cada camada pode encerrar o pedido antes da seguinte. O CORS é a camada mais externa de
propósito: até um `429` ou um `503` sai com o cabeçalho, e o app consegue ler o erro.

```mermaid
flowchart TB
    IN(["POST https://domínio/api/perguntar"]) --> C1
    C1{"Caddy<br/>corpo até 6 MB?<br/>caminho em /api/*?"} -->|não| E1["413 ou 404<br/>sem log de acesso"]
    C1 -->|"sim · tira o /api<br/>repassa para api:8000"| U["uvicorn<br/>X-Forwarded-For aceito só de 172.28.0.2"]
    U --> M1["CORS<br/>só a origem do app · GET e POST<br/>Content-Type · preflight em cache por 24 h"]
    M1 --> M2["Log de acesso<br/>método, rota genérica, status, ms<br/>nunca a URL nem o corpo"]
    M2 --> M3{"Limite por IP<br/>janela deslizante de 60 s"}
    M3 -->|"estourou"| E3["429 + Retry-After"]
    M3 -->|ok| M4{"Content-Length acima<br/>do limite da rota + 64 KB?"}
    M4 -->|sim| E4["413"]
    M4 -->|não| M5["Cache-Control: no-store"]
    M5 --> V{"Validação Pydantic<br/>extra=forbid"}
    V -->|inválido| E5["422"]
    V -->|ok| F{"Fila das rotas pesadas<br/>1 rodando + 3 esperando"}
    F -->|cheia| E6["503 + Retry-After: 10"]
    F -->|vaga| R["Orquestrador · 6 agentes<br/>em thread, fora do laço de eventos"]
    R --> OUT(["200 · resposta do contrato"])
```

## Limites e fila

Os números ficam em `bula_clara/config.py` e quase todos podem ser trocados por variável de ambiente.

| O quê | Valor | Variável | Por quê |
|---|---|---|---|
| Rotas pesadas por IP | 60 por minuto | `BULA_LIMITE_PESADO_POR_MINUTO` | Só contra um cliente descontrolado. Folgado porque uma turma inteira no Wi-Fi da faculdade sai por um IP só |
| Rotas leves por IP | 300 por minuto | `BULA_LIMITE_LEVE_POR_MINUTO` | O mesmo. O preflight do CORS (`OPTIONS`) não conta |
| Limite por IP ligado | sim | `BULA_LIMITE_POR_IP` | Desligado só nos testes |
| Gerações ao mesmo tempo | 1 | — | Uma VM de 2 vCPUs e 4 GB não aguenta duas gerações juntas |
| Pedidos esperando | 3 | `BULA_FILA_ESPERANDO` | Acima disso, `503` na hora, em vez de deixar a pessoa esperando minutos |
| Foto | 5 MB e 25 milhões de pixels | — | Protege contra "bomba de descompressão" |
| Áudio | 2 MB e 60 s | — | A duração é medida antes de transcrever, primeiro pelo cabeçalho e depois pelas amostras |
| Pergunta | 500 caracteres | — | |
| Remédios em uso | 20 nomes de até 80 caracteres | — | |
| IPs lembrados pelo limite | 10.000 | — | Acima disso, os IPs parados há mais de 60 s são esquecidos |

A fila e o limite por IP guardam tudo em memória, o que funciona porque a API roda com um worker só. A fila conta quem
está dentro (rodando ou esperando) e, se já houver 4, recusa o pedido:

```mermaid
stateDiagram-v2
    [*] --> Chegou
    Chegou --> Recusado: já há 4 dentro
    Recusado --> [*]: 503 · Retry-After 10
    Chegou --> Esperando: menos de 4 dentro
    Esperando --> Rodando: o semáforo libera a vaga
    Rodando --> [*]: terminou ou deu erro · sai da contagem
```

As rotas pesadas são as que usam o modelo, o OCR ou o Whisper: `/perguntar`, `/perguntar-multimodal`, `/ler-caixa` e
`/transcrever`. Decodificar a foto e rodar o OCR também acontecem em thread, para não travar as rotas leves.

## Contrato da resposta

O `/perguntar` devolve um de quatro tipos, separados pelo campo `tipo`. O app valida a resposta com o mesmo contrato
em zod e trata qualquer coisa fora dele como erro. As respostas gravadas que os testes do app usam
(`frontend/apps/web/e2e/cenarios/`) são geradas pelo backend e validadas pelos dois lados: se um lado mudar sem o
outro, o CI quebra.

```mermaid
classDiagram
    direction TB
    class Resposta {
        <<união por tipo>>
    }
    class RespostaNormal {
        tipo = "resposta"
        frase_resposta: str
        explicacao: str
        avisos: list~str~
        medicamentos: list~str~
        considerados_da_lista: list~str~
        interacoes: list~Interacao~
        trechos: list~Trecho~
        bulas: list~BulaUsada~
        passos: list~str~
        aviso_legal: str
        trace: Trace ou null
    }
    class RespostaEmergencia {
        tipo = "emergencia"
        categoria_risco = "emergencia"
        titulo: str
        mensagem: str
        contatos: list~Contato~
        enquanto_espera: EnquantoEspera ou null
        aviso_legal: str
    }
    class RespostaBloqueio {
        tipo = "bloqueio"
        categoria_risco: alteracao_dose ou grupo_especial
        titulo: str
        mensagem: str
        aviso_legal: str
    }
    class RespostaSemResposta {
        tipo = "sem_resposta"
        motivo: remedio_nao_identificado ou sem_informacao
        titulo: str ou null
        mensagem: str
        aviso_legal: str
    }
    class Trecho {
        numero: int
        medicamento: str
        secao: int 1 a 9
    }
    class Interacao {
        remedios: par de nomes
        secao: contraindicacao, precaucoes_interacoes ou null
        evidencia: frase e remédio da bula
    }
    class BulaUsada {
        medicamento: str
        versao: MM/AAAA ou null
    }
    class Contato {
        numero: str
        nome: str
        detalhe: str ou null
    }
    Resposta <|-- RespostaNormal
    Resposta <|-- RespostaEmergencia
    Resposta <|-- RespostaBloqueio
    Resposta <|-- RespostaSemResposta
    RespostaNormal *-- Trecho
    RespostaNormal *-- Interacao
    RespostaNormal *-- BulaUsada
    RespostaEmergencia *-- Contato
```

Como cada tipo é escolhido:

| Situação | Tipo |
|---|---|
| A Segurança pré encontrou autolesão ou intoxicação | `emergencia`, com os contatos na ordem da regra (CVV primeiro na autolesão; SAMU e Disque-Intoxicação na intoxicação, com "Não provoque vômito sem orientação") |
| A Segurança pré encontrou pedido de mudar a dose ou grupo especial | `bloqueio` |
| Nenhum remédio identificado | `sem_resposta` com `remedio_nao_identificado` |
| Nenhum trecho encontrado, ou o modelo respondeu "Não encontrei", e não há interação para mostrar | `sem_resposta` com `sem_informacao` |
| O resto | `resposta`. A primeira frase vira `frase_resposta`, o resto vira `explicacao` |

Todos os textos de emergência, bloqueio e "sem resposta" vêm da API (`bula_clara/agentes/seguranca.py`), nunca do app.
Assim um texto de segurança tem um lugar só para ser revisado. Os `passos` são a explicação curta do que o sistema fez
("Identificamos: Ibuprofeno e Varfarina.", "Lemos a seção 4 das duas bulas.", "Checamos se uma bula fala da outra.",
"Conferimos as regras de segurança.").

Exemplo: a resposta gravada `e2e/cenarios/interacao.json`, gerada pelo backend com as bulas fictícias de teste
(por isso o texto diz "de teste"):

```json
{
  "tipo": "resposta",
  "categoria_risco": null,
  "frase_resposta": "Cuidados de teste antes do uso do Losartana.",
  "explicacao": "Anti-inflamatórios como ibuprofeno podem diminuir o efeito da losartana de teste. [1] Cuidados de teste antes do uso do Ibuprofeno. O uso com anti-hipertensivos pode reduzir o efeito desses medicamentos de teste. [2]",
  "avisos": [],
  "medicamentos": [
    "Ibuprofeno",
    "Losartana"
  ],
  "considerados_da_lista": [],
  "interacoes": [
    {
      "remedios": [
        "Ibuprofeno",
        "Losartana"
      ],
      "secao": "precaucoes_interacoes",
      "evidencia": {
        "frase": "O uso com anti-hipertensivos pode reduzir o efeito desses medicamentos de teste.",
        "remedio": "Ibuprofeno"
      }
    }
  ],
  "trechos": [
    {
      "numero": 1,
      "medicamento": "Losartana",
      "secao": 4
    },
    {
      "numero": 2,
      "medicamento": "Ibuprofeno",
      "secao": 4
    }
  ],
  "bulas": [
    {
      "medicamento": "Losartana",
      "versao": null
    },
    {
      "medicamento": "Ibuprofeno",
      "versao": null
    }
  ],
  "passos": [
    "Identificamos: Ibuprofeno e Losartana.",
    "Lemos a seção 4 das duas bulas.",
    "Checamos se uma bula fala da outra.",
    "Conferimos as regras de segurança."
  ],
  "aviso_legal": "Projeto acadêmico. Não substitui médico ou farmacêutico. Emergência: SAMU 192 · Disque-Intoxicação 0800 722 6001.",
  "trace": null
}
```

## Início da API

Com `BULA_AQUECER=1` (ligado na imagem de produção), a API carrega tudo antes de aceitar o primeiro pedido: o índice e
o modelo de embeddings, uma geração de 1 token no Ollama (para o modelo já estar na memória) e o Whisper. Por isso o
healthcheck do contêiner tem 300 s de tolerância no início. O índice do Chroma é copiado da imagem para o `/tmp` ao
iniciar, porque o contêiner é somente leitura e o Chroma abre o índice para escrita.
