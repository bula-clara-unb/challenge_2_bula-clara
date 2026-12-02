# Avaliação da voz (#19) — linha de base, sem vocabulário de remédios

Whisper "small", CPU (Colab), prompt só com "Pergunta sobre remédio e bula.".

**5 áudios** · WER médio: **27.3%** · frases perfeitas: 2/5 · tempo mediano de transcrição: 1.3 s

| Áudio | Duração | Texto lido | Transcrição | WER | Identificador acha |
|---|---|---|---|---|---|
| pergunta_01.ogg | 3.0 s | Para que serve a losartana? | Para que serve a alozartana? | 20% | losartana (0,84, pede confirmação) |
| pergunta_02.ogg | 3.9 s | Posso tomar ibuprofeno com varfarina? | Posso tomar ibuprofeno com varfarina. | 0% | ibuprofeno, varfarina |
| pergunta_03.ogg | 2.7 s | Quais os efeitos colaterais da dipirona? | Quais os Efeitos Quaterais da Dipirona? | 17% | dipirona |
| pergunta_04.ogg | 4.8 s | Como devo guardar a insulina? | Como devo guardar a insulina? | 0% | — (insulina não está na base) |
| pergunta_05.ogg | 2.8 s | Paracetamol faz mal pro fígado? | Parece até mal, faz um aplofígado? | 100% | — (remédio perdido) |

Leitura: o erro se concentra nos nomes de remédio. Mesmo com WER de 20%, o Identificador recupera "losartana"
pela semelhança; o caso grave é o paracetamol, que some. Por isso o prompt do Whisper passou a levar os nomes
da base (`prompt_inicial()` em `bula_clara/multimodal/voz.py`).
