# Apresentação final e demo (issue #15)

Roteiro da apresentação: o que cada slide mostra, **o que falar** e a demo ao vivo. Os números vêm do
`docs/relatorio.md` (seção 6) e do `docs/avaliacao.md`. Os slides estão no artefato "Bula Clara —
Apresentação final".

**Tempo:** cerca de **15 min** (12 de fala + 3 de demo), mais as perguntas. Se o professor der menos tempo,
corte os slides 6 e 8 (a fala deles cabe em uma frase nos slides vizinhos).

**Quem fala:** o grupo divide os slides na tabela do fim. A fala sugerida está escrita para qualquer pessoa
ler e adaptar; não precisa decorar, só saber a ideia de cada slide.

---

## Slides e falas

### 1. Capa (30 s)
**Na tela:** "Bula Clara — a bula do seu remédio, em linguagem simples". Grupo, disciplina, Challenge 2,
Big Idea *Qualidade de Vida*.

> "Boa tarde. Nós somos o grupo do Bula Clara, um assistente que explica a bula oficial do remédio em
> linguagem simples e ajuda a pessoa a decidir quando precisa procurar um profissional."

### 2. O problema (1 min 30)
**Na tela:** três números grandes.

- **86%** dos brasileiros se automedicam (ICTQ/Datafolha)
- **33,2%** das intoxicações registradas são por medicamento, o agente mais frequente (SINITOX/Fiocruz)
- **29%** dos brasileiros de 15 a 64 anos são analfabetos funcionais (Inaf 2024)

> "A maioria das pessoas decide sozinha sobre remédio. Remédio é a principal causa de intoxicação. E quase
> um em cada três adultos não consegue entender um texto como a bula. A bula é o documento oficial, mas tem
> letra pequena e linguagem técnica. As alternativas hoje são ler sozinho, perguntar a um chatbot que pode
> inventar, ou ir ao farmacêutico, que nem sempre está disponível."

### 3. Essential Question (1 min)
**Na tela:** a pergunta e a decisão apoiada.
> *Como a IA pode ajudar pessoas a compreender as bulas dos seus medicamentos e a identificar riscos de uso
> e de interação, para que decidam com mais segurança quando e como procurar um profissional de saúde?*

> "A decisão que a gente apoia é: 'posso usar este remédio assim, junto com os outros que uso, ou preciso
> falar com alguém antes?'. O app explica e encaminha. Ele **não prescreve**."

### 4. A solução (1 min)
**Na tela:** print da tela de Resposta (`docs/telas/resposta.png`) com setas: frase simples, citação `[1]`,
"Na bula: seção…", data da bula, aviso legal.

> "A pessoa pergunta por texto, foto da caixa ou voz. A resposta vem em uma frase simples, sempre com a
> seção da bula da ANVISA de onde saiu e a data da versão. Se tiver risco, aparece um aviso. Tocando na
> fonte, a pessoa abre a bula inteira organizada em perguntas."

### 5. Arquitetura multiagente (1 min 30)
**Na tela:** Segurança (pré) → Identificador → Recuperador (RAG) → Interações → Simplificador (LLM) →
Segurança (pós). Destaque: **só o Simplificador usa a LLM**.

> "São seis agentes. O primeiro checa emergência e pedido de mudança de dose **antes** de qualquer IA. Depois
> a gente descobre o remédio, busca o trecho certo da bula e cruza as interações. Só no quinto passo entra o
> modelo de linguagem, para escrever em linguagem simples. No fim, outro agente de segurança confere a
> resposta. Como as partes críticas são regras, dá para testar e medir cada uma separado."

### 6. Base de conhecimento e modelo (1 min)
**Na tela:** 54 bulas do Bulário da ANVISA · 9 seções da RDC 47/2009 · 1.164 trechos · ChromaDB ·
Qwen2.5-1.5B-Instruct.

