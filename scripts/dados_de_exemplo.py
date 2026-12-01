"""Gera os dados de exemplo para rodar a API sem baixar nada: as bulas fictícias de tests/fixtures.

Uso:  python scripts/dados_de_exemplo.py [pasta]      (padrão: data/exemplo)
Depois: BULA_DADOS=data/exemplo BULA_LLM=mock BULA_RECUPERADOR=tfidf uvicorn bula_clara.api:app --port 8000
As respostas são de mentira, e o app mostra a faixa de teste enquanto esses dados estiverem em uso.
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from bula_clara import config, ingestao  # noqa: E402


def gerar(pasta: Path) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    ingestao.main(RAIZ / "tests" / "fixtures", pasta / "chunks.jsonl")
    (pasta / config.NOME_MARCADOR_DADOS_DE_EXEMPLO).write_text(
        "Bulas fictícias de tests/fixtures. Não são bulas reais.\n", encoding="utf-8")
    return pasta


if __name__ == "__main__":
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "data" / "exemplo"
    print(f"Dados de exemplo em {gerar(destino)}")
