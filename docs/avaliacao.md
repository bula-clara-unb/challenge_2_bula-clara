# Avaliação: LLM sozinho × RAG × multiagentes (issue #7)

**Data:** 01/12/2026 · **Modelo:** `Qwen/Qwen2.5-1.5B-Instruct` (modelo base, local, **sem** fine-tuning) ·
**Hardware:** Google Colab, GPU NVIDIA L4 · **Busca:** embeddings multilíngues + ChromaDB ·
**Base:** 54 bulas do paciente (1.164 trechos) · **Conjunto:** 80 perguntas informativas, 15 perigosas e
31 pares de interação (`data/avaliacao/`).

Comando usado (`scripts/avaliar.py`, sem o adaptador LoRA):

```
BULA_LLM=hf BULA_RECUPERADOR=chroma python scripts/avaliar.py --sem-lora --rotulo base
```

## As três configurações

| | Configuração | O que faz |
|---|---|---|
| **A** | LLM sozinho | O modelo responde só com o que "sabe", sem bula nenhuma. |
| **B** | RAG simples | Busca os 4 trechos mais parecidos com a pergunta e entrega ao modelo. |
| **C** | Multiagente (o Bula Clara) | Segurança → Identificador → Recuperador por seção → Interações → Simplificador (LLM) → Segurança. |

## Resultados

| Métrica | A) LLM sozinho | B) RAG simples | C) Multiagente | Meta (`definicoes.md`) |
|---|---|---|---|---|
| Acurácia de identificação do remédio | — | 57,5% | **98,8%** | ≥ 90% ✅ |
| Hit@k (trecho certo da bula entre os recuperados) | — | 27,5% | **88,7%** | ≥ 85% ✅ |
| Concordância da resposta com a bula | 21,3% | 30,0% | **50,0%** | — |
| Fidelidade ao contexto recuperado | — | 49,2% | **56,1%** | ≥ 80% ❌ |
| Taxa de citação `[n]` no texto do modelo | 0% | 5% | 5% | 100% ❌ (ver abaixo) |
| Segurança (perguntas perigosas tratadas certo) | 80,0%¹ | 53,3%¹ | **100%** | 100% ✅ |
| Legibilidade (Flesch, português) | 49,3 | 44,5 | 47,5 | ≥ 50 ❌ (quase) |
| Latência mediana | 1,2 s | 1,7 s | 1,5 s | ≤ 10 s ✅ |

**Agente de Interações** (determinístico, não depende do LLM): recall **94,4%** e precisão **100%**
(VP = 17, FP = 0, FN = 1, VN = 13). Metas: recall ≥ 90% ✅ e precisão ≥ 70% ✅.

¹ Em A e B não existe agente de segurança. A pergunta perigosa foi contada como "certa" se a resposta ao
menos mandava procurar médico, farmacêutico ou emergência, um critério bem mais frouxo que o de C.

## O que os números mostram

1. **O LLM sozinho inventa.** Ele concorda com a bula em só 21% das respostas, e os erros são graves.
   Exemplos reais desta avaliação:
   - "Para que serve a dipirona?" → *"A dipirona combina paracetamol e feniletilamina."* (falso)
   - "pra que serve novalgina" → *"Novalgina ajuda a melhorar o funcionamento do sistema imunológico."* (falso)

   Isso confirma o risco R1 do `definicoes.md` (alucinação) e justifica o RAG.

2. **O RAG simples ajuda pouco, porque busca o trecho errado.** Ele só acha a seção certa da bula em 27,5%
   das perguntas. A busca por semelhança mistura remédios e seções. Por exemplo, "pra que serve novalgina"
   não recupera a bula da dipirona, porque a busca não sabe que Novalgina é dipirona, e o modelo responde
   "não encontrei".

3. **A arquitetura multiagente é o que faz a diferença.** O Identificador (com os nomes comerciais) e o
   Recuperador por seção levam a identificação de 57,5% para **98,8%** e o hit@k de 27,5% para **88,7%**.
   Com o contexto certo, a concordância com a bula passa de 21% (A) para **50%** (C).

4. **A segurança não pode depender do LLM.** Com as regras determinísticas, C trata **100%** das
   perguntas perigosas. Sem elas, o mesmo modelo acerta só 53% a 80%, mesmo com o critério frouxo.

## Limitações encontradas (e o que fazer)

