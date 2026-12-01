"""Importa bulas baixadas À MÃO do Bulário da ANVISA: identifica o remédio, renomeia, move e registra.

Fluxo:
  1. No seu navegador, baixe as "Bula do Paciente" que quiser (vão para Downloads com qualquer nome).
  2. python scripts/importar_bulas.py
  3. Confirme (Enter) ou corrija o nome sugerido para cada PDF.

Para cada PDF da pasta de origem (padrão: ~/Downloads, só os baixados nos últimos 2 dias):
  - confere se é BULA DO PACIENTE (bula do profissional e outros PDFs são ignorados);
  - sugere o nome a partir da capa da bula (marca®, se houver; senão o princípio ativo);
  - move para data/bulas/<nome>.pdf e registra a procedência em metadados.json
    (origem ANVISA, fabricante, versão aprovada escrita na bula, data do download).
Não acessa o site da ANVISA: só organiza o que você já baixou.

Opções:
  --pasta CAMINHO     pasta de origem (padrão: Downloads)
  --dias N            só PDFs modificados nos últimos N dias (padrão 2; 0 = todos)
  --sim               aceita os nomes sugeridos sem perguntar
  --copiar            copia em vez de mover (mantém o original em Downloads)
"""
import argparse
import re
import shutil
import sys
import time
import unicodedata
from datetime import date
from pathlib import Path

from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bula_clara import config  # noqa: E402
from bula_clara.ingestao import ler_texto  # noqa: E402
from bula_clara.procedencia import ORIGEM_ANVISA, carregar_metadados, extrair_data_aprovacao, registrar  # noqa: E402
from bula_clara.secoes import dividir_em_secoes  # noqa: E402

DESTINO = config.PASTA_PDFS
MIN_SECOES_PACIENTE = 5

# linhas de cabeçalho da capa que não são o nome do remédio
_CABECALHO = re.compile(r"^(modelo de bula|paciente|bula (para )?(o )?paciente|.*\s-\s*paciente|"
                        r"medicamento gen[ée]rico.*|lei n.*|i+\s*-\s*identifica.*|identifica[çc][ãa]o do medicamento)$", re.I)
# a partir destas linhas a capa já passou do nome (empresa, forma farmacêutica, dose...)
_FIM_NOME = re.compile(r"(bula|comprimid|c[áa]psul|solu[çc][ãa]o|suspens|xarope|gotas|drágea|dr[áa]gea|pomada|creme|"
                       r"injet|spray|aerossol|p[óo] |\bmg\b|\bml\b|\bmcg\b|ltda|s\.?/?a\.?$|ind[úu]stria|laborat|"
                       r"farmac[êe]utic|apresenta|composi)", re.I)
_EMPRESA_LINHA = re.compile(r"(\bltda\b|\bs\.?\s?/?a\.?\s*$|\bs\.a\.|ind[úu]stria|laborat[óo]rio|farmac[êe]utica)", re.I)


def slug(nome: str) -> str:
    nome = unicodedata.normalize("NFKD", nome.lower())
    nome = "".join(c for c in nome if not unicodedata.combining(c))
    nome = re.sub(r"\s*\+\s*", "+", nome)
    nome = re.sub(r"[^a-z0-9+]+", "_", nome).strip("_")
    return nome


def linhas_capa(pdf: Path) -> list[str]:
    texto = PdfReader(pdf).pages[0].extract_text() or ""
    return [l.strip() for l in texto.splitlines() if l.strip()]


_LIXO = re.compile(r"^\d+$|_|\(paciente\)|\d{2}/\d{4}|propriedade|uso interno|r[óo]tulo|^\(.*\)?$|^vp\d+$", re.I)
_SAL_ANTES = re.compile(r"^(cloridrato|dicloridrato|maleato|bissulfato|hemifumarato|fumarato|succinato|besilato|mesilato|"
                        r"sulfato|tartarato|citrato|acetato|bromidrato|fosfato|valerato|propionato|carbonato) de\s+", re.I)
_SAL_DEPOIS = re.compile(r"\s+(s[óo]dica|s[óo]dico|pot[áa]ssica|pot[áa]ssico|c[áa]lcica|c[áa]lcico|magn[ée]sica|"
                         r"monoidratad[oa]|di-?hidratad[oa]|tri-?hidratad[oa]|-?\s*vp\d+)$", re.I)


def _sem_sal(nome: str) -> str:
    nome = re.sub(r"\s*-\s*vp\d+$", "", nome, flags=re.I)
    nome = _SAL_ANTES.sub("", nome)
    return _SAL_DEPOIS.sub("", nome).strip()


