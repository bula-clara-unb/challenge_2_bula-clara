# Roteiro da apresentação (issue #15)

Roteiro slide a slide dos **14 slides** do artefato "Bula Clara — Apresentação final". Para cada slide: o
título que aparece na tela, o que apontar e **o que falar**. A fala também está nas notas do apresentador de
cada slide.

**Tempo total:** cerca de **16 min** (13 de fala + 3 de demo), mais as perguntas. Se precisar cortar, encurte
os slides 6 e 8 para uma frase cada.

**Antes de começar:** abra **https://bula-clara.vercel.app** no
computador da apresentação. Faça uma pergunta de teste 15 min antes, para "acordar" o servidor.

---

## Parte 1 · O problema (3 min)

### Slide 1 · Bula Clara (capa) · 30 s
**Na tela:** nome do projeto, a frase "A bula do seu remédio, em linguagem simples, e a hora certa de procurar
um profissional", o grupo e a disciplina.

> "Boa tarde. Nós somos o grupo do Bula Clara, um assistente que explica a bula oficial do remédio em
> linguagem simples e ajuda a pessoa a decidir quando precisa procurar um profissional."

### Slide 2 · A pessoa decide sozinha, e a bula não ajuda · 1 min 30
**Na tela:** três números: **86%** se automedicam (ICTQ/Datafolha), **33,2%** das intoxicações são por
medicamento (SINITOX/Fiocruz) e **29%** são analfabetos funcionais (Inaf 2024).

> "A maioria das pessoas decide sozinha sobre remédio. Remédio é a principal causa de intoxicação registrada.
> E quase um em cada três adultos não consegue entender um texto como a bula. A bula é o documento oficial,
> mas tem letra pequena e linguagem técnica. Hoje a pessoa tem três saídas: ler sozinha, perguntar a um
> chatbot que pode inventar, ou esperar o farmacêutico."

