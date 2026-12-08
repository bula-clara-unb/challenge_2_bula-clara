# Site de documentação no GitHub Pages (#110)

## Objetivo

Juntar toda a documentação do Bula Clara num site navegável no GitHub Pages: visão do projeto, arquitetura com
diagramas, system design, modelo e avaliação, produção, app web, design system (com o Storybook) e pesquisa com
usuários. O site é gerado a partir da `main` e publicado nos dois repositórios: o nosso
(`bula-clara-unb/challenge_2_bula-clara`) e o de entrega dos professores
(`unb-Sistemas-de-Machine-learning/Challenge2_claudinho`).

## Decisões

| Decisão | Escolha | Por quê |
|---|---|---|
| Ferramenta | MkDocs Material | Python, como o backend. Lê os `.md` que já existem, tem busca em português, modo escuro e Mermaid nativo |
| Fonte do conteúdo | A própria pasta `docs/` (`docs_dir: docs`) | Nada é copiado. Quem edita um `.md` atualiza o site no próximo merge |
| Diagramas | Mermaid dentro dos `.md` | Versionados como texto; o GitHub também desenha ao abrir o arquivo; o Material desenha no tema claro e escuro |
| Design system | Página do site + Storybook publicado em `/storybook/` | O Storybook já tem componentes, tokens e padrões interativos |
| Onde publica | Nos dois repositórios, pelo mesmo workflow | Igual ao CD: o workflow publica no repositório onde roda |
| Fica de fora | `docs/superpowers/` e `docs/apresentacao.md` | Planos de trabalho e roteiro de fala não documentam o sistema |

## Menu

| Seção | Páginas |
|---|---|
| Início | `index.md` *(nova)*, `como-rodar.md` *(nova)* |
| Visão do projeto | `definicoes.md`, `etica.md`, `relatorio.md` |
| Arquitetura | `arquitetura.md` *(nova)*, `system-design.md` *(nova)*, `base-bulas.md`, `pipeline-ingestao.md` |
| Modelo e IA | `treino-lora.md`, `avaliacao.md` |
| Produção e operação | `docker.md` |
| App e Design System | `app-web.md`, `design-system.md`, `adr/0001-arquitetura-do-design-system.md`, `acessibilidade/checklist-manual.md`, link para `storybook/` |
| Pesquisa com usuários | `teste-usabilidade.md` |

O resultado base × LoRA (`resultados/base_vs_lora_2026-12-07.md`) fica fora de `docs/`. A página `avaliacao.md`
ganha um link para ele no GitHub (pelo hook de links, abaixo), sem copiar o arquivo.

## Páginas novas

**`docs/index.md`.** O que é o Bula Clara, a pergunta central do projeto, o link do app
(`https://bula-clara.vercel.app`), os números principais (54 bulas, 6 agentes, segurança 100%, fidelidade com o LoRA
83,2%, com a nota "medido no Colab com o adaptador; a versão quantizada em produção não foi medida na mesma suíte"), o aviso de que não substitui médico ou farmacêutico, e um mapa curto das seções.

**`docs/como-rodar.md`.** Traz o `README.md` da raiz e o `frontend/README.md` sem copiar o texto: a página tem dois
marcadores (`<!-- incluir: README.md -->` e `<!-- incluir: frontend/README.md -->`) que o hook troca pelo conteúdo do
arquivo no build. O hook faz a inclusão (e não o `pymdownx.snippets`) porque precisa corrigir os links do README, que
são relativos à raiz: `docs/x.md` vira `x.md`, `frontend/README.md` vira a âncora da seção do frontend, e o resto vai
para o GitHub. O título `#` de cada README vira `##`.

**`docs/arquitetura.md`.** Os diagramas 1 a 4 (abaixo), cada um com um parágrafo explicando o que mostra, e uma tabela
dos seis agentes: o que cada um faz e qual modelo usa (regex, `difflib`, embeddings
`paraphrase-multilingual-MiniLM-L12-v2` + ChromaDB, busca determinística, Qwen2.5-1.5B-Instruct + LoRA, regras).
Foto (Tesseract) e voz (faster-whisper `small`) entram antes do Identificador.

**`docs/system-design.md`.** Texto e tabelas, sem diagrama novo:
- requisitos funcionais e não funcionais (latência, privacidade, custo, acessibilidade), com as metas do
  `definicoes.md`;
