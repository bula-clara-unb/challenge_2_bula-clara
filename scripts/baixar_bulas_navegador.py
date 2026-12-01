"""Baixa bulas do Bulário da ANVISA usando um NAVEGADOR DE VERDADE (Playwright), em vez de requests.

Por quê: a API do bulário responde 403 a scripts (requests), mas funciona no navegador. Aqui o Chrome
abre de verdade, você vê tudo e, se aparecer alguma verificação, resolve na mão. O script então faz as
consultas DE DENTRO da página (mesma sessão do navegador), uma por vez e devagar.

Se mesmo assim a consulta automática for recusada, entra o modo SEMIAUTOMÁTICO: o script pesquisa e
espera você clicar em "Bula do Paciente"; ele captura o PDF sozinho, salva com o nome certo e registra
a procedência. Você só clica.

Instalação (uma vez):
    pip install playwright
    playwright install chromium

Uso:
    python scripts/baixar_bulas_navegador.py dipirona "losartana potassica" omeprazol
    python scripts/baixar_bulas_navegador.py --lista nomes.txt          (um nome por linha)
    python scripts/baixar_bulas_navegador.py --manual dipirona           (pula direto pro semiautomático)

Os PDFs vão para data/bulas/<nome>.pdf (já existentes são pulados) e a procedência para metadados.json.
"""
import argparse
import base64
import random
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bula_clara import config  # noqa: E402
from bula_clara.ingestao import ler_texto  # noqa: E402
from bula_clara.procedencia import ORIGEM_ANVISA, extrair_data_aprovacao, registrar  # noqa: E402

SITE = "https://consultas.anvisa.gov.br/#/bulario/"
PERFIL = config.RAIZ / ".playwright-perfil"   # guarda cookies entre execuções (fora do git)
PASTA = config.PASTA_PDFS

# roda dentro da página: usa a sessão/cookies do navegador
JS_BUSCAR = """async (nome) => {
  const url = '/api/consulta/bulario?count=10&page=1&filter%5BnomeProduto%5D=' + encodeURIComponent(nome);
  const r = await fetch(url, {headers: {'Authorization': 'Guest', 'Accept': 'application/json'}});
  if (!r.ok) return {status: r.status};
  return {status: r.status, dados: await r.json()};
}"""
JS_PDF = """async (id) => {
  const r = await fetch('/api/consulta/medicamentos/arquivo/bula/parecer/' + id + '/?Authorization=Guest');
  if (!r.ok) return {status: r.status};
  const b = new Uint8Array(await r.arrayBuffer());
  let s = ''; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000));
  return {status: r.status, b64: btoa(s)};
}"""


def arquivo(nome: str) -> Path:
    return PASTA / f"{nome.strip().lower().replace(' ', '_')}.pdf"


def pausa(a=3.0, b=6.0):
    time.sleep(random.uniform(a, b))   # ritmo de gente, para não sobrecarregar o site


def salvar(nome: str, pdf: bytes, fabricante: str | None):
    destino = arquivo(nome)
    if not pdf.startswith(b"%PDF"):
        raise ValueError("o arquivo recebido não é PDF")
    destino.write_bytes(pdf)
    versao = extrair_data_aprovacao(ler_texto(destino))
    registrar(PASTA, destino.name, origem=ORIGEM_ANVISA, fabricante=fabricante,
              versao_bula=versao, data_coleta=date.today().isoformat())
    print(f"  ✓ {destino.name}  ({fabricante or 'fabricante ?'}, versão {versao or 'não informada'})")


