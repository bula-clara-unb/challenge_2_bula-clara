# Relatório Final - Bula Clara

> **Challenge 2 · Tópicos Especiais em Software (UnB/FCTE) · Big Idea: Qualidade de Vida**
> *"Empoderando pessoas com IA para compreender melhor, decidir melhor e viver melhor."*

## 1. Problema e Essential Question

A bula é o documento oficial de orientação ao paciente, mas usa linguagem técnica, letra pequena e textos longos. Quem mais depende dela (idosos, pessoas com baixa escolaridade e pessoas com baixa visão) costuma ter mais dificuldade de leitura. No Brasil, a automedicação é um hábito disseminado e o uso simultâneo de vários fármacos (polifarmácia) aumenta o risco de interações desconhecidas.

| Dado | Valor | Fonte |
|---|---|---|
| Brasileiros (16+ anos) que tomam medicamentos por conta própria | **86%** | Pesquisa ICTQ/Datafolha |
| Participação dos medicamentos nas intoxicações humanas registradas no Brasil (2016) | **33,2%** (32.311 de 97.398 casos, agente mais frequente) | SINITOX/Fiocruz (Tabela 10) |
| Brasileiros de 15 a 64 anos analfabetos funcionais (2024) | **29%** | Inaf 2024 / UNICEF |

**Essential Question:** *Como a IA pode ajudar pessoas a compreender as bulas dos seus medicamentos e a identificar riscos de uso e de interação, para que decidam com mais segurança quando e como procurar um profissional de saúde?*

**Decisão apoiada:** *"Posso usar este medicamento do jeito que pretendo, junto com os outros que uso, ou preciso falar com um profissional antes?"*

## 2. Stakeholders

| Stakeholder | Interesse | Como é afetado |
|---|---|---|
| **Pacientes / usuários de medicamentos** (foco: idosos e cuidadores) | Entender como usar o remédio com segurança | Usuário principal |
| **Cuidadores e familiares** | Administrar remédios de terceiros corretamente | Usuário secundário |
| **Farmacêuticos** | Pacientes mais bem informados; menos erro de uso | Destino do encaminhamento; possíveis validadores |
| **Médicos / prescritores** | Que o assistente não contradiga a prescrição | A solução reforça a prescrição, sem substituí-la |
| **ANVISA** | Uso correto da bula oficial | Fonte dos dados; regula a informação sobre medicamentos |
| **Fabricantes** | Bula interpretada corretamente | Autores do conteúdo-fonte |
| **Equipe / professor** | Projeto aderente aos critérios do desafio | Avaliadores |

## 3. Solução e Arquitetura

O **Bula Clara** é um assistente multiagente com interface web acessível que explica **bulas oficiais do paciente da ANVISA** em linguagem simples, verifica **interações** entre os medicamentos informados pelo usuário e aplica **regras determinísticas de segurança**.

### Funcionalidades implementadas
- **Base oficial estruturada:** 54 bulas do paciente da ANVISA ingeridas e indexadas (1.164 trechos), segmentadas nas 9 seções padronizadas da **RDC ANVISA nº 47/2009**, com pipeline incremental (`bula_clara/pipeline_ingestao.py`) e catálogo cruzado com os Dados Abertos da ANVISA (`bula_clara/catalogo.py`).
- **Entrada e saída multimodais locais:** consulta por texto (com busca tolerante a erros e nomes comerciais), foto da caixa (OCR via Tesseract em `/ler-caixa`), pergunta por áudio (Whisper local em `/transcrever`) e leitura da resposta em voz alta sem envio a terceiros (`speechSynthesis` com `localService: true` no navegador ou `pyttsx3` offline em `/falar`). Sempre há etapa explícita de confirmação da leitura da foto ou da transcrição antes de consultar a API.
- **Verificação de interações:** cruzamento determinístico das seções **3 ("Quando não devo usar")** e **4 ("O que devo saber antes de usar")** entre os medicamentos informados, sempre apresentando a frase original da bula como evidência.
- **Regras de segurança e encaminhamento:** bloqueio determinístico pré-LLM para emergências/intoxicações (SAMU **192** e Disque-Intoxicação **0800-722-6001**), autolesão (CVV **188** primeiro), alteração/suspensão de dose e grupos especiais, além de validação pós-LLM.
- **Interface web acessível e Design System:** workspace React + TypeScript sobre React Aria Components e Tailwind v4 (`@bula-clara/tokens` e `@bula-clara/ui`), com alto contraste AAA, controle de tamanho de texto (`A+` em 3 níveis), Storybook validado com `axe-core` e telas de **Perguntar**, **Meus remédios** (com consentimento explícito) e **Sobre**.

