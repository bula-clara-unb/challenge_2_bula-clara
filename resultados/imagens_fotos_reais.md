# Avaliação do Leitor de Imagem com fotos reais (#18)

25 fotos de celular de 20 caixas de remédio da casa dos integrantes (3 delas são remédios **fora da base**,
com o nome `nenhum`: o certo é não identificar nada). OCR: Tesseract (português). As fotos não estão no repositório,
porque mostram remédios de uso pessoal (`docs/etica.md`).

| Versão do leitor | Acurácia |
|---|---|
| Antes (#17): imagem normal e invertida, primeiro nome encontrado | 56,0% (14/25) |
| **Depois:** + versões binarizadas, + nome em **destaque** (maior letra) ganha, + caixa girada, + 3 nomes comerciais | **80,0% (20/25)** |

Erros que restam: EXPEC (o OCR leu "XPEG" na letra estilizada), Neopiridin (foto escura) e Tylenol **Sinus**, que foi
identificado como Tylenol porque o OCR não lê o "SINUS" verde em itálico. Em todos os casos a tela pede confirmação
("É esse o remédio?"), então a pessoa corrige antes de perguntar (#24).

## Resultado foto a foto (versão nova)


**Acurácia de identificação:** 80.0% (20/25) · **tempo mediano:** 1.32 s

| Foto | Esperado | Previsto | OK | Conf. OCR | Texto lido (início) |
|---|---|---|---|---|---|
| atomoxetina_01.jpg | atomoxetina | atomoxetina | ✅ | 0.84 | e Atentah cloridrato de atomoxetina CAPSULA DURA USO ORAL EE |
| belspan_01.jpg | belspan | belspan | ✅ | 0.86 | I | HE a | COMPOSTO butilbrometo de escopolamina 10 mg dipir |
| bilastina_01.jpg | bilastina | bilastina | ✅ | 0.74 | a a o dem | Biosin | astina «a .s Comprimidos Pa aa Uso Oral |
| doxiciclina_01.jpg | doxiciclina | doxiciclina | ✅ | 0.89 | — SANDOZ Division A Novartis doxiciclina Medicamento genéric |
| expec_01.jpg | expec | — | ❌ | 0.68 | qd e. XPEG ENVELOPE “Sm AO DIA VEZ Contéfh 10 envelopes com  |
| expec_02.jpg | expec | — | ❌ | 0.68 | qd e. XPEG ENVELOPE “Sm AO DIA VEZ Contéfh 10 envelopes com  |
| ibuprofeno_01.jpg | ibuprofeno | ibuprofeno | ✅ | 0.63 | É aa so = Re] | [| IBUVIX da Dor. Alívio ) ebre e y de / Ee  |
| litio_01.jpg | litio | litio | ✅ | 0.8 | a fe | BBeurofarma Carbolitiumº carbonato de lítio Contém: 6 |
| nenhum_01.jpg | — | — | ✅ | 0.81 | ma “MNORIPUR ferripolimaltose 100 mg A | Uso Oral Comprimido |
| nenhum_02.jpg | — | — | ✅ | 0.72 | a ss”. wo FE; ronil co. dt 44 SUPLEMENTO DE FERRO ELEMENTAR  |
| nenhum_03.jpg | — | — | ✅ | 0.87 | CIMED levofloxacino 500 mg Comprimido revestido | Uso ora US |
| neopiridin_01.jpg | neopiridin | — | ❌ | 0.76 | a | química ess |] SPRAY MENTA je) RÁPIDA ve TES AGE como an |
| neosoro_01.jpg | neosoro | neosoro | ✅ | 0.77 | EVA com ne química NEOSORO a cloridrato de nafazolina 0 É US |
| neosoro_02.jpg | neosoro | neosoro | ✅ | 0.73 | VASVAAS opnaquo Neo quimica NEOSORO cloridrato de nafazolina |
| nimesulida_01.jpg | nimesulida | nimesulida | ✅ | 0.75 | elide” nimesu ida 100 mg ido uso ADU LTO E ICO ACIMA DE 12 A |
| ondansetrona_01.jpg | ondansetrona | ondansetrona | ✅ | 0.87 | biolab GENÉRICOS is «dl de ] ondansetrona = SABOR MORANGO Co |
| percof_01.jpg | percof | percof | ✅ | 0.84 | o levodropropizina 6 mg/mL ) Sabor framboesa Contém: 1 frasc |
| perfenol_01.jpg | perfenol | perfenol | ✅ | 0.77 | | DERFENOL etamol 400 mg eato de clorfeniramina 4 mg idrato  |
| perfenol_02.jpg | perfenol | perfenol | ✅ | 0.77 | | DERFENOL etamol 400 mg eato de clorfeniramina 4 mg idrato  |
| prednisolona_01.jpg | prednisolona | prednisolona | ✅ | 0.85 | WE euojosiupaid Biosintética | lona predniso sa Ma E A UTILI |
| prednisolona_02.jpg | prednisolona | prednisolona | ✅ | 0.83 | euojosiupaid Biosimtetiea prednisolona E BULA AO LADO P/ UTI |
| quetiapina_01.jpg | quetiapina | quetiapina | ✅ | 0.84 | mina hemifumarato de quetiapina [25 mo | revestido USO ORAL  |
| toragesic_01.jpg | toragesic | toragesic | ✅ | 0.75 | AM, Toragesic' t fi ometamol ce | Comprimido sublingual USO  |
| tylenol_sinus_01.jpg | tylenol sinus | tylenol | ❌ | 0.8 | Ri FEBRE « e CONGESTÃO NASAL IMENOL 500mg cloridrato de pseu |
| tylenol_sinus_02.jpg | tylenol sinus | tylenol | ❌ | 0.8 | Ri FEBRE « e CONGESTÃO NASAL IMENOL 500mg cloridrato de pseu |