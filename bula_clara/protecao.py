"""Proteções da API em produção (docs/docker.md, "Mudanças na API").

- Fila: as rotas pesadas (LLM, OCR, Whisper) rodam uma por vez, com poucos pedidos esperando. Passou disso,
  `Ocupado`, e a API responde 503. É o que segura a VM de 4 GB numa rajada, venha de um IP ou de muitos.
- LimitePorIP: janela deslizante de 60 s por IP, só contra um cliente descontrolado.

Os dois guardam tudo em memória: a API roda com um worker só.
"""
import threading
import time
from collections import deque
from collections.abc import Callable
from contextlib import contextmanager

JANELA = 60.0


class Ocupado(Exception):
    """A fila está cheia: a API responde 503 e o app mostra "tentar de novo"."""


class Fila:
    def __init__(self, executando: int, esperando: int):
        self._vagas = threading.Semaphore(max(executando, 0))
        self._trava = threading.Lock()
        self._limite = executando + esperando
        self.dentro = 0

    @contextmanager
    def vez(self):
        with self._trava:
            if self.dentro >= self._limite:
                raise Ocupado
            self.dentro += 1
        try:
            with self._vagas:
                yield
        finally:
            with self._trava:
                self.dentro -= 1

    def executar(self, fn: Callable, *args, **kwargs):
        with self.vez():
            return fn(*args, **kwargs)


class LimitePorIP:
    def __init__(self, por_minuto: Callable[[], int], relogio: Callable[[], float] = time.monotonic,
                 max_ips: int = 10_000):
        self._por_minuto = por_minuto
        self._relogio = relogio
        self._max_ips = max_ips
        self._pedidos: dict[str, deque[float]] = {}
        self._trava = threading.Lock()

    def permitir(self, ip: str) -> float | None:
        """None se pode seguir; senão, quantos segundos esperar."""
        agora = self._relogio()
        limite = self._por_minuto()
        with self._trava:
            if len(self._pedidos) >= self._max_ips:
                self._esquecer_parados(agora)
            fila = self._pedidos.setdefault(ip, deque())
            while fila and agora - fila[0] >= JANELA:
                fila.popleft()
            if limite <= 0:
                return JANELA
            if len(fila) >= limite:
                return JANELA - (agora - fila[0])
            fila.append(agora)
            return None

    def _esquecer_parados(self, agora: float) -> None:
        parados = [ip for ip, f in self._pedidos.items() if not f or agora - f[-1] >= JANELA]
        for ip in parados:
            del self._pedidos[ip]

    def ips(self) -> list[str]:
        with self._trava:
            return list(self._pedidos)

    def zerar(self) -> None:
        with self._trava:
            self._pedidos.clear()