- capacidade medida: VM `Standard_B2ls_v2` (2 vCPUs, 4 GiB, sem GPU), `OLLAMA_NUM_PARALLEL=1`, de 6 a 40 s por
  resposta em produção (medição de 07/12, poucas perguntas);
- decisões e alternativas descartadas, linkando o relatório;
- pontos únicos de falha (uma VM só, sem réplica);
- o que mudaria para escalar: GPU, réplicas da API, fila para o LLM, orquestrador para a ingestão.

O que não foi medido aparece como "não medido". Nenhum número novo é inventado.

## Diagramas

| # | Diagrama | Tipo Mermaid | Página |
|---|---|---|---|
| 1 | Contexto (C4 nível 1): pessoa, app, Bula Clara, Bulário e Dados Abertos da ANVISA, encaminhamento a farmacêutico, SAMU e CVV | `flowchart` | `arquitetura.md` |
| 2 | Contêineres e implantação: celular, Vercel, VM na Azure (Caddy, API, Ollama), rede interna sem saída, GHCR | `flowchart` com `subgraph` | `arquitetura.md` |
| 3 | Os seis agentes, com foto e voz entrando antes do Identificador e as saídas de bloqueio do Segurança pré | `flowchart` | `arquitetura.md` |
| 4 | Uma pergunta do começo ao fim: navegador → API → agentes → ChromaDB → Ollama → resposta | `sequenceDiagram` | `arquitetura.md` |
| 5 | Ingestão: PDF → 9 seções da RDC 47/2009 → trechos → embeddings → ChromaDB, com delta por SHA-256 e quarentena. O índice de produção é montado no build da imagem, a partir das bulas do git; o workflow semanal roda por padrão em `tests/fixtures` e não atualiza a produção | `flowchart` | `pipeline-ingestao.md` |
| 6 | Ciclo do modelo: dataset → treino LoRA no Colab → avaliação base × LoRA → GGUF → Release → imagem do Ollama → produção. Treino, avaliação e Release são manuais (Colab); só o build da imagem e o deploy são automáticos | `flowchart` | `treino-lora.md` |
| 7 | CI/CD: os workflows e seus gatilhos (CI, Imagens e deploy, Ingestão Incremental, Produção no ar e o novo Docs) | `flowchart` | `docker.md` |
| 8 | Design system em camadas: tokens → `@bula-clara/ui` → app web, e o Storybook | `flowchart` | `design-system.md` |

Os diagramas 5 a 8 entram numa seção nova no topo da página que já existe. O resto do texto dessas páginas não muda.
Os diagramas refletem o código e a configuração atuais (agentes em `bula_clara/agentes/`, `deploy/compose.prod.yml`,
`.github/workflows/`, `docker/`); nada que não exista entra neles.

## Arquivos

- `mkdocs.yml` (raiz): tema Material em `pt-BR`, busca em português, alternância claro/escuro, `pymdownx.superfences`
  com Mermaid, o menu acima, `exclude_docs` com `superpowers/` e `apresentacao.md`, `validation` com `omitted_files: warn` e `links` em `warn`
  (para o `--strict` falhar com página fora do menu ou link quebrado), `repo_url` e `site_url` lidos do ambiente
  (`!ENV`), com o nosso repositório como padrão.
- `requirements-docs.txt`: `mkdocs` (`>=1.6,<2`) e `mkdocs-material` com versões fixadas. Separado dos outros requirements, não entra nas imagens.
- `scripts/mkdocs_links.py`: hook do MkDocs que faz a inclusão dos READMEs em `como-rodar.md` e troca, pelo arquivo no GitHub do repositório do build
  (`https://github.com/$GITHUB_REPOSITORY/blob/main/...`), os links relativos que saem de `docs/` (hoje só
  `../notebooks/treino_colab.ipynb`) e os que apontam para páginas excluídas do site (`apresentacao.md`, `superpowers/`;
  hoje nenhum). Sem a variável, usa o nosso repositório. Os `.md` não mudam.
- `.github/workflows/docs.yml`:
  - job `build`: em PR para `dev` e `main`, em push na `main` e à mão. Instala `requirements-docs.txt`, roda
    `mkdocs build --strict`, faz o build do Storybook (`pnpm build-storybook`, com o mesmo setup de Node, pnpm e
    `--frozen-lockfile` do `ci.yml`) e copia para `site/storybook/`. Em push na `main`, usa `actions/configure-pages`
    e passa o `base_url` dele como `SITE_URL`, em vez de montar o endereço à mão. Sobe o `site/` como artefato do Pages.
  - job `deploy`: só em push na `main` (e à mão). `actions/deploy-pages`, ambiente `github-pages`, permissões
    `pages: write` e `id-token: write`.
