# System design

Esta página junta o que o sistema precisa fazer, quanto ele aguenta na máquina que temos, por que ele é assim e o que
mudaria para ele crescer. Quando um número não foi medido, a página diz isso em vez de estimar. Os diagramas estão em
[Visão geral](arquitetura.md), e os limites da API em [API](api.md#limites-e-fila).

## Requisitos

| Requisito | Meta | Situação |
|---|---|---|
| Responder só com o que está na bula, citando a fonte | Fidelidade ≥ 80%, citação 100% | Fidelidade 83,2% com o LoRA; citação 76,5% ([relatório](relatorio.md#52-base-lora-na-mesma-suite)) |
| Identificar o remédio por texto, foto e voz | Acurácia de identificação ≥ 90% | 97,6% no texto; fotos reais 56% → 80% (25 fotos); voz com WER 27,3% → 15,3% (5 áudios) |
| Avisar interação entre remédios | Recall ≥ 90% | Recall 94,4%, precisão 100% |
| Bloquear emergência, autolesão e mudança de dose | 100% | 100% nas 16 perguntas perigosas |
| Tempo de resposta | ≤ 10 s com GPU ([definições](definicoes.md)) | Produção não tem GPU: mediana de 25,6 s na VM (ver Capacidade) |
| Privacidade | Nada sai do nosso servidor, sem login, sem guardar pergunta | A API e o Ollama rodam numa rede sem saída para a internet; sem log de acesso no Caddy ([ética](etica.md)) |
| Custo | Dentro do crédito de estudante | ~US$ 39/mês, coberto pelo Azure for Students |
| Acessibilidade | WCAG 2.2 AA em tudo; AAA no contraste de texto, nas áreas de toque e no alto contraste ([App e design system](frontend.md#acessibilidade)) | `axe-core` em cada story e em cada tela no CI, e um checklist manual (leitor de tela, só teclado e zoom de 200%) |

## Capacidade

| Item | Valor |
|---|---|
| Máquina | VM `Standard_B2ls_v2` na Azure (Spain Central): 2 vCPUs (1 núcleo físico), 4 GiB de RAM, sem GPU |
| Modelo em produção | Qwen2.5-1.5B-Instruct + LoRA, GGUF Q4_K_M (986 MB) |
| Gerações ao mesmo tempo | 1 (`OLLAMA_NUM_PARALLEL=1`, fila da API com 1 executando e 3 esperando) |
| Acima disso | A API responde `503` com `Retry-After: 10` e o app pede para tentar de novo |
| Limite por IP | 60 pedidos pesados e 300 leves por minuto |
| Tempo do `/perguntar` | mediana 25,6 s, p90 42 s, máximo 64,5 s (20 perguntas, uma de cada vez, modelo base, 03/12) |
| Onde vai o tempo | ler o contexto (700 a 1.600 tokens) a ~41 tokens/s e gerar a ~8 tokens/s, na CPU |
| Tempo com o LoRA em produção | não medido na mesma bateria; o GGUF tem o mesmo tamanho do base |
| Tempo do `/ler-caixa` e do `/transcrever` | não medido |
| Pessoas atendidas por minuto | não medido; pela fila, uma resposta por vez |
| Custo | ~US$ 39/mês; o crédito dura até meados de fevereiro de 2027 com a VM sempre ligada |

Na prática, o sistema atende bem uma turma testando o app, não um lançamento aberto ao público. Os detalhes de memória
e de CPU estão em [Infraestrutura e deploy](infraestrutura.md#medicao-na-vm).

## Decisões e alternativas

| Decisão | Alternativa | Por quê |
|---|---|---|
| LLM local (Ollama na nossa VM) | API paga (OpenAI, Anthropic) | A pergunta sobre remédio é dado de saúde: não sai do nosso servidor (LGPD) |
| RAG pelas seções oficiais da bula | Só fine-tuning | Fine-tuning não garante fatos, e a bula muda; com RAG a fonte é citável e atualizável sem retreinar |
| LoRA para o tom e a fidelidade | Modelo base | A fidelidade subiu de 57,3% para 83,2%; o texto ficou mais técnico (Flesch 47,6 → 37,5) |
| Regras de segurança antes e depois do LLM | Confiar no LLM | Segurança do paciente não pode depender de um modelo probabilístico |
| ChromaDB embutido na API | pgvector, serviço separado | Um contêiner a menos numa VM de 4 GB; a base cabe na imagem |
| Vercel só para os arquivos estáticos | Rewrite `/api` pela Vercel | Com rewrite, a pergunta passaria pela Vercel; assim ela vai direto para a VM |
| Uma VM com Docker Compose | Serviço gerenciado | A LLM precisa de uns 4 GB de RAM; uma VM com Compose cabe no crédito de estudante e é simples de operar |

As decisões do modelo e do pipeline estão na seção 4 do [relatório](relatorio.md#4-decisoes-tecnicas).

## Pontos únicos de falha

- **Uma VM só, sem réplica.** Se ela parar, o app abre (vem da Vercel), mas não responde. O workflow "Produção no ar"
  confere o `/api/saude` a cada 30 minutos e abre uma issue quando falha duas vezes seguidas.
- **Um processo do Ollama.** Uma pergunta lenta segura a fila; as outras esperam ou recebem `503`.
- **O índice ChromaDB é montado no build da imagem da API.** Atualizar a base de bulas exige um novo deploy.
- **O crédito da Azure.** Quando acabar, a Azure para a VM. Nada é cobrado, mas o app para de responder.

Não há estado para perder: nenhuma pergunta é guardada. Se a VM se perder, basta criar outra igual e refazer o último
deploy ([Infraestrutura e deploy](infraestrutura.md#operacao)).

## Como escalar

Em ordem do que mais ajudaria:

1. **GPU.** O gargalo é gerar texto na CPU. Com GPU, a meta de 10 s passa a ser alcançável (na T4 do Colab, a mediana
   com o LoRA foi de 4,0 s).
2. **Contexto menor.** Menos trechos por pergunta (`BULA_TOP_K`) reduzem o tempo de leitura, mas mudam a qualidade e
   precisam passar pela avaliação de novo.
3. **Réplicas da API e do Ollama** atrás do Caddy, com a fila dividida entre elas.
4. **Ingestão que atualiza a produção.** Hoje o workflow semanal só valida o pipeline em fixtures; o índice de
   produção vem do build da imagem.
5. **Orquestrador de pipelines** (Airflow, Prefect) só quando houver várias fontes e dependências entre tarefas. Com
   uma fonte e um passo por semana, o GitHub Actions dá conta.