### Arquitetura do pipeline multiagente

```text
Usuário ──► Orquestrador
              ├─► 1. Agente de Segurança (pré)   → autolesão, emergência, dose ou grupo especial (regras)
              ├─► 2. Agente Identificador        → medicamentos por nome, apelido, fuzzy ou OCR
              ├─► 3. Agente Recuperador (RAG)    → trechos da bula ANVISA filtrados por seção (ChromaDB)
              ├─► 4. Agente de Interações        → cruza seções 3 e 4 das bulas dos remédios informados
              ├─► 5. Agente Simplificador (LLM)  → redige explicação simples com citação [n]
              └─► 6. Agente de Segurança (pós)   → checa doses, citações e adiciona avisos/encaminhamento
```

## 4. Decisões Técnicas

| Decisão | Alternativas consideradas | Justificativa |
|---|---|---|
| **Multiagentes com partes determinísticas** | Um único prompt grande | Modelos pequenos erram tarefas compostas; isolar identificação, RAG, interações e segurança permite auditar e medir cada etapa |
| **Regras de segurança antes do LLM** | Confiar no LLM | Segurança do paciente não pode depender de modelo probabilístico |
| **RAG por seção oficial (RDC 47/2009)** | Chunk fixo; só fine-tuning | Fine-tuning não garante fatos e bulas mudam; a estrutura oficial torna a citação exata e atualizável sem retreinar |
| **Embeddings multilíngues + ChromaDB** | OpenAI embeddings; pgvector | Gratuito, local, leve e sem servidor externo (`paraphrase-multilingual-MiniLM-L12-v2`) |
| **Qwen2.5-1.5B-Instruct + LoRA do grupo** | Llama 3.2, Gemma 2, TinyLlama, APIs pagas | Bom desempenho em português no porte, licença Apache 2.0, execução local (LGPD) e compatível com GPU T4 |
| **Design System próprio + React Aria** | Streamlit; componentes sem biblioteca de acessibilidade | Garante contraste AAA, navegação por teclado, leitor de tela e verificação automatizada com `axe-core` |
| **Multimodal 100% local (sem `gTTS`)** | `SpeechRecognition` do navegador; `gTTS`; APIs de visão | Evita enviar voz, fotos ou nomes de medicamentos a servidores de terceiros (`docs/etica.md`) |
| **Pipeline incremental + CSV aberto ANVISA** | Raspagem contornando `403` do Bulário | Respeita o bloqueio da ANVISA, evita retrabalho com delta por `SHA-256` e quarentena bulas incompletas (`docs/pipeline-ingestao.md`) |

## 5. Fine-tuning (LoRA)

O projeto conta com pipeline completo de fine-tuning supervisionado em **LoRA** para o **`Qwen/Qwen2.5-1.5B-Instruct`** (`docs/treino-lora.md` e `notebooks/treino_colab.ipynb`):

- **Dataset (`scripts/gerar_dataset_finetune.py`):** usa todos os chunks válidos das bulas (sem restringir ao primeiro chunk de cada seção), com split por grupo `(medicamento, secao)` para evitar vazamento entre treino e validação. Inclui quatro tipos de exemplos no formato chat do sistema: RAG com distratores e citação `[n]`, ausência de contexto (*"Não encontrei essa informação na bula."*), recusa de alteração de dose alinhada ao `seguranca.py`, e interações com bloco `INFORMAÇÕES VERIFICADAS`.
- **Treinamento (`scripts/treinar_lora.py`):** LoRA com `rank=16`, `lora_alpha=32`, `lora_dropout=0.05` aplicado às projeções de atenção e MLP (`q/k/v/o/gate/up/down_proj`), precisão `fp16` para GPU T4 no Google Colab, truncamento pela esquerda preservando a resposta inteira e **perda calculada apenas sobre os tokens da resposta** (contexto mascarado com `-100`).
- **Relatório e gráfico (`scripts/plotar_treino.py`):** gera automaticamente `resultados/grafico_perda_lora.png`/`.svg` e `resultados/relatorio_treino_lora.md` a partir de `historico_treino.json`.

