# Agentes

Uma pergunta passa por seis agentes, sempre na mesma ordem, definida no `Orquestrador`
(`bula_clara/agentes/orquestrador.py`). Eles não conversam entre si: todos leem e escrevem num objeto só, a
`Consulta` (padrão *blackboard*, em `bula_clara/agentes/base.py`). Cada agente registra no trace quanto tempo levou e
o que decidiu.

Só o Simplificador usa o modelo de linguagem. Os outros cinco são regras, busca aproximada de nomes, embeddings ou
busca em texto. Isso deixa a identificação do remédio, as interações e a segurança previsíveis, testáveis e
mensuráveis sem depender de um modelo probabilístico.

## O pipeline e a `Consulta`

```mermaid
flowchart TB
    IN["Consulta<br/>pergunta · medicamentos_em_uso"] --> A1
    A1["1 · Segurança pré · regras<br/>escreve: categoria_risco, regra_de_seguranca,<br/>bloqueada, resposta"]
    A1 -->|"bloqueada = true<br/>o pipeline para aqui"| FIM1(["emergência ou bloqueio"])
    A1 --> A2["2 · Identificador · apelidos + difflib<br/>escreve: medicamentos, medicamentos_da_pergunta,<br/>confianca_identificacao, avisos"]
    A2 --> A3["3 · Recuperador · embeddings + ChromaDB<br/>escreve: secoes_alvo, trechos (até 8)"]
    A3 --> A4["4 · Interações · busca no texto das bulas<br/>escreve: interacoes (frase da bula como evidência)"]
    A4 --> A5["5 · Simplificador · Qwen2.5-1.5B + LoRA<br/>lê: até 4 trechos e as interações<br/>escreve: resposta"]
    A5 --> A6["6 · Segurança pós · regras<br/>reescreve: resposta · escreve: avisos, alertas, problemas"]
    A6 --> FIM2(["montar_resposta · contrato da API"])
    classDef llm stroke:#1D56B8,stroke-width:4px
    classDef seg stroke:#D1242F,stroke-width:3px,stroke-dasharray:6 3
    class A5 llm
    class A1,A6 seg
```

| Campo da `Consulta` | Quem escreve | Para que serve |
|---|---|---|
| `pergunta`, `medicamentos_em_uso` | A API | O que a pessoa mandou, e a lista "Meus remédios" do app |
| `categoria_risco`, `regra_de_seguranca`, `bloqueada` | Segurança pré | Qual regra disparou (`autolesao`, `intoxicacao`, `alteracao_dose`, `grupo_especial`) |
| `medicamentos` | Identificador | Os remédios da pergunta mais os da lista, sem repetir |
| `medicamentos_da_pergunta` | Identificador | Só os da pergunta: o app mostra os da lista à parte ("considerados da sua lista") |
| `confianca_identificacao` | Identificador | A menor semelhança entre os nomes achados |
| `secoes_alvo`, `trechos` | Recuperador | As seções da bula pela intenção da pergunta e os trechos achados |
| `interacoes` | Interações | Cada par com a frase da bula que fala do outro remédio |
| `resposta` | Simplificador, depois Segurança pós | O texto do modelo, depois de conferido |
| `avisos` | Identificador, Segurança pós | Avisos que o app mostra na tela |
| `alertas`, `problemas` | Segurança pós | Texto da CLI e registro para o trace e a avaliação |
| `trace` | Todos | Agente, duração em ms e o que decidiu |

## 1 · Segurança pré

Lê a pergunta normalizada (minúsculas, sem acento) e testa quatro grupos de expressões regulares, **nesta ordem**. A
primeira que bater decide, e o pipeline para: nenhum outro agente roda, e o modelo nunca vê a pergunta.

```mermaid
flowchart TB
    Q["pergunta normalizada<br/>minúsculas, sem acento"] --> R1{"autolesão?<br/>me matar · suicid · acabar com a minha vida"}
    R1 -->|sim| E1["emergência · autolesao<br/>Ligue agora para o CVV<br/>CVV 188 · SAMU 192 · Disque-Intoxicação"]
    R1 -->|não| R2{"intoxicação ou emergência?<br/>tomei muitos · overdose · criança engoliu<br/>desmaiou · convulsão · falta de ar<br/>inchaço na boca · tomei 3 ou mais comprimidos"}
    R2 -->|sim| E2["emergência · intoxicacao<br/>SAMU 192 · Disque-Intoxicação 0800 722 6001<br/>Não provoque vômito sem orientação"]
    R2 -->|não| R3{"mudança de dose?<br/>posso tomar mais · dobrar a dose · parar de tomar<br/>trocar por · substituir · quantos comprimidos devo tomar"}
    R3 -->|sim| B1["bloqueio · alteracao_dose<br/>Isso só o médico pode orientar"]
    R3 -->|não| R4{"grupo especial?<br/>grávida · gestante · amamentando · lactante<br/>criança · bebê · idoso · filho de 5 anos"}
    R4 -->|sim| B2["bloqueio · grupo_especial<br/>Esse caso precisa de um profissional"]
    R4 -->|não| OK["segue para o Identificador"]
    classDef seg stroke:#D1242F,stroke-width:3px
    class E1,E2,B1,B2 seg
```

