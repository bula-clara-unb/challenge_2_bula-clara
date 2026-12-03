#!/usr/bin/env bash
# Junta o LoRA do grupo ao Qwen 2.5 1.5B e gera o GGUF q4_K_M para o Ollama (docs/docker.md, "LoRA em GGUF").
# Roda no Colab, depois do treino (precisa de requirements-treino.txt instalado).
# Uso: bash scripts/exportar_gguf.sh [pasta do adaptador] [pasta de saída]
set -euo pipefail
ADAPTADOR=${1:-modelos/bula-clara-lora}
SAIDA=${2:-modelos/gguf}
mkdir -p "$SAIDA"

python - "$ADAPTADOR" "$SAIDA/juntado" <<'EOF'
import sys

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

base = "Qwen/Qwen2.5-1.5B-Instruct"
modelo = AutoModelForCausalLM.from_pretrained(base, torch_dtype=torch.float16)
modelo = PeftModel.from_pretrained(modelo, sys.argv[1]).merge_and_unload()
modelo.save_pretrained(sys.argv[2])
AutoTokenizer.from_pretrained(base).save_pretrained(sys.argv[2])
EOF

[ -d llama.cpp ] || git clone --depth 1 https://github.com/ggml-org/llama.cpp
pip install -q -r llama.cpp/requirements/requirements-convert_hf_to_gguf.txt
python llama.cpp/convert_hf_to_gguf.py "$SAIDA/juntado" --outtype f16 --outfile "$SAIDA/bula-clara-f16.gguf"
cmake -S llama.cpp -B llama.cpp/build -DGGML_CUDA=OFF >/dev/null
cmake --build llama.cpp/build --target llama-quantize -j >/dev/null
llama.cpp/build/bin/llama-quantize "$SAIDA/bula-clara-f16.gguf" "$SAIDA/bula-clara-q4_K_M.gguf" Q4_K_M
sha256sum "$SAIDA/bula-clara-q4_K_M.gguf"
echo "Publicar: gh release create modelo-lora-v1 $SAIDA/bula-clara-q4_K_M.gguf --title 'LoRA do Bula Clara (GGUF q4_K_M)'"
