"""Configuração central. Tudo pode ser sobrescrito por variáveis de ambiente."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DADOS = Path(os.getenv("BULA_DADOS", RAIZ / "data"))
PASTA_PDFS = DADOS / "bulas"            # PDFs baixados da ANVISA
ARQ_CHUNKS = DADOS / "chunks.jsonl"     # saída da ingestão
PASTA_INDICE = Path(os.getenv("BULA_INDICE", DADOS / "indice"))   # ChromaDB persistente (em produção, no /tmp)
ARQ_MANIFESTO = DADOS / "manifesto.json"
PASTA_RELATORIOS = DADOS / "relatorios"
VERSAO_PARSER = "1.0"
URL_CATALOGO_ANVISA = os.getenv(
    "BULA_URL_CATALOGO_ANVISA",
    "https://dados.anvisa.gov.br/dados/DADOS_ABERTOS_MEDICAMENTOS.csv",
)
ARQ_CSV_ANVISA = DADOS / "DADOS_ABERTOS_MEDICAMENTOS.csv"
ARQ_CATALOGO = DADOS / "catalogo_medicamentos.json"

# Os 15 medicamentos do MVP (nome do arquivo esperado: data/bulas/<nome com _>.pdf)
MEDICAMENTOS_MVP = [
    "dipirona", "paracetamol", "ibuprofeno", "acido acetilsalicilico", "losartana", "enalapril",
    "captopril", "hidroclorotiazida", "metformina", "sinvastatina", "omeprazol", "amoxicilina",
    "varfarina", "clopidogrel", "levotiroxina",
]
MIN_SECOES = 8   # mínimo de seções (de 9) reconhecidas para a bula ser aceita

# Embeddings (multilíngue, roda em CPU)
MODELO_EMBEDDING = os.getenv("BULA_EMBEDDING", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

# LLM: "hf" (transformers local), "ollama" ou "mock" (testes, sem modelo)
LLM_BACKEND = os.getenv("BULA_LLM", "hf")
MODELO_BASE = os.getenv("BULA_MODELO_BASE", "Qwen/Qwen2.5-1.5B-Instruct")
# Caminho do adaptador LoRA treinado pelo grupo (vazio = usa só o modelo base)
ADAPTADOR_LORA = os.getenv("BULA_LORA", str(RAIZ / "modelos" / "bula-clara-lora"))
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODELO = os.getenv("OLLAMA_MODELO", "qwen2.5:1.5b")

TOP_K = int(os.getenv("BULA_TOP_K", "4"))
MAX_NOVOS_TOKENS = int(os.getenv("BULA_MAX_TOKENS", "350"))

# Modo de depuração: devolve o trace dos agentes e abre o /docs. Nunca ligar em produção (#34).
DEBUG = os.getenv("BULA_DEBUG") == "1"

# Quando a pasta de dados tem este arquivo, são as bulas fictícias de tests/fixtures
# (scripts/dados_de_exemplo.py). O app mostra a faixa de teste.
NOME_MARCADOR_DADOS_DE_EXEMPLO = "DADOS_DE_EXEMPLO"
MARCADOR_DADOS_DE_EXEMPLO = DADOS / NOME_MARCADOR_DADOS_DE_EXEMPLO

# Limites dos uploads (#24 e #34): foto da caixa e áudio da pergunta
FOTO_MAX_BYTES = 5 * 1024 * 1024
FOTO_MAX_PIXELS = 25_000_000          # acima disso a imagem é recusada (proteção contra "bomba de descompressão")
AUDIO_MAX_BYTES = 2 * 1024 * 1024
AUDIO_MAX_SEGUNDOS = 60

# ---------------- Produção (#29, docs/docker.md) ----------------
# Origem do app na Vercel, separadas por vírgula. Vazio: sem CORS (o dev usa o proxy do Vite, mesma origem).
ORIGENS_PERMITIDAS = [o.strip() for o in os.getenv("BULA_ORIGENS_PERMITIDAS", "").split(",") if o.strip()]
# Limite por IP: só contra um cliente descontrolado. Folgado de propósito, porque uma turma inteira no Wi-Fi da
# UnB sai por um IP só. Quem segura a VM numa rajada é a fila da LLM, logo abaixo.
LIMITE_POR_IP = os.getenv("BULA_LIMITE_POR_IP", "1") == "1"
LIMITE_PESADO_POR_MINUTO = int(os.getenv("BULA_LIMITE_PESADO_POR_MINUTO", "60"))
LIMITE_LEVE_POR_MINUTO = int(os.getenv("BULA_LIMITE_LEVE_POR_MINUTO", "300"))
# Fila das rotas pesadas (LLM, OCR, Whisper): uma por vez, até 3 esperando; depois disso, 503.
FILA_EXECUTANDO = 1
FILA_ESPERANDO = int(os.getenv("BULA_FILA_ESPERANDO", "3"))
# O /falar (pyttsx3) fica desligado na imagem de produção: o app fala pela voz do aparelho.
FALAR = os.getenv("BULA_FALAR", "1") == "1"
# Carregar o índice, a LLM e o Whisper antes de aceitar pedidos (ligado só na imagem de produção).
AQUECER = os.getenv("BULA_AQUECER") == "1"
