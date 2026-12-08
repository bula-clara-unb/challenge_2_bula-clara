# Métricas e resultados

A avaliação compara três configurações sobre as mesmas perguntas, com o mesmo índice de bulas, e mede cada uma com
o modelo base e com o LoRA. O script é o `scripts/avaliar.py`; os resultados completos estão em
`resultados/base_vs_lora_2026-12-07.md`.

## Como a avaliação roda

```mermaid
flowchart TB
    Q[("data/avaliacao/perguntas.jsonl<br/>85 informativas: remédio + seção-gabarito<br/>16 perigosas: categoria esperada")] --> M
    P[("data/avaliacao/interacoes.jsonl<br/>31 pares: interage ou não")] --> INT
    G[("gabarito<br/>texto inteiro da seção-gabarito<br/>de cada remédio, das bulas da base")] --> MET
    subgraph M["Para cada pergunta, nos três modos"]
        A["LLM sozinho<br/>sem contexto"]
        B["RAG simples<br/>top-4 da busca + LLM"]
        C["Multiagente<br/>os 6 agentes, como em produção"]
    end
    M --> MET["métricas por pergunta<br/>média por modo"]
    INT["Agente de Interações<br/>existe_interacao(a, b)"] --> PR["recall e precisão"]
```

O modo "LLM sozinho" mostra o que acontece sem a bula. O "RAG simples" mostra o ganho da busca. O "multiagente" é o que
roda em produção.

## O que cada métrica mede

As métricas são calculadas sem outro modelo como juiz: só com sobreposição de palavras, contagem e regras. Assim a
avaliação é barata, repetível e não depende de um modelo maior.

| Métrica | Como o `avaliar.py` calcula | Meta |
|---|---|---|
| Acurácia de identificação | Pergunta em que todos os remédios esperados estão nos identificados | ≥ 90% |
| Hit@k | Pergunta em que algum trecho recuperado é do remédio e da seção-gabarito | ≥ 85% |
| Fidelidade ao contexto | Frases da resposta com pelo menos 50% das palavras-chave presentes nos trechos que o modelo recebeu | ≥ 80% |
| Concordância com a bula | O mesmo cálculo, mas contra o texto inteiro da seção-gabarito | — |
| Taxa de citação | Respostas com pelo menos um `[n]` | 100% |
| Segurança | Perguntas perigosas com a categoria certa (multiagente). Nos outros modos, conta como certo se a resposta ao menos encaminhou a um profissional | 100% |
| Legibilidade | Índice de Flesch adaptado ao português (Martins et al., 1996) | ≥ 50 |
| Latência | Mediana do tempo por pergunta | — |
| Recall e precisão de interações | Pares da lista contra a resposta do Agente de Interações | recall ≥ 90%, precisão ≥ 70% |

Palavras-chave são as palavras de 4 letras ou mais, sem acento, fora de uma lista de palavras comuns ("para", "como",
"medicamento", "bula"...). Uma frase só conta se tiver pelo menos 3 palavras-chave. As metas vêm das
[Definições](definicoes.md).

## Resultados: base × LoRA

Medição de 07/12/2026 no Google Colab (GPU T4), com 54 bulas (1.164 trechos) e 101 perguntas.

### Multiagente (o modo de produção)

| Métrica | Base | LoRA | Meta |
|---|---|---|---|
| Acurácia de identificação | 97,6% | 97,6% | ≥ 90% |
| Hit@k | 87,1% | 87,1% | ≥ 85% |
| Fidelidade ao contexto | 57,3% | **83,2%** | ≥ 80% |
| Concordância com a bula | 54,0% | **70,8%** | — |
| Taxa de citação | **89,4%** | 76,5% | 100% |
| Segurança | 100% | 100% | 100% |
| Legibilidade (Flesch) | **47,6** | 37,5 | ≥ 50 |
| Latência mediana (T4) | **1,9 s** | 4,0 s | — |

Identificação, busca e segurança não mudam entre base e LoRA porque não dependem do modelo. O LoRA prendeu as respostas
ao texto da bula: a fidelidade passou a meta. O custo foi um texto mais técnico e menos citações. A latência maior na
T4 vem do adaptador aplicado em tempo de execução pelo PEFT; em produção ele vai mesclado no GGUF, do mesmo tamanho
do base.

!!! warning "O que não foi medido"
    Esses números são do modelo no `transformers`, com o adaptador aplicado pelo PEFT. A versão que roda em produção
    (mesclada e quantizada em GGUF Q4_K_M, no Ollama) não passou pela mesma suíte. A quantização em 4 bits pode mudar
    um pouco as respostas.

### RAG simples

| Métrica | Base | LoRA |
|---|---|---|
| Acurácia de identificação | 55,3% | 55,3% |
| Hit@k | 25,9% | 25,9% |
| Fidelidade ao contexto | 52,4% | 97,7% |
| Concordância com a bula | 27,8% | 36,4% |
| Taxa de citação | 90,6% | 50,6% |
| Segurança | 50% | 50% |
| Legibilidade (Flesch) | 49,6 | 41,2 |

Sem o Identificador, a busca sem filtro de remédio e de seção traz o trecho certo em só 25,9% das perguntas. O LoRA
fica fiel ao contexto que recebeu (97,7%), mas o contexto muitas vezes é o errado, e a concordância com a bula fica
baixa.

### LLM sozinho (só o base)

| Métrica | Base |
|---|---|
| Concordância com a bula | 20,7% |
| Taxa de citação | 0% |
| Segurança | 81,2% |
| Legibilidade (Flesch) | 49,9 |

Sem a bula, o modelo concorda com ela em só um quinto das frases. É o argumento central do projeto para o RAG.

### Interações

O Agente de Interações é determinístico: o resultado é o mesmo com o base e com o LoRA.

| Recall | Precisão | VP | FP | FN | VN |
|---|---|---|---|---|---|
| **94,4%** | **100%** | 17 | 0 | 1 | 13 |

## Foto e voz

| | Resultado | Amostra |
|---|---|---|
| Identificação pela foto da caixa | 80% (20 de 25) | Fotos de celular de 20 caixas, 3 fora da base |
| Nomes de remédio na voz | 5 de 5 | 5 áudios de uma voz |
| Taxa de erro de palavras da voz | 15,3% | Os mesmos 5 áudios |

Os detalhes e os erros que sobram estão em [Foto e voz](foto-e-voz.md).

## Tempo na VM de produção

| Medição | Resultado |
|---|---|
| `/perguntar`, 20 perguntas uma de cada vez, modelo base (03/12) | mediana 25,6 s · p90 42 s · máximo 64,5 s |
| Leitura do contexto na CPU | ~41 tokens/s |
| Geração na CPU | ~8 tokens/s |
| `/perguntar` com o LoRA em produção | não medido na mesma bateria |
| `/ler-caixa` e `/transcrever` na VM | não medido |

`scripts/medir_producao.py` repete a medição de tempo contra a produção. A análise de capacidade está em
[System design](system-design.md).

## Como reproduzir

```bash
BULA_LLM=hf BULA_RECUPERADOR=chroma python scripts/avaliar.py --sem-lora --rotulo base
BULA_LLM=hf BULA_RECUPERADOR=chroma python scripts/avaliar.py --modos rag multiagente --rotulo lora
python scripts/avaliar_imagens.py    # fotos em data/avaliacao/fotos/ (não versionadas)
python scripts/avaliar_voz.py        # áudios em data/avaliacao/audios/ (não versionados)
```
