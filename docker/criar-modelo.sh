#!/bin/sh
# Monta o modelo "bula-clara" no build da imagem do Ollama (docs/docker.md, "Imagem do Ollama").
#   MODELO=base: qwen2.5:1.5b com os parâmetros do projeto.
#   MODELO=lora: o GGUF do LoRA do grupo (/tmp/gguf/modelo.gguf) com o template de chat do Qwen 2.5.
set -eu
ollama serve >/tmp/ollama.log 2>&1 &
pid=$!
i=0
until ollama list >/dev/null 2>&1; do
  i=$((i + 1))
  if [ "$i" -gt 60 ]; then cat /tmp/ollama.log; exit 1; fi
  sleep 1
done

ollama pull qwen2.5:1.5b
if [ "$MODELO" = "lora" ]; then
  if [ ! -s /tmp/gguf/modelo.gguf ]; then echo "MODELO=lora pede GGUF_URL e GGUF_SHA256."; exit 1; fi
  {
    echo "FROM /tmp/gguf/modelo.gguf"
    printf 'TEMPLATE """'
    ollama show qwen2.5:1.5b --template
    echo '"""'
    cat /tmp/Modelfile.parametros
  } > /tmp/Modelfile
else
  { echo "FROM qwen2.5:1.5b"; cat /tmp/Modelfile.parametros; } > /tmp/Modelfile
fi
cat /tmp/Modelfile
ollama create bula-clara -f /tmp/Modelfile
if [ "$MODELO" = "lora" ]; then ollama rm qwen2.5:1.5b; fi
ollama list
kill "$pid"
wait "$pid" 2>/dev/null || true
