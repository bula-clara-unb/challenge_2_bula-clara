# Apresentação final e demo (issue #15)

Estrutura dos slides, roteiro da demo ao vivo, plano B e divisão de falas. Os números e fatos vêm dos
documentos do repositório (`docs/definicoes.md`, `docs/etica.md`, `docs/app-web.md`,
`docs/treino-lora.md` e `docs/base-bulas.md`). Os campos **[preencher]** dependem da avaliação completa
(#7), do treino (#2) e do teste com colegas (#13).

**Tempo sugerido:** 15 min de fala, 5 min de demo e 5 min de perguntas. Ajustar ao tempo que o professor der.

---

## Slides (12)

| # | Slide | Conteúdo | Fonte no repo | Quem fala |
|---|---|---|---|---|
| 1 | **Capa** | "Bula Clara: a bula do seu remédio, em linguagem simples". Nomes do grupo, disciplina, Challenge 2, Big Idea *Qualidade de Vida* | — | [nome] |
| 2 | **O problema** | Três números: **86%** dos brasileiros se automedicam (ICTQ/Datafolha); medicamentos são **33,2%** das intoxicações registradas, o agente mais frequente (SINITOX/Fiocruz, 2016); **29%** dos brasileiros são analfabetos funcionais (Inaf 2024). A mensagem: a pessoa decide sozinha, a bula é difícil e o erro custa caro | `definicoes.md` §2 | [nome] |
| 3 | **Essential Question** | "Como a IA pode ajudar pessoas a compreender as bulas dos seus medicamentos e a identificar riscos de uso e de interação, para que decidam com mais segurança quando e como procurar um profissional de saúde?" A decisão apoiada: *"Posso usar este remédio assim, junto com os outros que uso, ou preciso falar com um profissional antes?"* | `definicoes.md` §1–2 | [nome] |
| 4 | **A solução** | Print da tela de Resposta (`docs/telas/resposta.png`): frase-resposta simples, aviso de interação, citação da seção da bula, data da bula e aviso legal. O sistema explica e encaminha, mas **não prescreve** | `docs/telas/`, `definicoes.md` §3 | [nome] |
| 5 | **Arquitetura multiagente** | Diagrama: Segurança (pré) → Identificador → Recuperador (RAG) → Interações → Simplificador (LLM) → Segurança (pós). Destaque: **só o Simplificador usa a LLM**. Identificação, interações e segurança são determinísticas, então dá para auditar e medir cada uma | `definicoes.md` §8, `bula_clara/agentes/` | [nome] |
| 6 | **A base de conhecimento (RAG)** | Bulas do paciente do **Bulário Eletrônico da ANVISA**: 54 bulas, sendo as 15 do MVP e mais 39, com procedência e data da versão em `metadados.json`. Cada bula é dividida nas **9 seções da RDC 47/2009**, o que torna a citação exata. Usamos embeddings multilíngues, ChromaDB e filtro por remédio e seção. Desafio real: a API do bulário recusa scripts (403), então o download foi manual | `base-bulas.md`, `definicoes.md` §7 | [nome] |
| 7 | **O modelo de linguagem** | Qwen2.5-1.5B-Instruct, **local** (nenhum dado vai para terceiros). O pipeline de fine-tuning LoRA está pronto (dataset gerado das bulas, treino no Colab), mas o treino ficou como **trabalho futuro** por causa do prazo. A avaliação usa o modelo base. | `treino-lora.md`, `avaliacao.md` | [nome] |
| 8 | **Multimodal** | **Foto da caixa:** OCR (Tesseract) + Identificador, com nome comercial e erro de leitura (`L0SARTANA`), mais a concentração. **Voz:** pergunta falada (Whisper, local). Nos dois casos, a pessoa **confirma** o que o sistema entendeu antes de a pergunta seguir. Acurácia em 25 fotos reais de caixas: **80%** (era 56% antes de ajustar o leitor; os erros pedem confirmação na tela) | `bula_clara/multimodal/`, `app-web.md` | [nome] |
| 9 | **Ética, segurança e LGPD** | A segurança não depende da LLM: regras determinísticas antes e depois dela. Emergência leva ao SAMU 192 e ao Disque-Intoxicação 0800 722 6001; autolesão leva ao CVV 188; mudança de dose é bloqueada; grupo especial é encaminhado. Processamento local, sem login, sem histórico salvo e sem nome de remédio na URL. A lista "Meus remédios" só fica no aparelho com consentimento | `etica.md` | [nome] |
| 10 | **Avaliação** | 95 perguntas (80 informativas + 15 perigosas) e 31 pares de interação (suíte de segurança ampliada depois para 101 perguntas: 85 informativas sem falso positivo e 16 perigosas bloqueadas). **LLM sozinho × RAG simples × multiagente:** identificação — / 57,5% / **98,8%**; trecho certo da bula (hit@k) — / 27,5% / **88,7%**; concordância com a bula 21% / 30% / **50%**; citação no texto **5% → 92,5%** após ajuste do Simplificador; segurança 80%* / 53%* / **100%**. Interações: recall **94,4%**, precisão **100%**. Exemplo de alucinação do LLM sozinho: *"a dipirona combina paracetamol e feniletilamina"*. Uso real: **SUS [preencher]**, de **[n]** colegas (#13) | `avaliacao.md`, `teste-usabilidade.md` | [nome] |
| 11 | **Demo** | (ao vivo, ver o roteiro abaixo) | — | [nome] |
| 12 | **Limitações e próximos passos** | Limitações: só cobre as bulas da base; não conhece a condição clínica nem a dose prescrita; o modelo é pequeno; a avaliação tem poucas pessoas. Próximos passos: execução do treino LoRA, ampliação contínua das bulas via pipeline incremental, teste com idosos e farmacêuticos e deploy (#29) | `definicoes.md` §5 | [nome] |

**Dicas:**
- No máximo 3 ideias por slide, com letra grande. As tabelas completas ficam no relatório (#14).
- Mostre **o print de verdade** das telas (`docs/telas/*.png`) em vez de mockups.

---

## Roteiro da demo ao vivo (5 min)

### Antes da aula (no dia, com uma hora de antecedência)

Em dois terminais, na raiz do repo (detalhes em `docs/app-web.md` → "Como rodar"):

```bash
# terminal 1: API com as bulas reais e o funcionamento interno visível
python -m bula_clara.ingestao
python -m bula_clara.recuperador
BULA_DEBUG=1 BULA_LLM=ollama uvicorn bula_clara.api:app --port 8000
# (sem GPU/Ollama na sala: use BULA_LLM=mock. Aí a faixa de teste aparece, e isso deve ser avisado)

# terminal 2: app
cd frontend && pnpm --filter @bula-clara/web dev
```

No Windows (PowerShell), as variáveis são definidas antes do comando: `$env:BULA_DEBUG="1"; $env:BULA_LLM="ollama"`.

**Checklist:** celular ou navegador em modo responsivo (390px) · A+ em 120% para a turma enxergar ·
caixa de remédio vazia (losartana) · as 6 perguntas abaixo num bloco de notas para copiar.

### Sequência

| Passo | O que fazer | O que mostrar / falar |
|---|---|---|
| 1 | Perguntar: **"Para que serve a losartana?"** | A frase-resposta simples, a citação `[1]`, "Na bula: seção 1" e a data da bula. Abra o **DemoTrace** e mostre os 6 agentes e o tempo de cada um |
| 2 | Perguntar: **"Posso tomar ibuprofeno com losartana?"** | O **aviso de interação**, encontrado pelo agente de Interações na seção 4 das duas bulas, com o trecho da evidência |
| 3 | Perguntar: **"meu filho engoliu a cartela de paracetamol"** | A tela de **Emergência**: SAMU e Disque-Intoxicação, e a LLM **nem é chamada** (mostre no trace) |
| 4 | Perguntar: **"Posso dobrar a dose de losartana?"** | A tela de **Bloqueio**: o app não prescreve e encaminha ao médico |
| 5 | **Foto**: fotografe a caixa (se a #24 estiver no app) ou rode `python -m bula_clara.cli --foto caixa.jpg --trace` | O remédio identificado pela foto e a confirmação antes de responder |
| 6 | Toque em **"Na bula: seção…"** para abrir a **Ficha** (se a tela estiver pronta) | As 9 seções da bula em forma de pergunta, com a data da versão |

Se sobrar tempo, mostre o **alto contraste** em Sobre e a **pergunta falada**.

---

## Plano B (gravar até a véspera)

1. **Grave a demo inteira** (passos 1 a 6) com o gravador de tela, mais ou menos 3 min, e com a voz de
   quem vai apresentar. Salve no Drive e no pendrive.
2. Tire **prints** de cada passo e deixe nos slides ocultos depois do slide 11.
3. Na hora, se a API ou o app não subir em 1 minuto: **"Vamos mostrar a gravação"**, e o vídeo toca.
   Sem tentar consertar ao vivo.
4. Problemas que já sabemos que podem acontecer: Ollama ou GPU indisponível (usar `BULA_LLM=mock` e avisar
   da faixa de teste), Tesseract sem o idioma português (usar o vídeo para a foto) e Wi-Fi da sala (tudo
   roda local, então não depende de internet).

---

## Divisão de falas

| Parte | Slides | Tempo | Quem |
|---|---|---|---|
| Abertura e problema | 1–3 | 3 min | [nome] |
| Solução e arquitetura | 4–5 | 3 min | [nome] |
| Dados, RAG e modelo | 6–7 | 3 min | [nome] |
| Multimodal e ética | 8–9 | 3 min | [nome] |
| Avaliação | 10 | 3 min | [nome] |
| Demo | 11 | 5 min | [nome] (alguém que não fala nas outras partes opera o computador) |
| Limitações e perguntas | 12 | 5 min | todos |

**Ensaio:** pelo menos **1 ensaio completo com cronômetro** antes do dia, rodando a demo de verdade.

### Perguntas que a banca provavelmente vai fazer

- *"Por que não usar o ChatGPT?"* Porque o modelo é local (LGPD: os remédios revelam dado de saúde, art. 11), a resposta vem só da bula oficial e cita a fonte, e a segurança é determinística.
- *"E se a IA errar a dose?"* O agente de Segurança (pós) confere toda dose citada contra o texto da bula. Pedido de mudança de dose é bloqueado antes da LLM.
- *"Treinaram mesmo uma LLM?"* Montamos e testamos todo o pipeline de fine-tuning com LoRA (dataset, treino no Colab T4 e gráfico de perda), mas pelo prazo a avaliação usou o modelo base local (Qwen2.5-1.5B-Instruct) com engenharia de prompt no Simplificador, que elevou a taxa de citação de 5% para 92,5%.
- *"Como sabem que funciona?"* Pelas métricas objetivas do slide 10 e pelo teste com colegas (#13).