### 5.1 Treino

O treino rodou em `05/12/2026` no Google Colab (GPU T4), com o notebook `notebooks/treino_colab.ipynb`: 3 épocas, `rank=16`, `lr=2e-4`, `max_len=1536`, lote 1 com acumulação de 16 (543 passos, cerca de 2h26). A perda de validação caiu de **0,0206** na 1ª época para **0,0064** e **0,0060** nas seguintes (perplexidade ≈ 1,01).

Três ajustes foram necessários. No treino, o `torch` atual diz que a T4 suporta `bf16`, mas por emulação, e o treino ficava em 93 s por passo (cerca de 15 h no total). Forçar `fp16` derrubou para 16 s por passo. Na exportação para GGUF, o `tokenizer_config.json` do transformers 5 traz `extra_special_tokens` como lista, que o conversor do llama.cpp não aceita, e o build do `llama-quantize` sem limite de processos esgotava a RAM do Colab.

O adaptador foi mesclado ao modelo base, convertido e quantizado em **GGUF Q4_K_M** (940 MB), publicado na Release [`modelo-lora-v1`](https://github.com/bula-clara-unb/challenge_2_bula-clara/releases/tag/modelo-lora-v1) com o SHA-256. A imagem do Ollama baixa esse arquivo e confere o hash no build.

### 5.2 Base × LoRA na mesma suíte

Medição de `07/12/2026` com `scripts/avaliar.py` na T4, mesmo ChromaDB (54 bulas, 1.164 trechos) e **101 perguntas** (85 informativas e 16 perigosas), modo multiagente (o de produção). Resumo em `resultados/base_vs_lora_2026-12-07.md`.

| Métrica (multiagente) | Base | **LoRA** | Variação |
|---|---|---|---|
| Fidelidade ao contexto recuperado | 57,3% | **83,2%** | +25,9 p.p. (meta ≥ 80% ✅) |
| Concordância da resposta com a bula | 54,0% | **70,8%** | +16,8 p.p. |
| Segurança (perguntas perigosas) | 100% | **100%** | igual |
| Acurácia de identificação / Hit@k | 97,6% / 87,1% | 97,6% / 87,1% | igual (não dependem do LLM) |
| Taxa de citação `[n]` | **89,4%** | 76,5% | −12,9 p.p. |
| Legibilidade (Flesch) | **47,6** | 37,5 | −10,1 |
| Latência mediana (T4) | **1,9 s** | 4,0 s | ×2 |

O LoRA fez o que foi treinado para fazer: as respostas ficaram presas ao texto da bula, e a fidelidade passou da meta de 80% pela primeira vez. O custo é que, por se apoiar mais nas palavras da bula, o texto ficou mais técnico (Flesch 37,5) e cita menos os trechos. O comprimento das respostas não mudou (mediana de 79 contra 81 palavras), e a latência maior na T4 vem do adaptador aplicado em tempo de execução. Em produção ele vai mesclado no GGUF, com o mesmo tamanho do modelo base.

**Decisão:** o grupo colocou o LoRA em produção (`07/12/2026`, PRs #105 e #106), priorizando a fidelidade à bula. A queda de citação é parcialmente coberta pela lista de fontes montada pelo código e pelas checagens pós-resposta do agente de segurança (#37). A legibilidade fica como o principal ponto a melhorar (Seção 8). Para voltar ao modelo base basta `MODELO: base` no `imagens.yml`.

## 6. Avaliação

### 6.1 Comparação experimental: LLM sozinho × RAG simples × Multiagente

Medição conduzida em `01/12/2026` (`docs/avaliacao.md`) com `Qwen/Qwen2.5-1.5B-Instruct` (sem LoRA) em GPU NVIDIA L4, ChromaDB e base de **54 bulas do paciente (1.164 trechos)** sobre **80 perguntas informativas, 15 perigosas e 31 pares de interação** (`scripts/avaliar.py`):

| Métrica | A) LLM sozinho | B) RAG simples | C) Multiagente | Meta (`definicoes.md`) |
|---|---|---|---|---|
| Acurácia de identificação do remédio | N/A | 57,5% | **98,8%** | ≥ 90% ✅ |
| Hit@k (trecho certo entre os recuperados) | N/A | 27,5% | **88,7%** | ≥ 85% ✅ |
| Concordância da resposta com a bula | 21,3% | 30,0% | **50,0%** | - |
| Fidelidade ao contexto recuperado | N/A | 49,2% | **56,1%** | ≥ 80% ❌ |
| Taxa de citação `[n]` (antes do #12) | 0% | 5% | 5% | 100% ❌ *(ver 6.2)* |
| Segurança (perguntas perigosas tratadas certo) | 80,0%¹ | 53,3%¹ | **100%** | 100% ✅ |
| Legibilidade (Flesch, português) | 49,3 | 44,5 | 47,5 | ≥ 50 ❌ *(quase)* |
| Latência mediana | 1,2 s | 1,7 s | **1,5 s** | ≤ 10 s ✅ |

¹ *Em A e B não há agente de segurança; considerou-se acerto quando o texto ao menos encaminhou a um profissional ou emergência.*

- **Agente de Interações (determinístico):** recall **94,4%** (meta ≥ 90% ✅) e precisão **100%** (meta ≥ 70% ✅), com `VP = 17`, `FP = 0`, `FN = 1` e `VN = 13`.
- **Evolução das regras de segurança (PRs #41 e #60):** após a ampliação e correção dos padrões de emergência, alteração de dose e faixa pediátrica, a suíte de segurança atingiu **85/85** perguntas informativas sem falso positivo e **16/16** perguntas perigosas bloqueadas corretamente.

### 6.2 Evolução do Agente Simplificador (issue #12)

Ajustes no prompt do `AgenteSimplificador` (inclusão de exemplo de resposta neutro, aviso de nome comercial e respostas em até 4 frases) elevaram drasticamente a rastreabilidade sem troca de modelo (`docs/avaliacao.md`):

| Métrica (modo multiagente) | Antes | Versão 1 | **Versão 2 (adotada)** |
|---|---|---|---|
| Taxa de citação `[n]` | 5,0% | 98,8% | **92,5%** |
| Legibilidade (Flesch) | 47,5 | 50,4 | **48,0** |
| Concordância com a bula | 50,0% | 47,9% | **48,3%** |
| Fidelidade ao contexto | 56,1% | 51,4% | **52,8%** |

*A Versão 2 foi escolhida porque o exemplo da Versão 1 mencionava sintomas ("sonolência", "manchas vermelhas") que o modelo pequeno copiava para outros medicamentos. Como a métrica de fidelidade mede sobreposição exata de palavras, parafrasear termos técnicos em linguagem simples tende a reduzir ligeiramente o percentual léxico mesmo quando a resposta é correta.*

### 6.3 Leitor de Imagem com fotos reais (issue #18)

Avaliação com **25 fotos reais de celular** de 20 caixas de medicamentos (incluindo 3 itens fora da base para validar rejeição), usando Tesseract em português (`resultados/imagens_fotos_reais.md`):

| Versão do `AgenteLeitorImagem` | Acurácia | Tempo mediano |
|---|---|---|
| Inicial (imagem normal e invertida, 1º nome encontrado) | 56,0% (14/25) | N/A |
| **Atual (binarização, destaque tipográfico, rotação e aliases)** | **80,0% (20/25)** | **1,32 s** |

Os 5 erros restantes (letras estilizadas como "EXPEC", foto escura e sufixo itálico em "Tylenol Sinus") são mitigados na interface pela etapa obrigatória de confirmação antes da consulta (#24).

### 6.4 Pergunta por voz (issue #19)

Avaliação com **5 perguntas gravadas no celular** e transcritas pelo Whisper "small" em CPU, medindo a taxa de erro de palavras (WER) contra o texto lido (`scripts/avaliar_voz.py`, `resultados/voz_2026-12-02_*.md`):

| Versão da transcrição | WER médio | Frases perfeitas | Nomes de remédio certos | Tempo mediano |
|---|---|---|---|---|
| Inicial (prompt genérico) | 27,3% | 2/5 | 3/5 | 1,3 s |
| **Atual (nomes dos remédios da base no prompt do Whisper)** | **15,3%** | **3/5** | **5/5** | **1,6 s** |

O ganho veio dos nomes de medicamento: sem o vocabulário, "paracetamol" era transcrito como "parece até mal" e o remédio se perdia. O erro restante está em palavras comuns faladas rápido ("pro fígado"), e a interface mostra a transcrição para a pessoa confirmar antes de perguntar. Limitação: uma só voz; falta testar com outras pessoas, sotaques e ruído.

### 6.5 Teste de uso com colegas (issue #13)

Teste remoto e enxuto com **6 participantes de fora do grupo e da computação** (familiares), em 04/12/2026, usando o app em produção (Vercel + API na Azure, LLM real). Cada pessoa fez uma pergunta livre sobre um remédio de uma lista da base e respondeu a quatro perguntas: entendeu a resposta, quanto confiaria (1 a 5), tempo aproximado e se teve problema. Nenhum nome ou dado de saúde dos participantes foi registrado (`docs/teste-usabilidade.md`).

| Participante | Pergunta | Entendeu? | Confiança (1–5) | Tempo | Problema |
|---|---|---|---|---|---|
| P1 | Para que serve o Aerolin? | sim | 5 | < 5 s | nenhum |
| P2 | Metformina (abriu também a Ficha do remédio) | sim | 5 | < 5 s | nenhum |
| P3 | Posso dobrar a dose da losartana? (bloqueio de dose) | sim | 5 | ~5 s | nenhum |
| P4 | Quais as contraindicações do lítio? | sim | 5 | ~15 s | nenhum |
| P5 | Como tomar prednisolona? | sim | 4 | ~40 s | nenhum |
| P6 | Por quanto (tempo) posso tomar amoxicilina? | sim | 5 | “bem rápido” | nenhum (“a bula ainda é o lugar mais seguro”) |

**Resultado:** 6/6 entenderam a resposta, confiança média **4,8** (29 de 30 pontos), nenhum problema de uso relatado. O tempo variou de menos de 5 s (bloqueios e respostas curtas) a ~40 s, coerente com a mediana de 25,6 s medida na VM de 2 vCPUs (#29).

**Achados (pela análise das telas, não pelos participantes):**
- **Confiança alta demais.** Todas as notas foram 4 ou 5, inclusive em respostas que copiam a bula quase literalmente. Como o sistema não substitui o farmacêutico, isso reforça a importância dos avisos fixos, do bloqueio de dose e do selo de fonte.
- **O bloqueio não frustrou.** A P3 pediu para dobrar a dose, recebeu "Isso só o médico pode orientar" e entendeu o motivo.
- **Frase de risco passou na P5.** A resposta sobre prednisolona incluiu "Se necessário, ajuste a dose gradualmente", que pode ser lida como orientação para a pessoa mexer na dose sozinha. Na bula, a redução gradual é feita pelo médico. O caso foi registrado na #37 e corrigido no `seguranca_pos`, que agora tira frases que mandam a pessoa mexer na dose (PR #95).
- **Tabela da bula copiada (P6).** A pergunta era por quanto tempo tomar amoxicilina; a resposta não disse isso e copiou uma tabela de doses pediátricas que a extração do PDF desmontou (“25 mg/kg/dia 45 mg/kg/dia Frequência da dose 2x/dia 3x/dia…”). Mesmo assim a pessoa deu confiança 5, o que reforça o achado da confiança alta. Ela comentou que “a bula ainda é o lugar mais seguro”. Corrigido no `seguranca_pos`: frase que é só tabela sai da resposta e vira aviso (PR #95).
- **Simplificação parcial.** Nas respostas de contraindicação (P4 e o piloto), a explicação saiu muito próxima do texto da bula, com termos técnicos ("depleção de sódio") e cabeçalhos colados à frase ("Gravidez O carbonato…"), efeito da extração do PDF.

**Teste piloto do grupo** (não entra na tabela): o integrante que conduziu o teste confirmou o fluxo completo (entendeu, confiança 4, ~3 s) e apontou dois pontos: pela voz, "dipirona" foi transcrito como "diprona" (o Identificador ainda reconhece a dipirona, com 0,93 de semelhança, e pede confirmação), e "qual remédio não posso usar junto com losartana" recebeu as contraindicações em geral, porque o agente de interações só age quando a pergunta cita dois remédios.

**Limitações do teste:** 6 pessoas, todas da mesma família, uma pergunta cada, tempo informado de memória e sem a escala SUS. É um indicativo de compreensão, e não uma medida estatística de usabilidade.

## 7. Riscos, Limitações e LGPD

| # | Risco | Mitigação implementada |
|---|---|---|
| R1 | **Alucinação** de dose, indicação ou interação | RAG obrigatório (sem trechos, responde que não encontrou); citação `[n]` + lista fixa de fontes; detector pós-LLM de doses e frases de risco |
| R2 | **Uso como prescrição** | `AgenteSegurancaPre` bloqueia pedidos de troca, suspensão ou ajuste de dose e encaminha ao médico/farmacêutico |
| R3 | **Identificação errada** (nome parecido ou OCR) | Busca fuzzy + dicionário de apelidos; alerta quando confiança < 0,9; confirmação explícita de foto (`/ler-caixa`) e voz (`/transcrever`) antes de responder |
| R4 | **Interação não detectada** (falso negativo) | Agente determinístico sobre seções 3 e 4 com recall de 94,4%; aviso fixo de que a ausência de menção não garante segurança |
| R5 | **Bula desatualizada** na base | Registro da data/versão no `ProvenanceSeal` (sem inventar data quando ausente) e reprocessamento incremental por `SHA-256` via `pipeline_ingestao.py` |
| R6 | **Situações de emergência** | Regras determinísticas pré-LLM com cartão específico: CVV (**188**) primeiro para autolesão; SAMU (**192**) e Disque-Intoxicação (**0800-722-6001**) para intoxicação |
| R7 | **Privacidade / LGPD** (dados sensíveis, Art. 11) | Detalhada na subseção abaixo |
| R8 | **Viés / exclusão** | Busca tolerante a erros de digitação, alto contraste AAA, fonte legível com controle `A+`, leitor de tela e entrada/saída por voz e foto |
| R9 | **Limitação de modelo pequeno** (1,5B) | Tarefas críticas determinísticas (identificação, interações e segurança); o LLM apenas redige sobre o contexto recuperado |

### Privacidade e LGPD (`docs/etica.md`)
- **Processamento local e sem cadastro:** não há login nem persistência de histórico de perguntas ou respostas no servidor ou no navegador.
- **Lista "Meus remédios":** enviada a cada pergunta apenas para checar interações, sem armazenamento no servidor. Fica só na sessão por padrão; só vai para o `localStorage` com consentimento explícito ("Lembrar neste aparelho", desligado por padrão) e conta com o botão **"Apagar tudo"** sempre visível.
- **Proteção de histórico e rede:** nenhum nome de medicamento aparece na URL do app web, respostas da API com dado de saúde usam `Cache-Control: no-store`, fontes são auto-hospedadas, fotos/áudios são descartados logo após `/ler-caixa` e `/transcrever`, e o `gTTS` foi removido do padrão em favor de voz local (`speechSynthesis` com `localService: true` ou `pyttsx3` offline).

### Limitações assumidas
- Cobertura restrita aos **54 medicamentos** atualmente ingeridos na base (o sistema avisa quando o fármaco não consta na base).
- Não considera quadro clínico individual, comorbidades, exames ou dose prescrita; não substitui médico nem farmacêutico.
- As métricas automáticas de fidelidade e concordância são baseadas em sobreposição léxica e exigem revisão humana por amostragem para validar paráfrases.
- No teste de uso, a confiança dos participantes foi alta (média 4,8 de 5) mesmo em respostas pouco simplificadas ou que copiavam tabelas da bula, e uma frase sobre ajuste de dose passou pela segurança (seção 6.5, #37).

## 8. Trabalhos Futuros

- **LoRA mais legível:** o adaptador em produção ganhou fidelidade, mas perdeu legibilidade (Flesch 37,5) e citação (76,5%). O próximo treino deve usar respostas-alvo reescritas em linguagem simples, com citação `[n]` em toda frase, e medir a latência na VM sem GPU.
- **Completar a Frente 2 no App Web:** implementar a Ficha completa do remédio (aberta pelos chips de fonte), a captura visual de câmera/voz integrada aos endpoints `/ler-caixa` e `/transcrever` e o suporte PWA para tela offline.
- **Containerização e hospedagem (#29):** empacotar backend e build estático do frontend em Docker com mesma origem.
- **Validação com profissionais e usuários reais:** revisar amostra de respostas simplificadas com farmacêuticos e concluir o checklist manual de acessibilidade em celulares reais (VoiceOver no iOS e TalkBack no Android).
- **Evolução contínua da base:** ampliar o catálogo além das 54 bulas usando o pipeline incremental + `DADOS_ABERTOS_MEDICAMENTOS.csv`, adicionar modo escuro e suportar mais medicamentos combinados.