def automatico(page, nome: str) -> bool:
    r = page.evaluate(JS_BUSCAR, nome)
    if r["status"] != 200:
        print(f"  ! consulta recusada (HTTP {r['status']})")
        return False
    itens = [i for i in r["dados"].get("content", []) if i.get("idBulaPacienteProtegido")]
    if not itens:
        print("  ! nenhum resultado com Bula do Paciente (tente outro nome, ex.: com o sal: 'losartana potassica')")
        return True   # não adianta o modo manual: a busca funcionou, só não achou
    item = itens[0]
    print(f"  → {item.get('nomeProduto')} — {item.get('razaoSocial')}  ({len(itens)} opções; usando a 1ª)")
    pausa(1.5, 3)
    p = page.evaluate(JS_PDF, item["idBulaPacienteProtegido"])
    if p["status"] != 200:
        print(f"  ! download recusado (HTTP {p['status']})")
        return False
    salvar(nome, base64.b64decode(p["b64"]), item.get("razaoSocial"))
    return True


def semiautomatico(context, page, nome: str, capturados: list) -> bool:
    capturados.clear()
    page.goto(SITE)
    print(f"  ✋ No navegador: pesquise \"{nome}\" e clique em \"Bula do Paciente\" (prefira genérico/referência).")
    print("     Esperando o PDF (até 3 min)... ")
    fim = time.time() + 180
    while time.time() < fim and not capturados:
        page.wait_for_timeout(500)
    if not capturados:
        print("  ! tempo esgotado, pulando")
        return False
    salvar(nome, capturados[0], None)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("nomes", nargs="*")
    ap.add_argument("--lista", help="arquivo .txt com um nome por linha")
    ap.add_argument("--manual", action="store_true", help="usar direto o modo semiautomático")
    a = ap.parse_args()
    nomes = list(a.nomes)
    if a.lista:
        nomes += [l.strip() for l in Path(a.lista).read_text(encoding="utf-8").splitlines() if l.strip()]
    pendentes = [n for n in nomes if not arquivo(n).exists()]
    for n in set(nomes) - set(pendentes):
        print(f"  = {arquivo(n).name}: já existe")
    if not pendentes:
        return

    from playwright.sync_api import sync_playwright
    PASTA.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        try:   # usa o Chrome instalado, se houver (menos chance de bloqueio); senão o Chromium do Playwright
            context = pw.chromium.launch_persistent_context(str(PERFIL), channel="chrome", headless=False,
                                                            accept_downloads=True, locale="pt-BR")
        except Exception:  # noqa: BLE001
            context = pw.chromium.launch_persistent_context(str(PERFIL), headless=False,
                                                            accept_downloads=True, locale="pt-BR")
        capturados: list[bytes] = []

        def ao_responder(resp):   # pega qualquer PDF que o site abrir/baixar (modo semiautomático)
            try:
                if "application/pdf" in (resp.headers.get("content-type") or ""):
                    capturados.append(resp.body())
            except Exception:  # noqa: BLE001
                pass

        def ao_baixar(download):
            capturados.append(Path(download.path()).read_bytes())

        context.on("response", ao_responder)
        context.on("page", lambda p: p.on("download", ao_baixar))
        page = context.pages[0] if context.pages else context.new_page()
        page.on("download", ao_baixar)
        page.goto(SITE)
        input("\nO site abriu. Se aparecer alguma verificação, resolva no navegador. Depois aperte Enter aqui... ")

        modo_manual = a.manual
        falhas = []
        for nome in pendentes:
            print(f"\n{nome}")
            ok = False
            if not modo_manual:
                try:
                    ok = automatico(page, nome)
                except Exception as e:  # noqa: BLE001
                    print(f"  ! erro: {e}")
                if not ok:
                    print("  (passando para o modo semiautomático daqui em diante)")
                    modo_manual = True
            if not ok and modo_manual:
                ok = semiautomatico(context, page, nome, capturados)
            if not ok:
                falhas.append(nome)
            pausa()
        context.close()

    print(f"\nPronto: {len(pendentes) - len(falhas)}/{len(pendentes)} baixadas.")
    if falhas:
        print("Faltaram:", ", ".join(falhas))
    print("Confira com:  python scripts/validar_bulas.py")


if __name__ == "__main__":
    main()
