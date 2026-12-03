"""Métrica da voz (#19): taxa de erro de palavras (WER) da transcrição e teste da resposta falada.

Como preparar (no seu PC):
  1. Grave de 5 a 10 perguntas no celular (o áudio do WhatsApp serve) e copie para data/avaliacao/audios/.
  2. Para cada áudio, crie um .txt com o MESMO nome e o texto exato que você leu:
       data/avaliacao/audios/pergunta_01.ogg
       data/avaliacao/audios/pergunta_01.txt   ->  posso tomar ibuprofeno com losartana
  3. pip install -r requirements-multimodal.txt
  4. python scripts/avaliar_voz.py
     (na 1ª vez o Whisper baixa o modelo "small", ~500 MB. Para testar mais rápido: BULA_WHISPER=base)

Saída: resultados/voz_<data>.md. Os áudios ficam fora do git (é a voz de vocês).
Opção --sem-fala pula o teste da resposta em áudio (texto -> fala).
"""
import argparse
import re
import statistics
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from bula_clara.secoes import normalizar  # noqa: E402

PASTA = RAIZ / "data" / "avaliacao" / "audios"
EXTENSOES = {".ogg", ".opus", ".mp3", ".wav", ".m4a", ".webm", ".aac"}
RESPOSTA_DE_TESTE = ("A losartana é usada para tratar a pressão alta [1]. Tome 50 mg uma vez ao dia, como na receita [2].\n\n"
                     "Fontes (bula ANVISA):\n[1] Losartana — Para que serve")


def palavras(texto: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", normalizar(texto))


def wer(referencia: str, hipotese: str) -> float:
    """Word Error Rate: (substituições + inserções + remoções) / palavras da referência."""
    r, h = palavras(referencia), palavras(hipotese)
    if not r:
        return 0.0 if not h else 1.0
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        anterior, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            atual = min(d[j] + 1, d[j - 1] + 1, anterior + (r[i - 1] != h[j - 1]))
            anterior, d[j] = d[j], atual
    return d[len(h)] / len(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sem-fala", action="store_true", help="não testa a resposta em áudio")
    a = ap.parse_args()
    audios = sorted(p for p in PASTA.glob("*") if p.suffix.lower() in EXTENSOES)
    if not audios:
        raise SystemExit(f"Nenhum áudio em {PASTA}. Veja as instruções no topo deste arquivo.")

    from bula_clara.multimodal.voz import transcrever
    linhas, erros, tempos = [], [], []
    for audio in audios:
        gabarito = audio.with_suffix(".txt")
        esperado = gabarito.read_text(encoding="utf-8").strip() if gabarito.exists() else None
        t = time.perf_counter()
        r = transcrever(audio)
        tempos.append(time.perf_counter() - t)
        taxa = wer(esperado, r["texto"]) if esperado else None
        if taxa is not None:
            erros.append(taxa)
        print(f"{audio.name}: {r['texto']!r}" + (f"  (WER {taxa:.0%})" if taxa is not None else "  (sem .txt)"))
        linhas.append(f"| {audio.name} | {r['duracao_s']} s | {esperado or '—'} | {r['texto']} | "
                      f"{'—' if taxa is None else f'{taxa:.0%}'} |")

    md = ["# Avaliação da voz (#19)", "",
          f"**{len(audios)} áudios** · WER médio: **{statistics.mean(erros):.1%}** · "
          f"frases perfeitas: {sum(e == 0 for e in erros)}/{len(erros)} · "
          f"tempo mediano de transcrição: {statistics.median(tempos):.1f} s" if erros else
          f"**{len(audios)} áudios** (sem .txt de gabarito: WER não calculado)", "",
          "| Áudio | Duração | Texto lido | Transcrição | WER |", "|---|---|---|---|---|", *linhas]

    if not a.sem_fala:
        from bula_clara.multimodal.voz import falar, texto_para_fala
        t = time.perf_counter()
        try:
            caminho = falar(RESPOSTA_DE_TESTE, RAIZ / "resultados" / "resposta_falada_teste.wav")
            md += ["", "## Resposta falada (texto → fala, offline)", "",
                   f"Gerada em {time.perf_counter() - t:.1f} s: `{caminho.relative_to(RAIZ)}` (ouça e confira).", "",
                   f"Texto lido: _{texto_para_fala(RESPOSTA_DE_TESTE)}_"]
        except Exception as e:  # noqa: BLE001
            md += ["", "## Resposta falada", "", f"❌ Falhou: `{e}`"]

    texto = "\n".join(md)
    (RAIZ / "resultados").mkdir(exist_ok=True)
    saida = RAIZ / "resultados" / f"voz_{time.strftime('%Y%m%d_%H%M')}.md"
    saida.write_text(texto, encoding="utf-8")
    print("\n" + texto + f"\n\nSalvo em {saida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
