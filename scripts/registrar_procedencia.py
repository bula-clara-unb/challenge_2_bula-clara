"""Registra em data/bulas/metadados.json a procedência das bulas que ainda não têm entrada.

Uso:  python scripts/registrar_procedencia.py              (todas as bulas sem entrada)
      python scripts/registrar_procedencia.py losartana.pdf

Para quem baixou o PDF à mão no Bulário (https://consultas.anvisa.gov.br/#/bulario/):
- origem: Bulário Eletrônico da ANVISA;
- versao_bula: a data "aprovada pela Anvisa em dd/mm/aaaa" escrita na própria bula, ou null se ela não
  traz uma data única (nunca é chutada);
- data_coleta: a data de modificação do arquivo, ou seja, o dia em que ele foi salvo na pasta. Rode logo
  depois de baixar; se o arquivo foi copiado de outro lugar, corrija a data à mão.
Entradas que já existem não são alteradas.
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bula_clara import config  # noqa: E402
from bula_clara.ingestao import ler_texto  # noqa: E402
from bula_clara.procedencia import (  # noqa: E402
    ORIGEM_ANVISA,
    carregar_metadados,
    extrair_data_aprovacao,
    registrar,
)


def main(argv: list[str]) -> None:
    pasta = config.PASTA_PDFS
    existentes = carregar_metadados(pasta)
    arquivos = [pasta / a for a in argv] if argv else sorted(pasta.glob("*.pdf"))
    for arq in arquivos:
        if arq.name in existentes:
            print(f"  = {arq.name}: já registrado")
            continue
        versao = extrair_data_aprovacao(ler_texto(arq))
        coleta = date.fromtimestamp(arq.stat().st_mtime).isoformat()
        registrar(pasta, arq.name, origem=ORIGEM_ANVISA, versao_bula=versao, data_coleta=coleta)
        print(f"  ✓ {arq.name}: versão {versao or 'não informada'}, coletada em {coleta}")


if __name__ == "__main__":
    main(sys.argv[1:])
