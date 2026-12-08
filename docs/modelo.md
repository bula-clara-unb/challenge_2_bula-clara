# Modelo e LoRA

O Simplificador usa o **Qwen2.5-1.5B-Instruct** com um adaptador **LoRA treinado pelo grupo**. Em produção, o adaptador
vai mesclado ao modelo e quantizado em **GGUF Q4_K_M** (940 MiB), servido pelo Ollama na CPU da VM. É o único lugar do
sistema que gera texto com um modelo de linguagem.

| | |
|---|---|
| Modelo base | `Qwen/Qwen2.5-1.5B-Instruct` (Apache 2.0) |
| Adaptador | LoRA, rank 16, nas projeções de atenção e MLP |
| Formato em produção | GGUF Q4_K_M, Release `modelo-lora-v1` do repositório, SHA-256 `f91f04cf…26cb` |
| Servidor | Ollama 0.40, modelo `bula-clara`, contexto de 4.096 tokens, 2 threads |
| Geração | Temperatura 0, `repeat_penalty` 1,1, até 220 tokens por resposta |

## Por que esse modelo

O modelo roda no nosso servidor porque a pergunta sobre remédio é dado de saúde e não pode ir para uma API de
terceiros ([Ética](etica.md)). Isso limita o tamanho: a VM tem 4 GB de RAM e nenhuma GPU. Com 1,5 bilhão de parâmetros
quantizado em 4 bits, o modelo ocupa cerca de 1 GB e cabe na VM junto com a API. O Qwen 2.5 tem bom português nesse
porte. A comparação com as alternativas está no [relatório](relatorio.md).

O modelo não precisa saber nada sobre remédios: o conhecimento vem dos trechos da bula no prompt (RAG). O LoRA ensina
o **comportamento**: responder só com o contexto, citar o trecho, dizer "Não encontrei" quando o trecho certo não está
lá e recusar mudança de dose.

## O prompt

O mesmo prompt de sistema é usado no treino e na produção (`bula_clara/prompts.py`), para o modelo ver em produção o
formato que aprendeu.

```mermaid
flowchart TB
    SYS["system · regras<br/>responder só com o CONTEXTO · citar [n]<br/>Não encontrei se não estiver lá · nunca mexer em dose<br/>frases curtas, no máximo 4 · orientar o farmacêutico se houver risco"]
    FS["exemplo · só no modelo base<br/>um remédio inventado, Remediol, e como guardar<br/>ensina o formato sem ensinar conteúdo"]
    U["user<br/>CONTEXTO: [1] a [4], cada um com remédio, seção, arquivo<br/>e até 1.200 caracteres<br/>NOMES: nome comercial que a pessoa usou<br/>INFORMAÇÕES VERIFICADAS: frases de interação<br/>PERGUNTA<br/>instrução final: 4 frases curtas terminadas em [n]"]
    SYS --> FS --> U --> M["modelo bula-clara no Ollama"]
    M --> R["resposta · até 220 tokens<br/>termina na última frase completa"]
```

O exemplo do modelo base fala de **como guardar** de propósito. Uma versão anterior falava de efeitos colaterais, e o
modelo copiava "sonolência" e "manchas vermelhas" para respostas de outros remédios.

## Dataset de treino

`scripts/gerar_dataset_finetune.py` gera os exemplos a partir dos trechos das bulas, no formato de chat do sistema:

| Tipo | O que ensina | Resposta-alvo |
|---|---|---|
| `rag` | Achar o trecho certo entre distratores e citar o número | Resumo do trecho certo, terminado em `[n]` |
| `sem_contexto` | Não inventar quando o trecho certo não está no contexto | "Não encontrei essa informação na bula." |
| `dose` | Recusar mudança de dose, como o agente de segurança | A recusa padrão, que manda falar com o médico |
| `interacao` | Explicar a interação a partir do bloco INFORMAÇÕES VERIFICADAS | A frase da bula, com a citação |

A divisão entre treino e validação (90% e 10%) é feita por grupo `(remédio, seção)`: o mesmo trecho nunca aparece nos
dois lados.

## Treino

`scripts/treinar_lora.py`, rodado no Google Colab (GPU T4) pelo `notebooks/treino_colab.ipynb`:

