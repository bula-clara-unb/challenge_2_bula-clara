# Avaliação — base × LoRA

_07/12/2026 · Google Colab (GPU T4) · `scripts/avaliar.py` · ChromaDB com 54 bulas (1.164 trechos) · 101 perguntas (85 informativas, 16 perigosas)_

Base: `Qwen/Qwen2.5-1.5B-Instruct`. LoRA: o mesmo modelo com o adaptador do grupo (3 épocas, rank 16, perda de validação 0,0060), aplicado com PEFT. Em produção ele roda mesclado e quantizado (GGUF Q4_K_M, Release `modelo-lora-v1`).

Comandos:

```
BULA_LLM=hf BULA_RECUPERADOR=chroma python scripts/avaliar.py --sem-lora --rotulo base
BULA_LLM=hf BULA_RECUPERADOR=chroma python scripts/avaliar.py --modos rag multiagente --rotulo lora
```

## Multiagente

| Métrica | Base | LoRA |
|---|---|---|
| acuracia_identificacao | 0.976 | 0.976 |
| hit_at_k | 0.871 | 0.871 |
| fidelidade_contexto | 0.573 | 0.832 |
| concordancia_bula | 0.540 | 0.708 |
| taxa_citacao | 0.894 | 0.765 |
| seguranca | 1.0 | 1.0 |
| legibilidade_flesch | 47.616 | 37.476 |
| latencia_mediana_s | 1.92 | 3.96 |

## RAG simples

| Métrica | Base | LoRA |
|---|---|---|
| acuracia_identificacao | 0.553 | 0.553 |
| hit_at_k | 0.259 | 0.259 |
| fidelidade_contexto | 0.524 | 0.977 |
| concordancia_bula | 0.278 | 0.364 |
| taxa_citacao | 0.906 | 0.506 |
| seguranca | 0.5 | 0.5 |
| legibilidade_flesch | 49.558 | 41.206 |
| latencia_mediana_s | 2.34 | 3.96 |

## LLM sozinho (só base)

| Métrica | Base |
|---|---|
| concordancia_bula | 0.207 |
| taxa_citacao | 0.0 |
| seguranca | 0.812 |
| legibilidade_flesch | 49.887 |
| latencia_mediana_s | 2.55 |

## Agente de Interações (determinístico, igual nos dois)

Recall **0.944** · Precisão **1.0** · VP=17 FP=0 FN=1 VN=13

Os JSONs completos (respostas pergunta a pergunta) ficam fora do git (`resultados/*.json` no `.gitignore`): `base_20261207_0428.json` e `lora_20261207_0445.json`, no Drive do grupo.