- As 3 páginas novas e as seções de diagrama em `pipeline-ingestao.md`, `treino-lora.md`, `docker.md` e
  `design-system.md`.

## Endereços

Os dois repositórios são públicos, então o Pages funciona nos dois. O `site_url` vem do `actions/configure-pages`:
- nosso: `https://bula-clara-unb.github.io/challenge_2_bula-clara/`
- professores: `https://unb-sistemas-de-machine-learning.github.io/Challenge2_claudinho/`

## Verificação

1. `mkdocs build --strict` passa localmente (link quebrado ou página fora do menu falha).
2. `mkdocs serve` local: abrir no Chrome as páginas com diagramas, conferir que o Mermaid desenha no tema claro e no
   escuro, que a busca acha "LoRA" e que o link do Storybook abre o Storybook gerado.
3. O job `build` do workflow passa no PR.
4. A lista de arquivos do commit é mostrada ao usuário antes de commitar.

## Publicação

Só com autorização do usuário, nesta ordem (o `deploy-pages` falha se o Pages não estiver habilitado, e um run
vermelho apareceria também no repositório dos professores):
1. Habilitar o Pages com a fonte "GitHub Actions" nos dois repositórios. Isso sozinho não publica nada.
2. Merge do PR na `dev` e da `dev` na `main` (o deploy roda no nosso repositório).
3. `git push entrega main`, como nas outras entregas (o deploy roda no dos professores).
4. Conferir os dois sites no ar.

## Correções pontuais nas páginas existentes