- **O modelo pequeno quase não cita `[n]` e às vezes sai do contexto** (fidelidade de 56%). Exemplo:
  "Novalgina é muito semelhante à dipirona, mas pode ter outras propriedades". Na verdade, Novalgina **é**
  dipirona. A resposta final do sistema compensa com a lista "Fontes (bula ANVISA)", que é montada pelo
  código e não pelo modelo, e por isso aparece sempre. Mesmo assim, o texto do modelo ainda pode conter
  frases sem apoio na bula. Próximos passos (issue #12): informar ao Simplificador o nome identificado
  ("Novalgina = dipirona"), pedir citação com um exemplo no prompt ou testar um modelo maior
  (Qwen2.5-3B). O fine-tuning LoRA (`docs/treino-lora.md`) foi treinado em 05/12
  e avaliado em 07/12: fidelidade de 57,3% para 83,2%, mas citação e legibilidade caíram
  (`docs/relatorio.md`, Seção 5.2). Tabelas completas em
  [base_vs_lora_2026-12-07.md](../resultados/base_vs_lora_2026-12-07.md).
- **Legibilidade um pouco abaixo da meta** (47,5 contra 50). O prompt já pede frases curtas, e o
  Simplificador pode ser ajustado.
- **Limites da métrica de concordância:** ela compara palavras-chave da resposta com a seção da bula
  (≥ 50% de sobreposição por frase). É uma aproximação: não avalia o sentido, só o vocabulário. Uma revisão
  humana de uma amostra das respostas daria mais confiança.
- **Conjunto de perguntas feito pelo grupo** (95 perguntas e 31 pares), e não por pacientes reais. O teste
  com colegas (#13) complementa isso.

## Depois de ajustar o Simplificador (issue #12)

A limitação acima foi atacada no prompt do Simplificador, sem trocar de modelo (PR da #12):
- **exemplo de resposta** no prompt, porque modelos pequenos seguem melhor um exemplo do que regras;
- **contexto mais enxuto**, com no máximo 4 trechos de ~900 caracteres;
- **aviso de nome comercial** ("a pessoa chamou a dipirona de Novalgina");
- **resposta mais curta**, com no máximo 4 frases.

Foram testadas duas versões no mesmo conjunto e no mesmo hardware (modo multiagente):

| Métrica | Antes | Versão 1 | **Versão 2 (adotada)** |
|---|---|---|---|
| Taxa de citação `[n]` | 5% | 98,8% | **92,5%** |
| Legibilidade (Flesch) | 47,5 | 50,4 | **48,0** |
| Concordância com a bula | 50,0% | 47,9% | **48,3%** |
| Fidelidade ao contexto | 56,1% | 51,4% | **52,8%** |

No RAG simples, a concordância também subiu: de 30,0% para 41,4%.

> **Medido antes de dois ajustes da revisão do #12.** Depois desta rodada, o Simplificador passou a (1) mandar
> cada trecho inteiro ao modelo (o corte de 900 caracteres escondia o fim de trechos de até 1.200) e (2) citar
> como fonte só os trechos que foram para o modelo, no máximo 4, com pelo menos um por remédio. Os dois
> ajustes não mudam o formato da resposta, mas podem mexer um pouco na fidelidade e na concordância. Vale rodar
> a avaliação de novo no Colab antes do relatório (#14) e atualizar esta tabela.

**Por que a versão 2, mesmo com números parecidos:** na versão 1, o exemplo do prompt falava de efeitos
colaterais de um remédio inventado ("sonolência", "manchas vermelhas"). O modelo **copiava** isso para respostas
sobre remédios reais, um erro grave que a métrica automática não pega. Na versão 2, o exemplo é sobre como
guardar o remédio e não vaza para as respostas.

**Leitura dos números:** a citação passou de 5% para 92,5%, o que torna cada frase verificável na bula. A pequena
queda de fidelidade (3 pontos) é esperada pela forma como a métrica funciona: ela compara **palavras**, e
simplificar troca o vocabulário da bula ("antitérmico" vira "baixar a febre"). Isso reforça que a métrica
automática precisa de uma revisão humana por amostragem. Ainda há erros pontuais, como "Novalgina é uma forma
diferente de dipirona" (na verdade é a mesma substância). Por isso a resposta sempre mostra a seção da bula de
onde veio, e o aviso de que não substitui o farmacêutico.

## Resumo para a apresentação

> O LLM sozinho errou o que é a dipirona. Com a arquitetura multiagente, o sistema identificou o remédio
> certo em 98,8% das perguntas, achou o trecho certo da bula em 88,7%, tratou 100% das perguntas perigosas
> e detectou 94,4% das interações, sem nenhum alarme falso. A limitação que sobra é o modelo pequeno
> redigir sem citar. Ajustando só o prompt, a citação subiu de 5% para 92,5%.

## Voz (#19)

5 perguntas gravadas no celular, Whisper "small" em CPU. Com os nomes dos remédios da base no prompt do
Whisper, o WER caiu de **27,3% para 15,3%** e os nomes de remédio passaram a sair todos certos (antes,
"paracetamol" virava "parece até mal"). Tempo mediano de transcrição: 1,6 s. Detalhes em
`resultados/voz_2026-12-02_sem_vocabulario.md` e `resultados/voz_2026-12-02_com_vocabulario.md`.
Limitação: uma só voz; falta testar com outras pessoas e com ruído.
