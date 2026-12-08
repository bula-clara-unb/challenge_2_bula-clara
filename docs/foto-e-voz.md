# Foto e voz

Foto da caixa e pergunta falada não são agentes do pipeline: as duas viram texto antes, dentro da própria API, e
**a pessoa confirma o que foi lido ou ouvido antes de perguntar**. Identificar o remédio errado é um dos riscos mais
graves do projeto ([Definições](definicoes.md)), e a confirmação é a defesa contra ele. Nada é respondido sem esse
passo: o `/ler-caixa` só diz qual remédio parece ser, e o `/transcrever` só devolve o texto.

```mermaid
sequenceDiagram
    autonumber
    actor P as Pessoa
    participant APP as App
    participant API as API
    P->>APP: fotografa a caixa
    APP->>API: POST /api/ler-caixa · JPEG
    Note over API: fila · OCR · Identificador
    API-->>APP: medicamento, candidatos,<br/>concentrações, mensagem
    APP->>P: É esse o remédio? Losartana 50mg
    alt confirma
        P->>APP: Sim
        APP->>API: POST /api/perguntar<br/>Para que serve losartana?
        API-->>APP: resposta
    else não é esse
        P->>APP: Digitar o nome
        APP->>P: volta para a tela, com o foco<br/>na caixa de pergunta
    end
```

## Foto da caixa (OCR)

O OCR é o Tesseract com o idioma português (`tesseract-ocr-por`, instalado na imagem da API). O código está em
`bula_clara/multimodal/ocr.py` e `bula_clara/agentes/leitor_imagem.py`.

```mermaid
flowchart TB
    F["foto JPEG do app<br/>até 5 MB"] --> V["abrir_imagem_segura<br/>até 25 milhões de pixels · proporção até 20:1<br/>confere o cabeçalho antes de decodificar"]
    V --> O["corrige a rotação pelo EXIF<br/>converte para RGB"]
    O --> PRE["pré-processamento<br/>cinza · autocontraste 2% · amplia até o lado menor ter 1.000 px<br/>sem passar de 25 milhões de pixels · nitidez"]
    PRE --> VAR["4 variantes<br/>normal · invertida · binarizada no limiar 140 · binarizada invertida"]
    VAR --> TES["Tesseract por · --psm 11<br/>texto esparso, sem ordem de leitura<br/>palavras com confiança acima de 30%"]
    TES --> ALT["cada palavra com a altura relativa<br/>à maior palavra real da foto"]
    ALT --> ID["Identificador · mesmo vocabulário e difflib<br/>nomes compostos em linhas separadas<br/>nome em destaque ganha"]
    ID --> C{"algum nome com<br/>semelhança ≥ 0,8?"}
    C -->|sim| OK["medicamento + candidatos<br/>+ concentrações (50mg, 500mg/ml)"]
    C -->|não| G{"foto deitada ou<br/>menos de 4 palavras legíveis?"}
    G -->|sim| ROT["gira 90° e 270°<br/>só normal e invertida"]
    ROT --> ID
    G -->|"não, li texto"| FORA["fora_da_base: Consegui ler a caixa,<br/>mas esse remédio ainda não está no Bula Clara"]
    G -->|"já girou e nada"| NAO["Não consegui ler o nome do remédio.<br/>Tente de frente, bem iluminada, sem reflexo"]
```

Decisões que pesam no resultado:

- **O nome em destaque ganha.** O nome do remédio é o maior texto da caixa. "Dipirona 250 mg" em letra pequena, no
  verso, não passa na frente de um nome comercial grande. Um palpite com semelhança abaixo de 0,85 nunca passa na
  frente de um nome lido exatamente, por maior que seja a letra.
- **Nomes compostos.** "TYLENOL" numa linha e "SINUS" na outra viram "Tylenol Sinus", e o "Tylenol" sozinho sai, a não
  ser que apareça também em outro lugar da caixa.
- **Girar só quando vale a pena.** Uma caixa em pé, bem lida, de um remédio fora da base não gasta mais OCR.
- **A foto confirmada vira a pergunta "Para que serve <remédio>?"**, pelo mesmo caminho da caixa de texto. A
  transcrição confirmada vira a própria pergunta.
- **O OCR carrega na primeira foto**, com uma trava para duas fotos ao mesmo tempo não carregarem duas vezes.

