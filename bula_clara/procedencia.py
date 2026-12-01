"""Procedência das bulas: de onde veio cada PDF e de quando ele é.

Fica em `data/bulas/metadados.json`, um objeto por arquivo:

    {"losartana.pdf": {"origem": "Bulário Eletrônico da ANVISA", "fabricante": null,
                       "versao_bula": "2025-11-03", "data_coleta": "2026-11-20"}}

- `versao_bula`: data em que a ANVISA aprovou aquele texto de bula ("Esta bula foi aprovada pela Anvisa em
  dd/mm/aaaa"). Só é preenchida quando a própria bula traz exatamente UMA data assim; se não traz, ou traz
  datas diferentes (um PDF com várias apresentações), fica `null`. Nunca é chutada.
- `data_coleta`: dia em que o grupo baixou o PDF (mitigação do risco R5 do docs/definicoes.md).
"""
import json
import re
from datetime import date
from pathlib import Path

ARQUIVO = "metadados.json"
ORIGEM_ANVISA = "Bulário Eletrônico da ANVISA"
CAMPOS = ("origem", "fabricante", "versao_bula", "data_coleta")

_APROVADA = re.compile(r"aprovad[ao]\s+pela\s+anvisa\s+em\s*(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})", re.IGNORECASE)


def extrair_data_aprovacao(texto: str) -> str | None:
    """Data ISO de "aprovada pela Anvisa em dd/mm/aaaa", ou None se não houver uma única data válida."""
    datas = set()
    for d, m, a in _APROVADA.findall(texto):
        try:
            datas.add(date(int(a), int(m), int(d)).isoformat())
        except ValueError:
            return None
    return datas.pop() if len(datas) == 1 else None


def carregar_metadados(pasta: Path) -> dict:
    arq = pasta / ARQUIVO
    if not arq.exists():
        return {}
    dados = json.loads(arq.read_text(encoding="utf-8"))
    return dados if isinstance(dados, dict) else {}


def salvar_metadados(pasta: Path, dados: dict) -> None:
    ordenado = {k: dados[k] for k in sorted(dados)}
    (pasta / ARQUIVO).write_text(json.dumps(ordenado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def registrar(pasta: Path, arquivo: str, **campos) -> dict:
    """Grava/atualiza a procedência de um arquivo, mantendo os campos que já existiam."""
    dados = carregar_metadados(pasta)
    entrada = {c: None for c in CAMPOS} | dados.get(arquivo, {}) | campos
    dados[arquivo] = entrada
    salvar_metadados(pasta, dados)
    return entrada
