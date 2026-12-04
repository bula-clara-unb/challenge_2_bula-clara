# Avaliação da voz (#19) — com os nomes dos remédios no prompt do Whisper

Whisper "small", CPU (Colab), `prompt_inicial()` com os nomes da base. Mesmos 5 áudios da linha de base.

**5 áudios** · WER médio: **15.3%** (antes 27.3%) · frases perfeitas: 3/5 (antes 2/5) · tempo mediano: 1.6 s (antes 1.3 s)

| Áudio | Texto lido | Transcrição | WER | Antes |
|---|---|---|---|---|
| pergunta_01.ogg | Para que serve a losartana? | Para que serve a losartana? | 0% | 20% |
| pergunta_02.ogg | Posso tomar ibuprofeno com varfarina? | Posso tomar ibuprofeno com varfarina. | 0% | 0% |
| pergunta_03.ogg | Quais os efeitos colaterais da dipirona? | Quais os efeitos quaterais da dipirona? | 17% | 17% |
| pergunta_04.ogg | Como devo guardar a insulina? | Como devo guardar a insulina? | 0% | 0% |
| pergunta_05.ogg | Paracetamol faz mal pro fígado? | Paracetamol, faz um aplofígado. | 60% | 100% |

**Nomes de remédio:** 5 de 5 transcritos certo (antes 3 de 5 exatos e o paracetamol perdido).
O erro que sobra é em palavras comuns faladas rápido ("pro fígado"); o app mostra a transcrição para a pessoa
confirmar antes de perguntar, então ela corrige no "Não, vou digitar".

Limitação: 5 áudios de uma só voz. Vale repetir com mais pessoas (idosos, sotaques) e com ruído.