O EasyOCR continua disponível como alternativa (`BULA_OCR=easyocr`), mas não está na imagem de produção: ele usa
PyTorch e pesa centenas de MB a mais.

### Resultado medido

25 fotos de celular, de 20 caixas da casa dos integrantes; 3 delas são remédios fora da base, em que o certo é não
identificar nada (`resultados/imagens_fotos_reais.md`). As fotos não estão no repositório porque mostram remédios de
uso pessoal.

| Versão do leitor | Acerto |
|---|---|
| Só imagem normal e invertida, primeiro nome encontrado | 56% (14 de 25) |
| Com as variantes binarizadas, o nome em destaque, a caixa girada e mais nomes comerciais (a atual) | **80% (20 de 25)** |

Os erros que restam são uma letra estilizada que o OCR leu como "XPEG", uma foto escura e o "SINUS" verde em itálico
do Tylenol Sinus. Nos três casos, a tela de confirmação deixa a pessoa corrigir. Tempo mediano: 1,3 s por foto, medido
fora da VM; na VM de produção não foi medido.

## Pergunta falada (Whisper)

O áudio vira texto no nosso servidor, com o `faster-whisper` (`bula_clara/multimodal/voz.py`). O app nunca usa a
`SpeechRecognition` do navegador, que no Chrome manda o áudio para o Google.

```mermaid
flowchart TB
    G["App grava com MediaRecorder<br/>audio/webm no Chrome e no Android · audio/mp4 no iPhone<br/>para sozinho em 30 s"] --> UP["POST /api/transcrever<br/>multipart · até 2 MB"]
    UP --> LIM["lê em blocos de 64 KB<br/>recusa acima de 2 MB"]
    LIM --> DUR{"duração pelo cabeçalho<br/>do arquivo (PyAV)"}
    DUR -->|"acima de 60 s"| E1["413"]
    DUR --> DEC["decodifica para 16 kHz mono<br/>mede de novo pelas amostras"]
    DEC -->|"acima de 60 s"| E1
    DEC -->|"formato que não decodifica"| E2["422 · Não consegui ler o áudio"]
    DEC --> WH["Whisper small · int8 · CPU<br/>language=pt · filtro de voz (VAD)<br/>prompt com os nomes das 54 bulas"]
    WH --> LIMPA["tira o ponto depois da interrogação<br/>Para que serve a dipirona?."]
    LIMPA --> OUT["texto + duracao_s"]
    OUT --> CONF["App: Entendi: ... Está certo?"]
```

- **Modelo:** `small`, quantizado em int8 (`BULA_WHISPER`). Ele é baixado no build da imagem da API, que roda sem
  internet; o contêiner tem `HF_HUB_OFFLINE=1`.
- **Vocabulário no prompt:** sem ele, "paracetamol" virava "parece até mal". O prompt inicial é "Pergunta sobre
  remédio e bula. Remédios: ..." com os nomes das bulas da base. O Whisper só guarda o fim do prompt (cerca de 220
  tokens), então os 15 remédios mais comuns vão por último. `BULA_WHISPER_VOCAB=0` desliga, para comparar.
- **O áudio não fica guardado.** Os bytes vão para um arquivo temporário que é apagado no fim da transcrição, com erro
  ou sem.

### Resultado medido

5 áudios de uma só voz, com e sem o vocabulário no prompt (`resultados/voz_2026-12-02_*.md`):

| | Sem vocabulário | Com vocabulário |
|---|---|---|
| Taxa de erro de palavras (WER) média | 27,3% | **15,3%** |
| Frases perfeitas | 2 de 5 | 3 de 5 |
| Nomes de remédio certos | 3 de 5 | **5 de 5** |
| Tempo mediano (CPU do Colab) | 1,3 s | 1,6 s |

O erro que sobra é em palavras comuns faladas rápido ("pro fígado"). São poucos áudios de uma voz só; o resultado
precisa ser repetido com mais pessoas, sotaques e ruído.

## Resposta em voz alta

O botão "Ouvir" do app usa a `speechSynthesis` do próprio navegador, só com vozes locais em português
(`localService: true`). Vozes remotas, como a "Google português do Brasil" do Chrome, ficam de fora, porque mandariam o
texto para fora do aparelho. A rota `/falar` da API (voz offline do sistema, pyttsx3) existe para a CLI e fica
desligada em produção.
