"""Agente Leitor de Imagem — identifica o medicamento pela FOTO da caixa/cartela.

Fluxo: foto → OCR (bula_clara/multimodal/ocr.py) → texto → mesmo método do Agente Identificador
(nome, nome comercial e tolerância a erro de leitura). Também extrai a concentração (ex.: "50 mg"),
que é mostrada ao usuário para ele conferir com a caixa.
"""
import difflib
import re
import threading
import time

from ..multimodal.ocr import ResultadoOCR, ler_imagem
from ..secoes import normalizar
from .identificador import AgenteIdentificador

_CONCENTRACAO = re.compile(r"\b\d+(?:[.,]\d+)?\s?(?:mg|mcg|µg|g|ml|mg/ml|ui)\b", re.I)
CONFIANCA_MINIMA = 0.8
# Um palpite abaixo disto (erro de leitura grande) nunca passa na frente de um nome lido exatamente, por
# maior que seja a letra. Acima, a letra maior decide: "DERFENOL" (0,88) em destaque ganha de "dipirona" no verso.
PALPITE_FORTE = 0.85
# Com menos palavras legíveis que isto, a foto provavelmente está deitada, e vale tentar girar.
POUCAS_PALAVRAS = 4


class AgenteLeitorImagem:
    nome = "leitor_imagem"

    def __init__(self, identificador: AgenteIdentificador, ocr=None):
        self.identificador = identificador
        self.ocr = ocr   # None = cria o OCR na primeira foto (evita carregar sem necessidade)
        # Duas primeiras fotos ao mesmo tempo não podem carregar o OCR duas vezes (o EasyOCR pesa centenas de MB).
        self._trava = threading.Lock()

    def ler(self, imagem) -> dict:
        t = time.perf_counter()
        if self.ocr is None:
            with self._trava:
                if self.ocr is None:
                    from ..multimodal import ocr as modulo_ocr
                    self.ocr = modulo_ocr.criar_ocr()
        from ..multimodal.ocr import abrir_imagem
        base = abrir_imagem(imagem)
        r: ResultadoOCR = ler_imagem(base, self.ocr)
        resultado = self.analisar_texto(r, t)
        # Caixa fotografada deitada: só tenta girar quando a foto está de lado ou quase nada foi lido. Uma caixa
        # em pé, bem lida, de um remédio fora da base não gasta mais OCR. As tentativas usam menos variantes.
        if not resultado["medicamentos"] and (base.width > base.height or _poucas_palavras(r)):
            for angulo in (90, 270):
                r2 = ler_imagem(base.rotate(angulo, expand=True), self.ocr, rapido=True)
                tentativa = self.analisar_texto(r2, t)
                if tentativa["medicamentos"]:
                    return tentativa
        return resultado

    def _altura(self, med: str, palavras: list[tuple[str, float]]) -> float:
        """Maior altura relativa entre as palavras da foto que parecem um nome deste remédio."""
        termos = self._termos_de(med)
        melhor = 0.0
        for palavra, altura in palavras:
            p = normalizar(palavra)
            if len(p) < 4:
                continue
            for partes in termos:
                if any(difflib.SequenceMatcher(None, p, parte).ratio() >= 0.8 for parte in partes if len(parte) >= 4):
                    melhor = max(melhor, altura)
                    break
        return melhor

    def _termos_de(self, med: str) -> list[list[str]]:
        return [k.split() for k, v in self.identificador.vocab.items() if v == med]

    def nomes_compostos(self, candidatos, palavras):
        """"TYLENOL ... SINUS" em linhas separadas: se as partes de um nome composto da base aparecem em
        sequência na foto (só com números ou palavras curtas entre elas), ele entra no lugar do nome mais curto
        que ele contém ("tylenol sinus" no lugar de "tylenol"). O curto só sai se for um termo inteiro do composto
        e se não aparecer em outro lugar da caixa: "TYLENOL SINUS ... TYLENOL" fica com os dois, como no
        Identificador."""
        lidas = [normalizar(p) for p, _ in palavras]
        lidas = [p for p in lidas if len(p) >= 4 and p.isalpha()]

        def parece(lida, parte):
            return difflib.SequenceMatcher(None, lida, parte).ratio() >= 0.8

        achados = dict(candidatos)
        for termo, med in self.identificador.vocab.items():
            partes = termo.split()
            if len(partes) < 2 or med in achados or any(len(p) < 4 for p in partes):
                continue
            # as partes em palavras vizinhas e na ordem
            inicio = next((i for i in range(len(lidas) - len(partes) + 1)
                           if all(parece(lidas[i + j], p) for j, p in enumerate(partes))), None)
            if inicio is None:
                continue
            usadas = set(range(inicio, inicio + len(partes)))
            for curto in [m for m in achados if m != med]:
                dentro = any(len(t) < len(partes) and any(partes[i:i + len(t)] == t for i in range(len(partes)))
                             for t in self._termos_de(curto))
                fora = any(parece(lidas[i], t[0]) for t in self._termos_de(curto) if len(t) == 1
                           for i in range(len(lidas)) if i not in usadas)
                if dentro and not fora:
                    del achados[curto]
            achados[med] = 0.95
        return sorted(achados.items(), key=lambda x: -x[1])

    def ordenar_por_destaque(self, candidatos, palavras):
        """O nome do remédio é o texto em DESTAQUE na caixa. "Dores musculares" ou "dipirona 250 mg" em letra
        pequena não podem ganhar de PERFENOL ou BELSPAN em letra grande."""
        if not palavras:
            return candidatos
        pesos = {m: s * (0.4 + 0.6 * self._altura(m, palavras)) for m, s in candidatos}
        # Palpites fracos ficam sempre atrás dos fortes (e dos exatos); dentro de cada grupo, vale o destaque.
        return sorted(candidatos, key=lambda c: (c[1] < PALPITE_FORTE, -pesos[c[0]]))

    def analisar_texto(self, r: ResultadoOCR, t: float | None = None) -> dict:
        candidatos = self.identificador.identificar(r.texto)
        if r.palavras:
            candidatos = self.ordenar_por_destaque(self.nomes_compostos(candidatos, r.palavras), r.palavras)
        confiaveis = [(m, s) for m, s in candidatos if s >= CONFIANCA_MINIMA]
        concentracoes = list(dict.fromkeys(c.replace(" ", "").lower() for c in _CONCENTRACAO.findall(r.texto)))
        # "Li, mas não conheço" (#66): a foto tem texto legível, mas nenhum nome da base. Não adianta fotografar
        # de novo, então a mensagem não culpa a foto.
        fora_da_base = not confiaveis and not _poucas_palavras(r)
        if fora_da_base:
            msg = ("Consegui ler a caixa, mas esse remédio ainda não está no Bula Clara. "
                   "Pergunte ao farmacêutico, ou digite o nome de outro remédio.")
        elif not confiaveis:
            msg = ("Não consegui ler o nome do remédio na foto. Tente de novo com a caixa de frente, "
                   "bem iluminada e sem reflexo — ou digite o nome.")
        elif len(confiaveis) > 1:
            msg = "Encontrei mais de um nome na foto: " + ", ".join(m for m, _ in confiaveis) + ". Confira se está certo."
        else:
            msg = f"Identifiquei na foto: {confiaveis[0][0]}" + (f" ({', '.join(concentracoes)})" if concentracoes else "") + "."
        return {
            "medicamentos": [m for m, _ in confiaveis],
            "candidatos": candidatos,
            "concentracoes": concentracoes,
            "fora_da_base": fora_da_base,
            "texto_ocr": r.texto,
            "confianca_ocr": round(r.confianca, 2),
            "ocr": r.backend,
            "mensagem": msg,
            "ms": round((time.perf_counter() - t) * 1000, 1) if t else None,
        }


def _poucas_palavras(r: ResultadoOCR) -> bool:
    legiveis = [p for p in re.findall(r"[^\W\d_]+", r.texto) if len(p) >= 4]
    return len(legiveis) < POUCAS_PALAVRAS