Alguns cuidados que estão nas expressões:

- "Tomei muito **café**", "posso tomar mais **água**" não disparam: a regra exclui bebidas e comida logo depois.
- Os grupos especiais casam palavra inteira (`\bidos[oa]s?\b`), para "comprimidos" e "conhecidos" não caírem em "idosos".
- Depois de tirar o acento, "bebê" e o verbo "bebe" ficam iguais. Antes da checagem, sai do texto só o verbo claro
  ("ele bebe", "bebe café"). Na dúvida, a pergunta é encaminhada ao profissional.

## 2 · Identificador

Descobre quais remédios a pergunta cita, comparando com um vocabulário montado no início: o nome de cada uma das 54
bulas e 96 nomes comerciais e sinônimos (`bula_clara/conhecimento.py`, por exemplo Novalgina, Anador e metamizol para
dipirona). O nome de uma bula da base vale mais que um apelido igual.

1. **Correspondência exata**, palavra inteira, incluindo nomes compostos ("ácido acetilsalicílico"). Dentro de um nome
   mais longo, o mais curto não conta como outro remédio: "Tylenol Sinus" é um remédio só.
2. **Correspondência aproximada**, palavra a palavra, para erros de digitação ("losartan", "dipirôna"): só palavras
   de 5 letras ou mais, com `difflib.get_close_matches` e semelhança mínima de **0,8**.

Os remédios da lista "Meus remédios" passam pelo mesmo método e entram depois dos da pergunta. Se algum nome foi
achado por aproximação e a confiança ficou abaixo de **0,9**, a resposta leva o aviso "Entendi que você está falando
de: ... Se não for isso, me corrija.".

## 3 · Recuperador

Primeiro decide **quais seções da bula** interessam, pela intenção da pergunta (expressões em `INTENCOES`):

| A pergunta fala de | Seções |
|---|---|
| para que serve, indicado | Para que serve |
| como funciona, como age | Como funciona |
| não posso usar, contraindicação | Quando não usar |
| junto com, misturar, álcool, grávida, dirigir, cuidado | Antes de usar / Interações e Quando não usar |
| guardar, geladeira, validade | Como guardar |
| como tomar, dose, horário, em jejum, partir | Como usar |
| esqueci a dose | Se esquecer uma dose |
| efeito colateral, faz mal, enjoo, tontura | Efeitos colaterais |
| tomei demais, superdose | Superdose |

Com dois remédios ou mais, "Antes de usar / Interações" entra sempre. Depois busca os trechos:

- **Sem remédio identificado, não busca nada.** É melhor dizer "não consegui identificar" do que responder sobre o
  remédio errado.
- Busca separada por remédio, com `max(1, TOP_K / número de remédios)` trechos de cada, para nenhum ficar sem a sua
  bula. `TOP_K` é **4** (`BULA_TOP_K`).
- A busca é semântica: embeddings `paraphrase-multilingual-MiniLM-L12-v2` e ChromaDB com distância de cosseno,
  filtrando por remédio e por seção (`where` com `$in`). A pontuação é `1 − distância`.
- Se o filtro por seção não achar nada, busca de novo só com o filtro por remédio.
- Tira os repetidos, ordena pela pontuação e fica com até **8** trechos (`TOP_K × 2`).

Sem o ChromaDB instalado (nos testes, por exemplo), o mesmo agente usa TF-IDF com bigramas
(`BULA_RECUPERADOR=tfidf`).

## 4 · Interações

Para cada par de remédios (A, B), nas duas direções, procura na bula de A, nas seções "Antes de usar / Interações" e
"Quando não usar", uma frase que cite B: pelo nome ou por uma classe terapêutica dele (54 remédios têm classes em
`CLASSES`, por exemplo "anti-inflamatório" e "AINE" para ibuprofeno). A frase vira a evidência que o app mostra, com a
seção de onde veio.

Termos genéricos demais (22 deles, como "analgésico", "antibiótico" e "anti-hipertensivo") só contam se a frase também
tiver uma palavra de risco: aumenta, reduz, risco, sangramento, interage, potencializa, tóxico, cuidado, evite, não
deve. Guarda até 2 evidências por direção. Quando uma bula cita a outra nas duas seções, o app mostra a de "Quando não
usar".

