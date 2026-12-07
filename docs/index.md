# Bula Clara

A bula do seu remédio, em linguagem simples, e a hora certa de procurar um profissional.

[Abrir o app](https://bula-clara.vercel.app){ .md-button .md-button--primary }
[Código no GitHub](https://github.com/bula-clara-unb/challenge_2_bula-clara){ .md-button }

!!! warning "Não substitui médico ou farmacêutico"
    O Bula Clara é um projeto acadêmico (UnB, Sistemas de Machine Learning, 2026/2). Ele explica o que está na bula
    oficial e diz quando falar com um profissional, mas não diagnostica nem indica tratamento. Em emergência, ligue
    para o SAMU (192) ou para o Disque-Intoxicação (0800 722 6001).

## A pergunta do projeto

Bula é difícil de ler: letra pequena, termos técnicos e informação espalhada em várias seções. Quem mais precisa dela,
como idosos e pessoas que tomam vários remédios, é justamente quem mais tem dificuldade. O projeto partiu desta
pergunta:

> Como a IA pode ajudar pessoas a compreender as bulas dos seus medicamentos e a identificar riscos de uso e de
> interação, para que decidam com mais segurança quando e como procurar um profissional de saúde?

A decisão que o app apoia é uma só: *"posso usar este medicamento do jeito que pretendo, junto com os outros que uso,
ou preciso falar com um profissional antes?"*. Mais contexto em [Definições](definicoes.md).

## Em números

| | |
|---|---|
| Bulas oficiais da ANVISA na base | **54** (1.164 trechos) |
| Agentes no pipeline | **6**, e só um deles usa LLM |
| Perguntas perigosas tratadas do jeito certo | **100%** |
| Interações entre remédios | recall **94,4%**, precisão **100%** |
| Fidelidade da resposta à bula | **57,3% → 83,2%** com o LoRA do grupo |

O 83,2% foi medido no Colab, com o adaptador LoRA aplicado pelo `transformers`. A versão quantizada (GGUF) que roda em
produção não passou pela mesma suíte. Os detalhes de cada número estão no [relatório](relatorio.md) e na
[avaliação](avaliacao.md).

## Mapa do site

| Seção | O que tem |
|---|---|
| [Como rodar](como-rodar.md) | Instalação, comandos e o frontend, direto dos READMEs |
| [Visão do projeto](definicoes.md) | Definições, [ética e LGPD](etica.md) e o [relatório final](relatorio.md) |
| [Arquitetura](arquitetura.md) | Diagramas, os seis agentes, [system design](system-design.md), base de bulas e ingestão |
| [Modelo e IA](treino-lora.md) | Treino do LoRA e [avaliação](avaliacao.md) |
| [Produção e operação](docker.md) | Docker, VM na Azure, CI/CD |
| [App e Design System](design-system.md) | App web, componentes, acessibilidade e o <a href="storybook/">Storybook</a> |
| [Pesquisa com usuários](teste-usabilidade.md) | Teste de uso com 6 pessoas |
