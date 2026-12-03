import importlib

from bula_clara import config


def test_pasta_do_indice_pode_vir_do_ambiente(monkeypatch):
    """Em produção o índice é copiado para o /tmp, porque o container é só leitura (docs/docker.md)."""
    monkeypatch.setenv("BULA_INDICE", "/tmp/indice-teste")
    try:
        importlib.reload(config)
        assert str(config.PASTA_INDICE) == "/tmp/indice-teste"
    finally:
        monkeypatch.delenv("BULA_INDICE")
        importlib.reload(config)


def test_padroes_de_producao():
    assert config.ORIGENS_PERMITIDAS == []
    assert config.LIMITE_PESADO_POR_MINUTO == 60
    assert config.LIMITE_LEVE_POR_MINUTO == 300
    assert config.FILA_EXECUTANDO == 1 and config.FILA_ESPERANDO == 3
    assert config.FALAR is True          # a imagem de produção define BULA_FALAR=0
    assert config.AQUECER is False       # a imagem de produção define BULA_AQUECER=1
    assert config.LIMITE_POR_IP is False  # desligado pelo tests/conftest.py; o padrão é ligado