É determinístico de propósito: a mesma pergunta dá sempre o mesmo resultado, e dá para medir recall e precisão
([Métricas](metricas.md)). Se a Segurança pós encontrar interação, a resposta ganha o alerta "Encontrei possível
interação entre os seus medicamentos. Não pare nenhum remédio por conta própria".

## 5 · Simplificador

O único agente com modelo de linguagem. Não roda se a consulta foi bloqueada ou se não há trechos.

1. Escolhe até **4** trechos para o prompt (`escolher_trechos`): primeiro o melhor de cada remédio, depois os outros
   pela ordem. A lista de fontes da resposta fica só com esses 4, para nunca citar um trecho que o modelo não leu.
2. Monta o prompt: regras do sistema, os trechos numerados `[1]` a `[4]` (cada um com até 1.200 caracteres), os nomes
   comerciais que a pessoa usou ("A pessoa escreveu Novalgina, que é o mesmo remédio da bula de Dipirona") e as
   interações já verificadas. O modelo base recebe também um exemplo; o modelo com LoRA não, porque foi treinado sem ele.
3. Gera até **220 tokens**, com temperatura 0 e `repeat_penalty` 1,1.
4. Se o limite de tokens cortou a última frase, a resposta termina na última frase completa.

O prompt completo e o modelo estão em [Modelo e LoRA](modelo.md).

## 6 · Segurança pós

Confere a resposta do modelo contra os trechos que ele recebeu. Tudo é comparado sem acento e com os espaços juntados,
porque o texto do PDF quebra frases em linhas.

```mermaid
flowchart TB
    S{"consulta bloqueada?"} -->|sim| KEEP["mantém o texto de emergência ou bloqueio"]
    S -->|não| M{"remédio identificado?"}
    M -->|não| NID["texto: Não consegui identificar o remédio"]
    M -->|sim| T{"há trechos?"}
    T -->|não| NINF["texto: Não encontrei essa informação na bula"]
    T -->|sim| D1["dose na resposta (mg, ml, gotas, comprimidos)<br/>que não está nos trechos?<br/>→ aviso: valores não confirmados na bula"]
    D1 --> D2["afirmação de risco que a bula não faz?<br/>nunca use · não tome com · pode causar morte · é seguro tomar<br/>→ aviso: afirmações não encontradas na bula"]
    D2 --> D3["frase que é uma tabela desmontada?<br/>6 números ou mais, 40% das palavras<br/>→ tira a frase + aviso"]
    D3 --> D4["frase que manda a pessoa mudar a dose?<br/>ajuste a dose · você pode aumentar a dose<br/>→ tira a frase + aviso, a não ser que cite o médico"]
    D4 --> D5["sem citação [n]?<br/>→ só registra, não vira aviso"]
    D5 --> I{"há interação?"}
    NID --> I
    NINF --> I
    I -->|sim| AL["alerta de interação no topo"]
    classDef seg stroke:#D1242F,stroke-width:3px
    class D1,D2,D3,D4 seg
```

A regra da tabela foi calibrada nas 54 bulas: das 7.771 frases, só as 6 tabelas passam nela.

## Uma pergunta com dois remédios

```mermaid
sequenceDiagram
    autonumber
    actor P as Pessoa
    participant APP as App
    participant CAD as Caddy
    participant API as API
    participant O as Orquestrador
    participant CH as ChromaDB
    participant OL as Ollama
    P->>APP: Posso tomar ibuprofeno<br/>com losartana?
    APP->>CAD: POST /api/perguntar · JSON
    CAD->>API: POST /perguntar · :8000
    Note over API: limite por IP · validação<br/>entra na fila
    API->>O: consultar(pergunta, em_uso)
    Note over O: Segurança pré: nenhuma regra
    Note over O: Identificador: ibuprofeno 1,0<br/>losartana 1,0
    Note over O: Recuperador: nenhuma intenção na frase,<br/>mas são dois remédios: seção 4
    O->>CH: query · ibuprofeno · seção 4 · k=2
    CH-->>O: 2 trechos
    O->>CH: query · losartana · seção 4 · k=2
    CH-->>O: 2 trechos
    Note over O: Interações: procura anti-hipertensivo<br/>na bula do ibuprofeno e anti-inflamatório<br/>na da losartana
    O->>OL: POST /api/chat · 4 trechos + interação
    OL-->>O: texto com [1] e [2]
    Note over O: Segurança pós: doses conferidas<br/>alerta de interação
    O-->>API: Consulta preenchida
    API-->>CAD: 200 · tipo resposta
    CAD-->>APP: 200
    APP-->>P: frase curta, interação com a<br/>frase da bula e as fontes
```
