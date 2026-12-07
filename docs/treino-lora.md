# Treino LoRA do Bula Clara (Issue #2)

Este guia descreve como preparar os dados, executar o fine-tuning com LoRA no **Google Colab (GPU T4)** e registrar o adaptador e o gráfico de perda sem commitar pesos no repositório.

## Ciclo de vida do modelo

```mermaid
flowchart TD
    B[(Bulas e trechos)] --> DS[Dataset de exemplos<br/>gerar_dataset_finetune.py]
    DS --> TR[Treino LoRA<br/>Colab, GPU T4]
    TR --> AV[Avaliação base × LoRA<br/>101 perguntas]
    AV --> GG[Mescla + GGUF Q4_K_M<br/>exportar_gguf.sh]
    GG --> RL[(Release<br/>modelo-lora-v1)]
    RL --> IMG[Build da imagem do Ollama<br/>confere o SHA-256]
    IMG --> PROD[Produção]
    classDef manual stroke:#D1242F,stroke-width:3px,stroke-dasharray:6 3
    classDef auto stroke:#1D56B8,stroke-width:3px
    class DS,TR,AV,GG,RL manual
    class IMG,PROD auto
```

Com borda vermelha tracejada, os passos manuais (feitos no Colab e publicados à mão); com borda azul contínua, os
automáticos (GitHub Actions, a cada merge na `main`). O resultado do treino e da avaliação está no [relatório](relatorio.md#5-fine-tuning-lora).

## 1. Gerar `data/chunks.jsonl` (opcional: o notebook já gera no Colab)

Os PDFs oficiais da ANVISA em `data/bulas/` já estão versionados no repositório (54 bulas, cobrindo inclusive os 15 medicamentos do MVP). Se você quiser validar e gerar `data/chunks.jsonl` localmente antes de enviar ao Colab ou ao Google Drive:

```bash
python scripts/validar_bulas.py
python -m bula_clara.ingestao
```

Isso gera o arquivo `data/chunks.jsonl` com todos os trechos segmentados por seção.

## 2. Rodar o treino no Google Colab (GPU T4)

1. Abra [`notebooks/treino_colab.ipynb`](../notebooks/treino_colab.ipynb) no Google Colab.
2. Em **Ambiente de execução → Alterar tipo de ambiente de execução**, selecione **GPU T4** (disponível no plano gratuito).
3. Na célula 2, ative `USAR_DRIVE = True` (recomendado no plano gratuito para preservar os pesos e resultados caso a sessão desconecte). Se você não enviar `data/chunks.jsonl` para `/content/chunks.jsonl` nem para o Google Drive, o notebook executa `python -m bula_clara.ingestao` automaticamente usando as bulas de `data/bulas/`.
4. Execute em ordem:
   - `scripts/gerar_dataset_finetune.py`: usa todos os chunks válidos (sem vazamento entre treino e validação por `(medicamento, secao)`), gerando exemplos de RAG, ausência de contexto, recusa de dose alinhada ao `seguranca.py` e interações com `INFORMAÇÕES VERIFICADAS`.
   - `scripts/treinar_lora.py --epocas 3 --rank 16 --lr 2e-4`: treina o `Qwen/Qwen2.5-1.5B-Instruct` com LoRA em `fp16` na T4, mascara o prompt com `-100` preservando a resposta inteira e salva o adaptador, `historico_treino.json` e `resumo_treino.json` em `modelos/bula-clara-lora/`.
   - `scripts/plotar_treino.py`: é chamado automaticamente ao final do treino e gera `resultados/grafico_perda_lora.png` (e `.svg`) + `resultados/relatorio_treino_lora.md`.
   - `scripts/avaliar.py`: compara `base` (`--sem-lora`) contra `lora` usando `ChromaDB`.
   - Célula opcional de exportação GGUF (`EXPORTAR_GGUF = True`): roda `scripts/exportar_gguf.sh` no próprio Colab e gera `bula-clara-q4_K_M.gguf` para o Ollama.

## 3. Publicação do adaptador (sem commitar pesos)

- Os diretórios `modelos/` e `resultados/*.json` ficam fora do Git (`.gitignore`).
- Ao final do notebook, baixe `lora_e_resultados.zip` (ou salve direto no Google Drive) e publique o adaptador no Drive do grupo ou em uma **GitHub Release**.
- O relatório (`resultados/relatorio_treino_lora.md`) e o gráfico (`resultados/grafico_perda_lora.png` / `.svg`) podem ser anexados na issue #2 ou no relatório final (#14).

## 4. Levar o LoRA para a produção (Ollama)

A produção roda a LLM no Ollama (`docs/docker.md`), que lê modelos em GGUF. Depois do treino, no Colab:

```bash
pip install -r requirements-treino.txt
bash scripts/exportar_gguf.sh modelos/bula-clara-lora modelos/gguf
gh release create modelo-lora-v1 modelos/gguf/bula-clara-q4_K_M.gguf --title "LoRA do Bula Clara (GGUF q4_K_M)"
```

Depois, no `.github/workflows/imagens.yml`, trocar `MODELO: base` por `MODELO: lora`, com a URL do arquivo na
Release em `GGUF_URL` e o SHA-256 que o script imprimiu em `GGUF_SHA256`.

O modelo quantizado pode responder um pouco diferente do que roda no `transformers`. Os números da avaliação
(#7) que vão para o relatório têm que ser medidos de novo com `BULA_LLM=ollama` e esse modelo.