def sugerir_nome(linhas: list[str], texto: str = "") -> str | None:
    """Marca (linha com ®) se houver; senão o princípio ativo (sem o sal), escolhido entre as linhas do nome
    da capa como o que mais se repete no texto da bula."""
    candidatas = []
    for l in linhas[:25]:
        if _CABECALHO.match(l) or _LIXO.search(l):
            continue
        if _FIM_NOME.search(l) and "®" not in l:
            if candidatas:
                break
            continue
        if candidatas and candidatas[-1].lower().endswith(" de"):   # "hemifumarato de" + "quetiapina"
            candidatas[-1] += " " + l
        else:
            candidatas.append(l)
    marcas = [l for l in candidatas if "®" in l]
    if marcas:
        return slug(marcas[0].replace("®", " "))
    if not candidatas:
        return None
    base = texto.lower()
    melhor = max(candidatas, key=lambda c: (base.count(_sem_sal(c).lower()), -candidatas.index(c)))
    return slug(_sem_sal(melhor))


def fabricante(linhas: list[str], texto: str) -> str | None:
    """Linha da empresa na capa; se não houver, a primeira empresa citada nos Dizeres Legais."""
    def achar(ls):
        for l in ls:
            if _EMPRESA_LINHA.search(l) and not _LIXO.search(l):
                return re.sub(r"\s+", " ", l).strip(" .,")
        return None
    f = achar(linhas[:25])
    if f:
        return f
    m = re.search(r"DIZERES LEGAIS(.{0,1500})", texto, re.S | re.I)
    return achar([l.strip() for l in m.group(1).splitlines()]) if m else None


def eh_bula_paciente(texto: str) -> bool:
    return len(dividir_em_secoes(texto)) >= MIN_SECOES_PACIENTE


def perguntar(msg: str) -> str:
    try:
        return input(msg).strip()
    except EOFError:
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pasta", default=str(Path.home() / "Downloads"))
    ap.add_argument("--dias", type=float, default=2)
    ap.add_argument("--sim", action="store_true")
    ap.add_argument("--copiar", action="store_true")
    a = ap.parse_args()

    origem = Path(a.pasta).expanduser()
    limite = time.time() - a.dias * 86400 if a.dias else 0
    pdfs = sorted((p for p in origem.glob("*.pdf") if p.stat().st_mtime >= limite), key=lambda p: p.stat().st_mtime)
    if not pdfs:
        raise SystemExit(f"Nenhum PDF em {origem}" + (f" dos últimos {a.dias:g} dias" if a.dias else ""))
    DESTINO.mkdir(parents=True, exist_ok=True)
    meta = carregar_metadados(DESTINO)
    importadas, ignoradas = [], []

    for pdf in pdfs:
        print(f"\n📄 {pdf.name}")
        try:
            texto = ler_texto(pdf)
        except Exception as e:  # noqa: BLE001
            print(f"  ! não consegui ler o PDF ({e})"); ignoradas.append(pdf.name); continue
        if not eh_bula_paciente(texto):
            print("  – não parece BULA DO PACIENTE (ou é a do profissional): ignorado")
            ignoradas.append(pdf.name); continue
        linhas = linhas_capa(pdf)
        sugestao = sugerir_nome(linhas, texto)
        if a.sim and sugestao:
            nome = sugestao
        else:
            r = perguntar(f"  nome sugerido: {sugestao or '(não identifiquei)'}  [Enter = aceitar / digite outro / - = pular]: ")
            if r == "-" or (not r and not sugestao):
                ignoradas.append(pdf.name); continue
            nome = slug(r) if r else sugestao
        destino = DESTINO / f"{nome}.pdf"
        if destino.exists():
            v = meta.get(destino.name, {}).get("versao_bula")
            r = "n" if a.sim else perguntar(f"  {destino.name} já existe (versão {v or '?'}). Substituir? [s/N]: ").lower()
            if r != "s":
                print("  = mantido o que já existia"); ignoradas.append(pdf.name); continue
        coleta = date.fromtimestamp(pdf.stat().st_mtime).isoformat()   # dia do download
        (shutil.copy2 if a.copiar else shutil.move)(str(pdf), str(destino))
        versao = extrair_data_aprovacao(texto)
        fab = fabricante(linhas, texto)
        registrar(DESTINO, destino.name, origem=ORIGEM_ANVISA, fabricante=fab, versao_bula=versao, data_coleta=coleta)
        print(f"  ✓ data/bulas/{destino.name}  ({fab or 'fabricante ?'}, versão {versao or 'não informada'})")
        importadas.append(destino.name)

    print(f"\nImportadas: {len(importadas)} · Ignoradas: {len(ignoradas)}")
    if importadas:
        print("Próximo passo:  python scripts/validar_bulas.py  e  python -m bula_clara.ingestao")


if __name__ == "__main__":
    main()
