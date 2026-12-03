"""Configuração comum dos testes."""
import os

# O limite por IP conta todos os pedidos do TestClient como um IP só: com ele ligado, a suíte inteira
# bateria no limite. Os testes do limite ligam de novo pelo config (tests/test_api_producao.py).
os.environ.setdefault("BULA_LIMITE_POR_IP", "0")
