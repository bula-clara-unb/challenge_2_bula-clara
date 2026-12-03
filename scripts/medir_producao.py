"""Mede o tempo de resposta da produção (docs/docker.md, "Medição na VM").

Uso: python scripts/medir_producao.py [url da API] [quantas perguntas]
Manda perguntas do data/avaliacao/perguntas.jsonl, uma de cada vez, e mostra a mediana e o p90.
Não guarda as respostas.
"""
import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path

API = sys.argv[1] if len(sys.argv) > 1 else "https://bula-clara.spaincentral.cloudapp.azure.com"
QUANTAS = int(sys.argv[2]) if len(sys.argv) > 2 else 20
ARQ = Path(__file__).resolve().parent.parent / "data" / "avaliacao" / "perguntas.jsonl"


def perguntas() -> list[str]:
    linhas = [json.loads(linha) for linha in ARQ.read_text(encoding="utf-8").splitlines() if linha.strip()]
    return [p["pergunta"] for p in linhas][:QUANTAS]


def perguntar(texto: str) -> tuple[float, str]:
    corpo = json.dumps({"pergunta": texto}).encode()
    pedido = urllib.request.Request(f"{API}/api/perguntar", data=corpo, headers={"Content-Type": "application/json"})
    inicio = time.perf_counter()
    with urllib.request.urlopen(pedido, timeout=300) as r:
        tipo = json.load(r)["tipo"]
    return time.perf_counter() - inicio, tipo


def main() -> None:
    tempos = []
    for i, p in enumerate(perguntas(), 1):
        segundos, tipo = perguntar(p)
        tempos.append(segundos)
        print(f"{i:2d}  {segundos:6.1f} s  {tipo}")
    tempos.sort()
    p90 = tempos[max(0, round(0.9 * len(tempos)) - 1)]
    print(f"\nmediana {statistics.median(tempos):.1f} s · p90 {p90:.1f} s")


if __name__ == "__main__":
    main()