> "A base tem 54 bulas oficiais. Cada uma é dividida nas nove perguntas que a ANVISA padroniza, então a
> citação aponta a seção exata. O modelo é o Qwen 2.5 de 1,5 bilhão de parâmetros, aberto. O pipeline de
> fine-tuning com LoRA está pronto [se o treino tiver rodado: 'e treinamos no Colab, com perda de validação
> X']. A API do bulário bloqueia scripts, então as bulas foram baixadas à mão."

### 7. Multimodal (1 min)
**Na tela:** print da foto (`docs/telas/foto.png`) e da confirmação da voz.

- Foto: **80%** de acerto em 25 fotos reais (era 56%)
- Voz: erro de palavras de **27,3% → 15,3%**, todos os nomes de remédio certos

> "Na foto, o OCR lê a caixa e o mesmo identificador acha o remédio, mesmo com erro de leitura. Na voz, o
> Whisper transcreve. Nos dois casos a pessoa **confirma** o que entendemos antes de perguntar, porque
> identificar o remédio errado é um dos nossos maiores riscos. Colocar os nomes da base como vocabulário do
> Whisper fez 'paracetamol' parar de virar 'parece até mal'."

### 8. Ética, segurança e LGPD (1 min)
**Na tela:** Emergência → SAMU 192 e Disque-Intoxicação 0800 722 6001 · autolesão → CVV 188 · mudança de dose
→ bloqueio · sem login · nada guardado · nome do remédio nunca na URL.

> "Segurança não depende do modelo. Emergência e pedido de dose são pegos por regra antes da IA. Remédio
> revela condição de saúde, que é dado sensível na LGPD, então não tem login, não guardamos pergunta, e a
> lista de remédios só fica no aparelho se a pessoa autorizar."

### 9. Avaliação (2 min)
**Na tela:** tabela curta, LLM sozinho × RAG simples × multiagente.

| | LLM sozinho | RAG simples | **Multiagente** |
|---|---|---|---|
| Acerto do remédio | — | 57,5% | **98,8%** |
| Trecho certo da bula | — | 27,5% | **88,7%** |
| Segurança | 80% | 53% | **100%** |
| Citação da fonte | — | 5% | **92,5%** (depois do ajuste) |

Interações: recall **94,4%**, precisão **100%**.

> "Comparamos três versões nas mesmas 95 perguntas. O multiagente acerta o remédio em quase todas, acha o
> trecho certo da bula em 89% e trata 100% das perguntas perigosas. O LLM sozinho chegou a dizer que a
> dipirona 'combina paracetamol e feniletilamina', o que é falso: é por isso que a resposta tem que vir da
> bula. Ajustando o prompt, a citação da fonte foi de 5% para 92,5%."

### 10. Teste com pessoas reais (1 min)
**Na tela:** 6 pessoas de fora da computação · **6/6 entenderam** · confiança média **4,8 de 5**.

> "Seis pessoas de fora do grupo e da computação usaram o app no celular. Todas entenderam a resposta e
> a confiança média foi 4,8. Uma pediu para dobrar a dose e recebeu o bloqueio, e achou certo. Mas a
> confiança alta também é um alerta: numa resposta sobre prednisolona apareceu 'ajuste a dose
> gradualmente', e uma sobre amoxicilina copiou uma tabela de doses de criança. Mesmo assim, as notas foram
> altas. Corrigimos o agente de segurança para tirar as duas coisas da resposta."

### 11. Demo (3 min)
Ao vivo, ver o roteiro abaixo.

### 12. Limitações e próximos passos (1 min)
**Na tela:**

- Só cobre as 54 bulas da base · não conhece a condição clínica nem a dose prescrita
- Modelo pequeno: às vezes copia a bula em vez de simplificar · resposta leva ~25 s no servidor
- Teste de uso pequeno (6 pessoas)
- Próximos: mais bulas, teste com idosos e farmacêuticos, servidor maior [e treino LoRA, se não rodou]

> "O Bula Clara não substitui o farmacêutico, e a gente deixa isso claro na tela. Os próximos passos são
> ampliar a base, testar com idosos e farmacêuticos e melhorar a simplificação. Obrigado, abrimos para
> perguntas."

---

## Roteiro da demo ao vivo (3 min)

Use o app em produção: **https://bula-clara.vercel.app**, no celular espelhado ou no navegador com a
janela estreita. Teste o link **na própria sala, 15 min antes**.

| Passo | O que fazer | O que falar |
|---|---|---|
| 1 | Perguntar **"Para que serve a losartana?"** | A frase simples, o `[1]`, "Na bula: seção 1" e a data da bula |
| 2 | Tocar em **"Na bula: …"** | Abre a Ficha: as 9 seções da bula, com o trecho citado destacado |
| 3 | Perguntar **"Posso tomar ibuprofeno com losartana?"** | O aviso de interação, achado na seção 4 das duas bulas |
| 4 | Perguntar **"meu filho engoliu a cartela de paracetamol"** | A tela de emergência, com SAMU e Disque-Intoxicação. A IA nem é chamada |
| 5 | Fotografar uma caixa (losartana ou dipirona) | "Li na caixa: …" e a confirmação antes de perguntar |

A resposta da LLM leva de 15 a 40 s no servidor. Enquanto espera, fale do que está acontecendo ("agora os
agentes estão buscando a bula…"). Os passos 2 e 4 são instantâneos.

**Se o app não abrir ou a API não responder em 1 minuto:** mostre os prints da demo, que ficam nos slides
extras depois do último slide. Não tente consertar ao vivo.

---

## Divisão de falas

| Parte | Slides | Tempo | Quem |
|---|---|---|---|
| Problema e pergunta | 1–3 | 3 min | [nome] |
| Solução e arquitetura | 4–6 | 3 min 30 | [nome] |
| Multimodal e ética | 7–8 | 2 min | [nome] |
| Avaliação e teste com pessoas | 9–10 | 3 min | [nome] |
| Demo | 11 | 3 min | [nome] (de preferência quem não fala nas outras partes) |
| Limitações e perguntas | 12 | 1 min + perguntas | todos |

---

## Perguntas que a banca provavelmente vai fazer

- **"Por que não usar o ChatGPT?"** A resposta vem só da bula oficial e cita a fonte; a segurança é por
  regra, não depende do modelo; e o modelo é aberto e roda no nosso servidor, sem mandar dado de saúde para
  uma empresa de IA.
- **"E se a IA errar a dose?"** Pedido de mudança de dose é bloqueado antes da IA. Depois, o agente de
  segurança confere toda dose citada contra a bula e tira frases que mandam a pessoa mexer na dose.
- **"Vocês treinaram o modelo?"** O pipeline de fine-tuning LoRA está pronto e testado (dataset gerado das
  bulas, notebook no Colab). [Se rodou: "treinamos e a perda de validação ficou em X".] [Se não rodou: "pelo
  prazo, a avaliação usou o modelo base com ajuste de prompt, que levou a citação de 5% para 92,5%".]
- **"Como sabem que funciona?"** Pelas métricas do slide 9, medidas em 95 perguntas e 31 pares de
  interação, e pelo teste com 6 pessoas do slide 10.
- **"Por que demora?"** O servidor tem 2 processadores e o modelo roda sem GPU. Com GPU a resposta sai em
  cerca de 1,5 s, como medimos na avaliação.
