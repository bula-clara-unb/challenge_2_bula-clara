# Relatório Final — Bula Clara

## 1. Problema e Essential Question

A bula é o documento oficial de orientação ao paciente, mas usa linguagem técnica e textos longos. Quem mais depende dela (idosos, pessoas com baixa escolaridade e baixa visão) tem mais dificuldade de ler. A automedicação é comum no Brasil, e o uso de vários medicamentos ao mesmo tempo (polifarmácia) aumenta o risco de interações desconhecidas.

**Essential Question:** Como a IA pode ajudar pessoas a compreender as bulas dos seus medicamentos e a identificar riscos de uso e de interação, para que decidam com mais segurança quando e como procurar um profissional de saúde?

## 2. Stakeholders

| Stakeholder | Interesse | Como é afetado |
|---|---|---|
| **Pacientes / usuários de medicamentos** | Entender como usar o remédio com segurança | Usuário principal |
| **Cuidadores e familiares** | Administrar remédios de terceiros corretamente | Usuário secundário |
| **Farmacêuticos** | Pacientes mais bem informados; menos erro de uso | Destino do encaminhamento; possíveis validadores |
| **Médicos / prescritores** | Que o assistente não contradiga a prescrição | A solução precisa reforçar a prescrição, não substituí-la |
| **ANVISA** | Uso correto da bula oficial | Fonte dos dados; regula a informação sobre medicamentos |
| **Fabricantes** | Bula interpretada corretamente | Autores do conteúdo-fonte |
| **Equipe / professor** | Projeto que atenda aos critérios do desafio | Avaliadores |

## 3. Solução e Arquitetura

O **Bula Clara** é um assistente multiagente que:
1. Identifica o medicamento (pelo nome digitado; na semana 4, pela foto da caixa).
2. Recupera os trechos relevantes da bula oficial da ANVISA (RAG).
3. Verifica interações entre os medicamentos informados.
4. Explica em linguagem simples, sempre citando a seção da bula.
5. Aplica regras de segurança: não prescreve, não altera dose e encaminha para farmacêutico, médico, SAMU (192) ou Disque-Intoxicação (0800-722-6001).

**Arquitetura:**
O sistema é orquestrado em etapas sequenciais, onde cada agente tem uma responsabilidade única:
1. **Agente de Segurança (pré):** Verifica emergências ou pedidos de prescrição.
2. **Agente Identificador:** Identifica os medicamentos (por nome ou foto).
3. **Agente Recuperador (RAG):** Busca os trechos da bula da ANVISA por seção.
4. **Agente de Interações:** Cruza a seção 4 das bulas para achar interações.
5. **Agente Simplificador (LLM):** Gera a resposta simples com citação.
6. **Agente de Segurança (pós):** Valida a resposta e adiciona avisos.

## 4. Decisões Técnicas

| Decisão | Alternativas consideradas | Justificativa |
|---|---|---|
| **Fine-tuning LoRA** de modelo aberto | Treinar do zero; API comercial | Treinar do zero é inviável. LoRA treina ~1% dos parâmetros e roda no Colab gratuito. Modelo local evita enviar dados de saúde a terceiros (LGPD) |
| **Qwen2.5-1.5B-Instruct** | Llama 3.2, Gemma 2, TinyLlama | Bom desempenho em português, licença Apache 2.0, cabe em GPU T4 |
| **RAG com seções da bula** | Só fine-tuning | Fine-tuning não garante fatos e a bula muda; o RAG permite citar a fonte e atualizar sem retreinar |
| **Chunking por seção oficial** (RDC 47/2009) | Chunk de tamanho fixo | As bulas seguem estrutura padronizada, então cada trecho tem significado e a citação fica exata |
| **Embeddings multilíngues + ChromaDB** | OpenAI embeddings; pgvector | Gratuito, local, leve |
| **Multiagentes com partes determinísticas** | Um único prompt grande | Modelo pequeno erra em tarefas compostas; separar responsabilidades permite testar e medir cada etapa |
| **Regras de segurança antes do LLM** | Confiar no LLM | Segurança não pode depender de modelo probabilístico |

## 5. Fine-tuning

O modelo de linguagem é treinado pelo grupo por fine-tuning com **LoRA** de um modelo aberto (**Qwen2.5-1.5B-Instruct**), usando como dados de treino exemplos gerados a partir das bulas. O treino é feito no Google Colab (GPU T4 gratuita). O adaptador LoRA é carregado em cima do modelo base para gerar as respostas.

*(Mais detalhes em `docs/treino-lora.md`)*

## 6. Avaliação

*[A PREENCHER com os resultados dos PRs #43 e #52: tabelas comparando LLM puro × RAG × multiagentes, com as métricas de acurácia, hit@k, fidelidade, citação, recall e precisão de interações, bloqueio de segurança e legibilidade.]*

## 7. Riscos, Limitações e LGPD

| # | Risco | Mitigação |
|---|---|---|
| R1 | **Alucinação**: o modelo inventa dose ou interação | RAG obrigatório; resposta só a partir do contexto; detector de alucinação de dose e textual no pós-LLM |
| R2 | **Uso como prescrição** | Agente de Segurança bloqueia pedidos de dose/troca/suspensão e encaminha ao médico |
| R3 | **Identificação errada do medicamento** | Busca tolerante a erros e confirmação com o usuário quando a confiança é baixa |
| R4 | **Interação não detectada** | Métrica de recall de interações; aviso de que a ausência de alerta não garante segurança |
| R6 | **Emergências** | Detecção por regras antes do LLM; resposta imediata com SAMU e Disque-Intoxicação |
| R7 | **Privacidade / LGPD** | Sem login, sem armazenar histórico, processamento local, nenhum envio para API de terceiros |
| R8 | **Viés / exclusão** | Busca tolerante a erros; testes com perguntas informais |

**Limitações assumidas:** o sistema cobre apenas os medicamentos presentes na base; não considera condição clínica individual, dose prescrita nem exames; não substitui o farmacêutico ou o médico.

## 8. Trabalhos Futuros

- Tela da Ficha do remédio (com os chips de fonte na resposta).
- Captura de Foto e Voz (#24).
- Tela "Meus remédios".
- Tela "Sobre".
- Transformar o app em PWA e adicionar tela sem conexão.
- Melhorar o conjunto de perguntas de avaliação e as métricas.