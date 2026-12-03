import threading
import time

import pytest

from bula_clara.protecao import Fila, LimitePorIP, Ocupado


def _esperar(condicao, segundos=5):
    fim = time.monotonic() + segundos
    while time.monotonic() < fim:
        if condicao():
            return
        time.sleep(0.01)
    raise AssertionError("a condição não aconteceu a tempo")


def test_fila_um_por_vez_e_recusa_quando_lota():
    fila = Fila(executando=1, esperando=1)
    liberar, dentro = threading.Event(), threading.Event()

    def ocupar():
        with fila.vez():
            dentro.set()
            liberar.wait(5)

    t1 = threading.Thread(target=ocupar)
    t1.start()
    dentro.wait(5)
    t2 = threading.Thread(target=fila.executar, args=(lambda: None,))
    t2.start()
    _esperar(lambda: fila.dentro == 2)          # um executando, um esperando
    with pytest.raises(Ocupado):
        fila.executar(lambda: None)
    liberar.set()
    t1.join(5)
    t2.join(5)
    assert fila.dentro == 0
    assert fila.executar(lambda x: x * 2, 21) == 42


def test_fila_libera_a_vaga_mesmo_com_erro():
    fila = Fila(executando=1, esperando=0)

    def falha():
        raise ValueError("quebrou")

    with pytest.raises(ValueError):
        fila.executar(falha)
    assert fila.executar(lambda: "ok") == "ok"


def test_fila_sem_vaga_nenhuma_recusa_na_hora():
    with pytest.raises(Ocupado):
        Fila(executando=0, esperando=0).executar(lambda: None)


def test_limite_conta_por_minuto_e_por_ip():
    agora = [0.0]
    limite = LimitePorIP(lambda: 2, relogio=lambda: agora[0])
    assert limite.permitir("1.1.1.1") is None
    assert limite.permitir("1.1.1.1") is None
    assert limite.permitir("1.1.1.1") == pytest.approx(60)
    assert limite.permitir("2.2.2.2") is None
    agora[0] = 30.0
    assert limite.permitir("1.1.1.1") == pytest.approx(30)
    agora[0] = 60.0
    assert limite.permitir("1.1.1.1") is None


def test_limite_le_o_valor_a_cada_pedido():
    valor = [1]
    limite = LimitePorIP(lambda: valor[0], relogio=lambda: 0.0)
    assert limite.permitir("a") is None
    assert limite.permitir("a") is not None
    valor[0] = 5
    assert limite.permitir("a") is None


def test_limite_esquece_ips_parados():
    agora = [0.0]
    limite = LimitePorIP(lambda: 5, relogio=lambda: agora[0], max_ips=2)
    limite.permitir("a")
    limite.permitir("b")
    agora[0] = 61.0
    limite.permitir("c")
    assert set(limite.ips()) == {"c"}


def test_zerar():
    limite = LimitePorIP(lambda: 1, relogio=lambda: 0.0)
    limite.permitir("a")
    limite.zerar()
    assert limite.permitir("a") is None
