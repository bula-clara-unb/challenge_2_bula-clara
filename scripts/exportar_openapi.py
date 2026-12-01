"""Escreve o OpenAPI da API em JSON, sem subir servidor (#23).

Uso:  python scripts/exportar_openapi.py [saida.json]      (sem argumento, imprime na tela)
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from bula_clara.api import app  # noqa: E402


def openapi() -> dict:
    return app.openapi()


if __name__ == "__main__":
    texto = json.dumps(openapi(), ensure_ascii=False, indent=2) + "\n"
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(texto, encoding="utf-8")
    else:
        print(texto, end="")