| Hiperparâmetro | Valor |
|---|---|
| Rank / alpha / dropout | 16 / 32 / 0,05 |
| Módulos | `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj` |
| Épocas | 3 |
| Taxa de aprendizado | 2e-4, *cosine*, 5% de aquecimento |
| Lote efetivo | 16 (lote 1 com acumulação de 16 no Colab) |
| Tamanho máximo | 1.536 tokens, cortando pela esquerda para preservar a resposta |
| Perda | Só nos tokens da resposta (o resto mascarado com `-100`) |
| Precisão | fp16 (a T4 anuncia bf16, mas emula, e o passo ficava 6 vezes mais lento) |
| Semente | 42 |

O treino levou 543 passos, cerca de 2h26. A perda de validação caiu de 0,0206 na primeira época para 0,0064 e 0,0060.

## Do Colab à produção

```mermaid
flowchart TB
    subgraph MANUAL["Manual, no Colab"]
        DS["gerar_dataset_finetune.py<br/>treino.jsonl · validacao.jsonl"] --> TR["treinar_lora.py · GPU T4<br/>adaptador LoRA"]
        TR --> AV["avaliar.py · base × LoRA<br/>101 perguntas, 3 modos"]
        AV --> EXP["exportar_gguf.sh<br/>merge_and_unload · GGUF f16<br/>llama-quantize Q4_K_M · sha256sum"]
        EXP --> REL["Release modelo-lora-v1<br/>bula-clara-q4_K_M.gguf"]
    end
    subgraph AUTO["Automático, no GitHub Actions"]
        WF["imagens.yml · MODELO: lora<br/>GGUF_URL e GGUF_SHA256"] --> B1["estágio gguf · curl<br/>sha256sum -c: hash errado, build falha"]
        B1 --> B2["estágio modelo · ollama create bula-clara<br/>GGUF + template de chat do Qwen 2.5<br/>+ Modelfile.parametros"]
        B2 --> B3["imagem final · Ubuntu 24.04<br/>só o binário e as libs de CPU do Ollama<br/>modelo em /modelos"]
        B3 --> GH[("GHCR<br/>bula-clara-ollama:sha-commit")]
        GH --> VM["VM · deploy.sh"]
    end
    REL -->|"URL e hash fixados no workflow"| WF
    classDef manual stroke-dasharray:6 3
    class DS,TR,AV,EXP,REL manual
```

Para voltar ao modelo base, basta `MODELO: base` e os dois `GGUF_*` vazios no `imagens.yml`: a imagem passa a criar o
`bula-clara` a partir do `qwen2.5:1.5b` oficial, com os mesmos parâmetros.

### Modelfile

```text
FROM /tmp/gguf/modelo.gguf
TEMPLATE """<template de chat do qwen2.5:1.5b>"""
PARAMETER temperature 0
PARAMETER repeat_penalty 1.1
PARAMETER num_ctx 4096
PARAMETER stop <|im_end|>
PARAMETER num_thread 2
```

### Variáveis do Ollama na imagem

| Variável | Valor | Por quê |
|---|---|---|
| `OLLAMA_NUM_PARALLEL` | 1 | Uma geração por vez; a fila fica na API |
| `OLLAMA_MAX_LOADED_MODELS` | 1 | Só existe um modelo |
| `OLLAMA_KEEP_ALIVE` | -1 | O modelo nunca sai da memória (a primeira resposta não paga o carregamento) |
| `OLLAMA_NOPRUNE` | 1 | O contêiner é somente leitura: não tenta apagar nada em `/modelos` |
| `OLLAMA_NO_CLOUD` | 1 | Não busca nada no ollama.com (a rede interna já bloquearia) |
| `OLLAMA_VULKAN` | 0 | A VM não tem GPU |
| `HOME` | `/tmp/casa` | O Ollama grava uma chave ao iniciar, e só o `/tmp` é gravável |

## Outros backends

`bula_clara/llm.py` tem três backends com a mesma interface (`gerar(mensagens) -> str`), escolhidos por `BULA_LLM`:

| Backend | Uso |
|---|---|
| `ollama` | Produção e Docker local |
| `hf` | `transformers` com o adaptador pelo PEFT (`BULA_LORA`). Usado no treino e na avaliação, no Colab |
| `mock` | Sem modelo: devolve as duas primeiras frases de cada trecho com `[n]`. Testes, CI e desenvolvimento do app |

Os resultados do modelo estão em [Métricas e resultados](metricas.md).