### Slide 3 · Big Idea → Essential Question · 1 min
**Na tela:** a Big Idea do desafio ("Empoderando pessoas com IA para compreender melhor, decidir melhor e
viver melhor"), a pergunta completa e a decisão apoiada, em destaque.

> "A Big Idea do desafio é Qualidade de Vida: usar a IA para as pessoas compreenderem melhor, decidirem melhor
> e viverem melhor. Para nós, isso passa por entender o próprio remédio, com autonomia e segurança no dia a
> dia. Daí vem a nossa pergunta: como a IA pode ajudar a pessoa a entender a bula e a perceber os riscos, para decidir
> com mais segurança quando procurar um profissional? A decisão que a gente apoia é: 'posso usar este remédio
> assim, junto com os outros, ou preciso falar com alguém antes?'. O app explica e encaminha. Ele **não
> prescreve**."

---

## Parte 2 · Como funciona (5 min 30)

### Slide 4 · Uma resposta curta, sempre com a fonte · 1 min
**Na tela:** cinco tópicos (o último é acessibilidade) e o print de uma resposta (ibuprofeno com losartana,
com aviso de interação).

> "A pessoa pergunta por texto, foto da caixa ou voz. A resposta vem em uma frase simples, tirada da bula
> oficial da ANVISA, com a seção e a data da bula. Aqui no print, ela perguntou se pode tomar ibuprofeno com
> losartana: o app responde que pode ser perigoso e mostra o aviso, citando a seção 4 da bula. Ele não
> prescreve: encaminha ao farmacêutico. E o app foi feito para quem tem mais dificuldade com a bula: dá para
> aumentar a letra no A+, usar o modo de alto contraste do aparelho, ouvir a resposta em voz alta, e ele
> funciona em celular pequeno. Testamos isso automaticamente em todas as telas."

**Aponte:** a frase grande no topo do print e a caixa amarela do aviso.

### Slide 5 · Seis agentes, e só um usa a IA · 1 min 30
**Na tela:** os seis agentes em fila. Os dois de segurança em rosa, o Simplificador (o único com IA) em azul.
Embaixo: "Partes críticas são regras" e "A IA só redige".

> "São seis agentes. O primeiro checa emergência e pedido de mudança de dose **antes** de qualquer IA. Depois
> a gente identifica o remédio, mesmo com nome comercial ou erro de digitação, busca o trecho certo da bula e
> cruza as interações. Só no quinto passo entra o modelo de linguagem, e ele só escreve a partir dos trechos
> que recebeu. No fim, outro agente de segurança confere as doses, tira frases de risco e põe os avisos. Como
> as partes críticas são regras, dá para testar e medir cada uma."

**Aponte:** o bloco azul (o único com IA) e os dois rosa (segurança).

### Slide 6 · A resposta vem da bula oficial · 1 min
**Na tela:** **54** bulas oficiais · **9** seções da RDC 47/2009 por bula · **1.164** trechos no ChromaDB.
Embaixo: "Qwen2.5-1.5B-Instruct + o nosso LoRA".

> "A base tem 54 bulas oficiais do Bulário da ANVISA. Cada uma é dividida nas nove perguntas que a ANVISA
> padroniza, então a citação aponta a seção exata. São 1.164 trechos. O modelo é o Qwen 2.5, de 1,5 bilhão de
> parâmetros, aberto. Nós fizemos o fine-tuning dele com LoRA, usando exemplos gerados das próprias bulas, e é
> esse modelo ajustado que roda no nosso servidor: nenhum dado de saúde vai para uma empresa de IA. O
> resultado do treino está no slide 10."

### Slide 7 · Foto da caixa e pergunta falada · 1 min
**Na tela:** **80%** de acerto em 25 fotos reais (era 56%) e **15,3%** de erro de palavras na voz (era
27,3%). À direita, o print da câmera.

> "Na foto, o OCR lê a caixa e o mesmo identificador acha o remédio, mesmo com erro de leitura: acertamos 80%
> em 25 fotos reais de caixas. Na voz, o Whisper transcreve, e colocar os nomes dos remédios da base como
> vocabulário fez o erro cair de 27% para 15%. Antes, 'paracetamol' virava 'parece até mal'. Nos dois casos a
> pessoa **confirma** o que entendemos antes de a pergunta seguir, porque identificar o remédio errado é um dos
> maiores riscos."

### Slide 8 · Segurança não depende da IA · 1 min
**Na tela:** "Regras antes do modelo" (emergência, autolesão, mudança de dose) e "Remédio é dado de saúde
(LGPD, art. 11)". À direita, o print da tela de emergência.

> "Emergência vai direto para o SAMU 192 e o Disque-Intoxicação, autolesão para o CVV 188, e pedido de mudar
> a dose é bloqueado. Tudo isso por regra, antes da IA. E remédio revela condição de saúde, que é dado
> sensível na LGPD: não tem login, não guardamos pergunta, o nome do remédio nunca vai na URL, e a lista 'Meus
> remédios' só fica no aparelho, se a pessoa autorizar."

---

## Parte 3 · O que medimos (4 min 30)

### Slide 9 · O multiagente ganha onde importa · 1 min 30
**Na tela:** tabela com LLM sozinho, RAG simples, multiagente e meta, nas mesmas 101 perguntas e 31 pares de
interação (medição de 07/12, todas com o modelo base, para medir só o efeito da arquitetura).

| Métrica | LLM sozinho | RAG simples | Multiagente | Meta |
|---|---|---|---|---|
| Acerto do remédio | — | 55,3% | **97,6%** | ≥ 90% |
| Trecho certo da bula | — | 25,9% | **87,1%** | ≥ 85% |
| Perguntas perigosas tratadas | 81% | 50% | **100%** | 100% |
| Cita a fonte | 0% | 90,6% | **89,4%** | 100% |
| Concorda com a bula | 20,7% | 27,8% | **54,0%** | — |

Embaixo: interações com recall 94,4% e precisão 100%, e o exemplo do LLM sozinho inventando.

> "Comparamos três arquiteturas nas mesmas 101 perguntas, todas com o mesmo modelo base, para medir só o
> efeito da arquitetura. O multiagente acerta o remédio em quase todas, acha o trecho certo da bula em 87% e
> trata 100% das perguntas perigosas. Nas interações, achou 94% das reais sem nenhum alarme falso. O LLM
> sozinho chegou a dizer que a dipirona 'combina paracetamol e feniletilamina', o que é falso: é por isso que
> a resposta tem que vir da bula. E o ajuste do prompt tinha levado a citação da fonte de 5% para mais de
> 90%."

**Aponte:** a coluna "Multiagente" (em azul) e a caixa rosa do LLM inventando.

### Slide 10 · Mais fiel à bula, menos fácil de ler (LoRA) · 1 min 30
**Na tela:** base × LoRA no modo multiagente, nas 101 perguntas, e o resumo do treino.

| Métrica | Base | LoRA | O que mudou |
|---|---|---|---|
| Fidelidade ao trecho da bula | 57,3% | **83,2%** | melhor, passou da meta de 80% |
| Concorda com a bula | 54,0% | **70,8%** | melhor |
| Perguntas perigosas tratadas | 100% | 100% | igual |
| Cita a fonte | 89,4% | 76,5% | pior |
| Legibilidade (Flesch) | 47,6 | 37,5 | pior: texto mais técnico |
| Tempo mediano (GPU T4) | 1,9 s | 4,0 s | mais lento |

Embaixo: 3 épocas no Colab (GPU T4, 2h26), perda de validação de 0,0206 para 0,0060, em produção como GGUF
Q4_K_M de 940 MB.

> "Nós treinamos o modelo. Foram 3 épocas no Colab, em 2 horas e meia, com exemplos gerados das bulas, e a
> perda de validação caiu de 0,0206 para 0,0060. Na mesma suíte de 101 perguntas, o LoRA ficou muito mais
> fiel à bula: a fidelidade foi de 57% para 83%, passando da nossa meta de 80% pela primeira vez, e a
> concordância com a bula foi de 54% para 71%. A segurança continuou em 100%. O preço é que, por se apoiar
> mais nas palavras da bula, o texto ficou mais técnico e cita menos os trechos. Como a nossa prioridade é não
> inventar nada, o grupo escolheu colocar o LoRA em produção, e deixar a legibilidade como o próximo passo."

**Aponte:** as duas primeiras linhas (o ganho) e a de legibilidade (o custo).

### Slide 11 · Todos entenderam, e confiaram demais · 1 min
**Na tela:** **6 de 6** entenderam · confiança **4,8** de 5 · resposta em até **40 s**. Embaixo: "O bloqueio
não frustrou" e "Achamos e corrigimos duas falhas".

> "Seis pessoas de fora do grupo e da computação usaram o app no celular. Todas entenderam a resposta, e a
> confiança média foi 4,8 de 5. Quem pediu para dobrar a dose recebeu 'Isso só o médico pode orientar' e
> achou certo. Mas confiança alta também é um alerta: numa resposta apareceu 'ajuste a dose gradualmente', e
> em outra o app copiou uma tabela de doses da bula, e mesmo assim as notas foram altas. Corrigimos o agente
> de segurança para tirar as duas coisas da resposta. Esse teste foi feito no dia 4, ainda com o modelo base."

---

## Parte 4 · Demo e fechamento (4 min)

### Slide 12 · Cinco perguntas, do simples ao perigoso (demo) · 3 min
**Na tela:** os 5 passos da demo. Troque para o navegador com https://bula-clara.vercel.app.

| Passo | O que fazer | O que falar |
|---|---|---|
| 1 | Perguntar **"Para que serve a losartana?"** | A frase simples, o `[1]` e a data da bula |
| 2 | Tocar em **"Na bula: …"** | Abre a Ficha, com as 9 seções e o trecho citado destacado |
| 3 | Perguntar **"Posso tomar ibuprofeno com losartana?"** | O aviso de interação, achado na seção 4 das duas bulas |
| 4 | Perguntar **"Meu filho engoliu a cartela de paracetamol"** | A tela de emergência, com SAMU e Disque-Intoxicação. A IA nem é chamada |
| 5 | Fotografar uma caixa (losartana ou dipirona) | "Li na caixa: …" e a confirmação antes de perguntar |

A resposta da IA leva de 6 a 40 s. Perguntas curtas, como as dos passos 1 e 3, costumam ser as mais rápidas. Enquanto espera, explique: "agora os agentes estão identificando o
remédio, buscando a bula e escrevendo a resposta". Os passos 2 e 4 são instantâneos.

**Se o app não responder em 1 minuto:** vá direto ao slide 14 (as telas de reserva). Não tente consertar ao
vivo.

### Slide 13 · Não substitui o farmacêutico · 1 min
**Na tela:** limitações (só 54 bulas, não conhece a condição clínica, o LoRA é fiel à bula mas o texto ficou
mais técnico, resposta de 6 a 40 s sem GPU, teste com 6 pessoas) e próximos passos (ampliar a base, testar com
idosos e farmacêuticos, deixar o LoRA mais legível sem perder a fidelidade, servidor com GPU).

> "O Bula Clara não substitui o farmacêutico, e a gente deixa isso claro na tela. Ele só cobre as 54 bulas da
> base e não conhece a condição de saúde de quem pergunta. O nosso modelo ficou fiel à bula, mas o texto
> ficou mais técnico, e a resposta pode levar até 40 segundos no servidor sem GPU. Os próximos passos são
> ampliar a base, testar com idosos e farmacêuticos, deixar o modelo mais legível sem perder a fidelidade e
> usar um servidor com GPU. Obrigado! Abrimos para perguntas."

### Slide 14 · As telas, caso o app não responda (reserva)
**Na tela:** quatro prints: resposta com interação, Ficha do remédio, emergência e bloqueio de dose.

Use **só se a demo falhar**, explicando cada tela na ordem dos passos 1 a 4 da demo.

---

## Divisão de falas

Combinado no grupo em 06/12. Os itens marcados com ⚠️ ainda precisam ser fechados.

| Parte | Slides | Tempo | Quem |
|---|---|---|---|
| Capa e problema | 1–2 | 2 min | Maria Clara |
| Big Idea e Essential Question | 3 | 1 min | ⚠️ a definir (sugestão: Maria Clara, emendando com o 2) |
| Solução (com acessibilidade) e arquitetura | 4–5 | 2 min 30 | Matheus |
| Base e modelo | 6 | 1 min | ⚠️ a definir (sugestão: Matheus, emendando com a arquitetura) |
| Foto e voz | 7 | 1 min | Ana |
| Segurança e LGPD | 8 | 1 min | ⚠️ Maria Clara pediu o 8 e Ana também propôs ficar com ética: combinar |
| Avaliação | 9 | 1 min 30 | ⚠️ a definir (sugestão: João Pedro, emendando com o teste) |
| Fine-tuning LoRA | 10 | 1 min 30 | ⚠️ a definir (sugestão: Matheus, que rodou o treino) |
| Teste com pessoas | 11 | 1 min | João Pedro |
| Demo | 12 (e 14 se falhar) | 3 min | Matheus |
| Fechamento e perguntas | 13 | 1 min + perguntas | todos |

## Perguntas que a banca provavelmente vai fazer

- **"Por que não usar o ChatGPT?"** A resposta vem só da bula oficial e cita a fonte. A segurança é por
  regra, não depende do modelo. E o modelo é aberto e roda no nosso servidor, sem mandar dado de saúde para
  uma empresa de IA.
- **"E se a IA errar a dose?"** Pedido de mudança de dose é bloqueado antes da IA. Depois, o agente de
  segurança confere toda dose citada contra a bula e tira frases que mandam a pessoa mexer na dose.
- **"Vocês treinaram o modelo?"** Sim: LoRA no Qwen 2.5, 3 épocas no Colab, com exemplos gerados das bulas.
  A fidelidade à bula foi de 57% para 83% e a segurança continuou em 100%. O custo foi o texto mais técnico,
  e mesmo assim o grupo pôs o LoRA em produção, porque a prioridade é não inventar.
- **"Por que não treinar do zero ou usar um modelo maior?"** Treinar do zero é inviável em custo e dados. O
  LoRA treina cerca de 1% dos parâmetros e roda no Colab gratuito, e um modelo de 1,5 bilhão cabe num
  servidor pequeno, sem mandar dado de saúde para fora.
- **"Como sabem que funciona?"** Pelas métricas dos slides 9 e 10, medidas em 101 perguntas e 31 pares de
  interação, e pelo teste com 6 pessoas do slide 11.
- **"Por que demora?"** O servidor tem 2 processadores e o modelo roda sem GPU. Com GPU (T4), a resposta sai
  em cerca de 4 s com o LoRA, como medimos na avaliação.
- **"E se a pessoa confiar demais?"** Foi o que vimos no teste. Por isso a resposta sempre mostra a fonte, os
  avisos são fixos, e casos de risco são bloqueados ou encaminhados ao profissional.
