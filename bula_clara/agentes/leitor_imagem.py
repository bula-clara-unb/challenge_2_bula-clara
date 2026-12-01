"""Agente Leitor de Imagem — identifica o medicamento pela FOTO da caixa/cartela.

Fluxo: foto → OCR (bula_clara/multimodal/ocr.py) → texto → mesmo método do Agente Identificador
(nome, nome comercial e tolerância a erro de leitura). Também extrai a concentração (ex.: "50 mg"),
que é mostrada ao usuário para ele conferir com a caixa.
"""
import difflib
import re
import time

from ..multimodal.ocr import ResultadoOCR, ler_imagem
from ..secoes import normalizar
from .identificador import AgenteIdentificador

_CONCENTRACAO = re.compile(r"\b\d+(?:[.,]\d+)?\s?(?:mg|mcg|µg|g|ml|mg/ml|ui)\b", re.I)
CONFIANCA_MINIMA = 0.8


class AgenteLeitorImagem:
    nome = "leitor_imagem"

    def __init__(self, identificador: AgenteIdentificador, ocr=None):
        self.identificador = identificador
        self.ocr = ocr   # None = cria o OCR na primeira foto (evita carregar sem necessidade)

    def ler(self, imagem) -> dict:
        t = time.perf_counter()
        if self.ocr is None:
            from ..multimodal.ocr import criar_ocr
            self.ocr = criar_ocr()
        r: ResultadoOCR = ler_imagem(imagem, self.ocr)
        resultado = self.analisar_texto(r, t)
        if not resultado["medicamentos"]:   # caixa fotografada deitada: tenta girada
            from ..multimodal.ocr import abrir_imagem
            base = abrir_imagem(imagem)
            for angulo in (90, 270):
                r2 = ler_imagem(base.rotate(angulo, expand=True), self.ocr)
                tentativa = self.analisar_texto(r2, t)
                if tentativa["medicamentos"]:
                    return tentativa
        return resultado

    def _altura(self, med: str, palavras: list[tuple[str, float]]) -> float:
        """Maior altura relativa entre as palavras da foto que parecem um nome deste remédio."""
        termos = [k.split() for k, v in self.identificador.vocab.items() if v == med]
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

    def nomes_compostos(self, candidatos, palavras):
        """"TYLENOL ... SINUS" em linhas separadas: se todas as partes de um nome composto da base aparecem na
        foto, ele entra no lugar do nome mais curto que ele contém ("tylenol sinus" no lugar de "tylenol")."""
        lidas = {normalizar(p) for p, _ in palavras if len(p) >= 4}
        achados = dict(candidatos)
        for termo, med in self.identificador.vocab.items():
            partes = [p for p in termo.split() if len(p) >= 4]
            if len(partes) < 2 or med in achados:
                continue
            if all(any(difflib.SequenceMatcher(None, l, p).ratio() >= 0.8 for l in lidas) for p in partes):
                for curto in [m for m in achados if m != med and m in med]:
                    del achados[curto]
                achados[med] = 0.95
        return sorted(achados.items(), key=lambda x: -x[1])

    def ordenar_por_destaque(self, candidatos, palavras):
        """O nome do remédio é o texto em DESTAQUE na caixa. "Dores musculares" ou "dipirona 250 mg" em letra
        pequena não podem ganhar de PERFENOL ou BELSPAN em letra grande."""
        if not palavras:
            return candidatos
        pesos = {m: s * (0.4 + 0.6 * self._altura(m, palavras)) for m, s in candidatos}
        return sorted(candidatos, key=lambda c: -pesos[c[0]])

    def analisar_texto(self, r: ResultadoOCR, t: float | None = None) -> dict:
        candidatos = self.identificador.identificar(r.texto)
        if r.palavras:
            candidatos = self.ordenar_por_destaque(self.nomes_compostos(candidatos, r.palavras), r.palavras)
        confiaveis = [(m, s) for m, s in candidatos if s >= CONFIANCA_MINIMA]
        concentracoes = list(dict.fromkeys(c.replace(" ", "").lower() for c in _CONCENTRACAO.findall(r.texto)))
        if not confiaveis:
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
            "texto_ocr": r.texto,
            "confianca_ocr": round(r.confianca, 2),
            "ocr": r.backend,
            "mensagem": msg,
            "ms": round((time.perf_counter() - t) * 1000, 1) if t else None,
        }