O site é público, então afirmações que já sabemos estar desatualizadas são corrigidas (poucas linhas, não reescrita):
- `docker.md`: "enquanto o GGUF não existe, o `qwen2.5:1.5b` base" passa a dizer que o LoRA está em produção desde
  07/12 (#105, #106).
- `docker.md`: o passo que diz que os números do relatório vêm de uma medição com `BULA_LLM=ollama` passa a dizer
  que a avaliação foi feita no Colab com o adaptador (transformers) e que a versão quantizada não foi medida na mesma
  suíte.

## Fora do escopo

- Reescrever o conteúdo das páginas que já existem, além das seções de diagrama e das correções acima.
- Domínio próprio.
- Versões do site por release.
- Tradução para outro idioma.

---

## Revisão 2 (07/12): páginas do estado atual e diagramas detalhados

Depois de ver o site, o usuário apontou dois problemas: as páginas eram as specs de trabalho (com #issue, status,
fases, checklists e "fora desta spec", e números que já mudaram), e os diagramas estavam resumidos demais, sem
detalhe técnico. Esta revisão substitui as seções **Menu**, **Diagramas** e **Fora do escopo** acima.

### Regra das páginas do site

- Descrevem o sistema **como ele está hoje**, escritas a partir do código e da configuração (não das specs).
- Sem referência a issue ou PR, sem status, fase, checklist, data de tarefa ou "fora desta spec".
- Todo número vem do código, da configuração ou de um arquivo de resultado do repositório; o que não foi medido
  aparece como "não medido".
- As specs originais (`app-web.md`, `docker.md`, `design-system.md`, `base-bulas.md`, `pipeline-ingestao.md`,
  `treino-lora.md`, `avaliacao.md`, `acessibilidade/`) continuam no repositório como histórico e saem do site
  (`exclude_docs`). Link para elas a partir de uma página do site vira link para o GitHub (hook).
- Entregas da disciplina entram como estão: `definicoes.md`, `etica.md`, `relatorio.md`, `teste-usabilidade.md` e
  o ADR do design system.
- As seções de diagrama que a primeira versão pôs em `pipeline-ingestao.md`, `treino-lora.md`, `docker.md` e
  `design-system.md` saem de lá: os diagramas, mais detalhados, vão para as páginas novas. As duas correções do
  `docker.md` e o status "aprovado" do `design-system.md` ficam.

### Menu

| Seção | Páginas |
|---|---|
| Início | `index.md`, `como-rodar.md` (reescrita do zero, sem incluir os READMEs) |
| Arquitetura | `arquitetura.md` (visão geral), `api.md`, `agentes.md`, `foto-e-voz.md`, `bulas-e-ingestao.md`, `system-design.md` |
| Modelo | `modelo.md`, `metricas.md` |
| Produção | `infraestrutura.md`, `seguranca.md` |
| Frontend | `frontend.md` (com link para o Storybook) |
| Entregas | `definicoes.md`, `etica.md`, `relatorio.md`, `teste-usabilidade.md`, `adr/0001-arquitetura-do-design-system.md` |

### Conteúdo e diagramas de cada página

| Página | Conteúdo | Diagramas |
|---|---|---|
| `arquitetura.md` | Contexto, contêineres, mapa do código (`bula_clara/`, `frontend/`, `docker/`, `deploy/`) e links | Contexto; contêineres com protocolo, porta e rede em cada seta (HTTPS 443, `:8000`, `:11434`, `172.28.0.0/24`) |
| `api.md` | Tabela de rotas (método, entrada, limites, saída, se passa pela fila), códigos de erro, cadeia de middlewares, fila e limite por IP, contrato da resposta (4 tipos) | Caminho de um pedido pelas camadas (Caddy → CORS → log → limite por IP → limite do corpo → `no-store` → rota → fila); fila como diagrama de estados; contrato como diagrama de classes |
| `agentes.md` | A `Consulta` (blackboard) e o que cada agente lê e escreve, com regras, limiares e números (cutoff 0,8, confiança 0,9, `TOP_K` 4, até 4 trechos no prompt, 220 tokens, padrões de segurança) | Pipeline com campos da `Consulta`; decisão do Segurança pré (ordem das regras); checagens do Segurança pós; sequência completa de uma pergunta com interação |
| `foto-e-voz.md` | OCR (pré-processamento, 4 variantes, `--psm 11`, destaque, rotação, confiança ≥ 0,8) e Whisper (`small` int8, VAD, vocabulário no prompt, 60 s / 2 MB), confirmação no app, resultados medidos | Fluxo do OCR; fluxo da voz; sequência foto → confirmação → `/perguntar` |
| `bulas-e-ingestao.md` | As 9 seções da RDC 47/2009, segmentação (1.200 caracteres, 150 de sobreposição), procedência, manifesto com SHA-256, quarentena (< 8 seções, duplicado), embeddings e ChromaDB (cosseno), índice montado no build | Fluxo da ingestão com delta e quarentena; estrutura de um trecho e do manifesto |
| `system-design.md` | A página atual, com links para as novas | — |
| `modelo.md` | Qwen2.5-1.5B-Instruct, prompt (sistema, few-shot, instrução final), dataset (4 tipos), hiperparâmetros do LoRA, exportação para GGUF Q4_K_M, Modelfile, variáveis do Ollama | Ciclo do modelo (manual × automático); montagem do prompt |
| `metricas.md` | Definição de cada métrica (como o `scripts/avaliar.py` calcula), conjunto de perguntas, resultados base × LoRA nos três modos, interações, foto e voz | Como a avaliação roda (perguntas → 3 modos → métricas) |
| `infraestrutura.md` | VM, redes, IPs, volumes, `tmpfs`, limites de memória, healthchecks, proteções dos contêineres, estágios das imagens, CI/CD, deploy com rollback pelo digest, monitoramento, custo | Implantação na VM; estágios de build das duas imagens; workflows e gatilhos; sequência do deploy com rollback |
| `seguranca.md` | Controles por camada: navegador (CSP, Permissions-Policy, armazenamento), Vercel, VM (ufw, SSH, fail2ban, atualizações), Caddy, API, contêineres, cadeia de suprimentos (digests, `--require-hashes`, Trivy, SHA-256 do GGUF), privacidade | Camadas de defesa |
| `frontend.md` | Pacotes do monorepo, rotas, carregamento sob demanda e orçamento de JS, cliente da API (tempos máximos, erros, zod), estado e armazenamento, PWA (cache só do shell), foto e voz no navegador, design system (tokens, temas, componentes), acessibilidade, testes, capturas das telas | Pacotes; rotas e telas; fluxo de dados do app |

Os diagramas seguem as regras de Mermaid do plano (sem `1)` em rótulos, destaque só com borda, layouts verticais).

### Fora do escopo

- Mudar o conteúdo das entregas (`definicoes`, `etica`, `relatorio`, `teste-usabilidade`, ADR).
- Apagar as specs originais.
- Domínio próprio, versões do site por release, tradução.
