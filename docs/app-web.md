# App web do Bula Clara (frente 2)

Esta spec descreve o app que a pessoa usa: o PWA em `frontend/apps/web`, montado com o design system da #25, e o mínimo de backend que ele precisa para funcionar de ponta a ponta. Ela continua a `docs/design-system.md`, que deixou o app "para a próxima spec", e não repete o que já está decidido lá. Quando as duas falarem do mesmo assunto, a do design system vale para componentes, tokens e textos, e esta vale para telas, rotas, estado, dados e o contrato com a API.

O design system já está na `dev` (PR #30), com os pacotes `@bula-clara/tokens` e `@bula-clara/ui`, as páginas de Padrões e a página Conteúdo e voz/Textos da interface.

## Como o trabalho se divide

O app já nasce falando com a API de verdade, sem uma fase de dados de exemplo no meio. Primeiro sai um **esqueleto que funciona de ponta a ponta**, num PR só, feito em três etapas, nesta ordem. Cada etapa é um bloco de commits que termina com os testes dela passando, para a revisão poder ir commit por commit:

1. **Backend básico:** o `/perguntar` passa a devolver a resposta em partes (o contrato desta spec), com o essencial da #34, a correção da #26, uma ficha mínima do remédio e um jeito de rodar a API sem baixar modelo nem bula. Fecha a #23.
2. **Base do app:** `TopBar` e `TextSizeButton` no `packages/ui`, o `apps/web` com Moldura, rotas, A+, contraste, a faixa de teste, o cliente da API, o job `web` no CI e o README de como rodar.
3. **Fluxo principal:** as telas Perguntar e Resposta completas, a Emergência, o Bloqueio, o "não consegui responder" e o erro do envio. Emergência e bloqueio entram aqui, e não depois, porque um app que pode receber `tipo: emergencia` tem que mostrar isso direito desde o primeiro dia.

O esqueleto tem uma issue própria, a #36, que junta as três etapas e aponta para a #23 e a #34.

Com o esqueleto na `dev`, **o grupo faz o resto das telas**, cada uma com a sua issue: Ficha, Foto, Voz, Meus remédios, Sobre, PWA e sem conexão. Cada issue diz como trabalhar antes de o backend dela existir (Storybook e Playwright com uma resposta gravada).

**O app não vai ao ar** até a #34 estar fechada inteira e a hospedagem da #29 estar decidida. Até lá, ele roda localmente.

## Decisões tomadas

| Tema | Decisão |
|---|---|
| Stack | A da spec do design system: Vite, React, TypeScript strict, React Router, TanStack Query e vite-plugin-pwa. O app usa só `@bula-clara/ui` e `@bula-clara/tokens` |
| Dados | As funções de `src/dados/` chamam a API de verdade em `/api`. O proxy do Vite (dev e preview) tira o `/api` e manda para o FastAPI na porta 8000 |
| Contrato | Os modelos Pydantic de `bula_clara/contrato.py` e os schemas zod de `src/dados/contrato.ts` descrevem o mesmo formato. As respostas gravadas dos cenários passam pelos dois, então se um lado mudar, o CI quebra. Gerar o cliente a partir do OpenAPI fica para depois |
| Rodar sem nada pesado | As 4 bulas de exemplo de `tests/fixtures`, o LLM `mock` e o TF-IDF. A API sobe em segundos, sem baixar modelo |
| Faixa de teste | Aparece sempre que o `/saude` não confirmar LLM de verdade e bulas reais |
| Rotas | `/`, `/resposta`, `/remedio`, `/meus-remedios` e `/sobre`. Nenhum nome de remédio na URL do app |
| Voltar | Cada resposta vira um passo no histórico. As respostas ficam só na memória da página |
| Foto e voz | Abrem por cima da tela atual, sem rota própria. Só o "sim" da confirmação manda a pergunta. Até a #24, o `InputDock` aparece sem os botões de câmera e microfone |
| A+ e contraste | A+ no topo de toda tela (100, 120 e 140%). Alto contraste em Sobre. Os dois ficam no `localStorage`, sem pedir consentimento, porque são preferência de leitura e não dado de saúde |
| Funcionamento interno | O `DemoTrace` só aparece quando a resposta traz `trace` (API com `BULA_DEBUG=1`) **e** o app roda em `pnpm dev` |
| Testes | Vitest para a lógica de cada tela; Playwright com axe em cada tela e cenário, contra o build, com respostas gravadas; e um teste de ponta a ponta contra a API de verdade |

## Regras que valem para todas as telas

Estas regras são o motivo de esta spec existir. Quem implementa uma tela segue todas, e a revisão do PR confere cada uma.

1. **Só componentes do design system.** A tela monta componentes de `@bula-clara/ui` e usa classes Tailwind só com tokens (`p-4`, `text-corpo`, `bg-surface-info`). Nada de cor, tamanho de fonte ou sombra solta. Se faltar um componente, ele entra em `packages/ui` antes da tela que o usa, com teste, story e página.
2. **O visual aprovado manda.** A referência de cada tela é a tela do canvas e a página de Padrões indicadas na issue. Quando as duas divergirem, a página de Padrões vale, porque ela já tem as correções que o grupo aprovou (as diferenças estão listadas no plano 3, em `docs/superpowers/plans/2026-11-26-design-system-3-dominio.md`).
3. **Textos exatos.** Os textos fixos são os da página Conteúdo e voz/Textos da interface do Storybook. Não reescreva, não encurte e não "melhore". Texto novo entra primeiro nessa página, com o índice de Flesch de 50 ou mais.
4. **A interface não escreve texto de segurança.** Emergência, bloqueio por dose, grupo especial, avisos e aviso legal vêm sempre do backend. A tela só escolhe o componente e cuida do layout. Ver `docs/etica.md`.
5. **Nenhum dado de saúde fora da memória da página.** Nada de nome de remédio na URL, no título da aba ou no `localStorage` (a não ser a lista, com consentimento). As respostas nunca são salvas.
6. **Foco e anúncios.** Ao trocar de tela, o foco vai para o título principal (`h1`) dela. Quando a resposta chega, o foco vai para a frase-resposta. Só o `LoadingStatus` usa `aria-live`.
7. **Cada tela funciona** em 320px de largura sem rolagem lateral, no A+ 140%, no alto contraste e só com teclado.
8. **Texto de fora é sempre texto.** O que vem da API (e, dentro dela, da LLM) aparece como texto do React, nunca como HTML: nada de `dangerouslySetInnerHTML`, `innerHTML` ou Markdown renderizado como HTML. Ver a seção Segurança.

## Estrutura

```
frontend/apps/web/
├── index.html
├── vite.config.ts                 PWA (só o shell), alias e o proxy de /api (dev e preview)
├── playwright.config.ts           as telas, contra o build, com /api interceptado
├── playwright.ponta-a-ponta.config.ts   sobe a API com as bulas de exemplo e o preview
├── e2e/
│   ├── cenarios/                  as respostas gravadas, uma por cenário (JSON)
│   ├── <tela>.spec.ts             um arquivo por tela
│   └── ponta-a-ponta/             o fluxo contra a API de verdade
└── src/
    ├── main.tsx                   React Router, RouterProvider do React Aria, QueryClient
    ├── App.tsx                    as rotas
    ├── moldura/
    │   └── Moldura.tsx            SkipLink, TopBar, EmergencyBar, faixa de teste, <main>, região dos Toasts
    ├── rotas/                     uma pasta por tela: Perguntar, Resposta, Remedio, MeusRemedios, Sobre
    │   └── <Tela>/<Tela>.tsx, <Tela>.test.tsx
    ├── dados/
    │   ├── contrato.ts            os schemas zod e os tipos que saem deles
    │   ├── cliente.ts             fetch com tempo máximo, cancelamento e validação
    │   └── index.ts               saude, perguntar, buscarFicha, listarRemedios, lerCaixa, transcrever
    └── estado/
        ├── listaDeRemedios.ts     sessionStorage, ou localStorage com consentimento
        ├── preferencias.ts        A+ e contraste
        └── respostas.ts           as respostas da sessão, só em memória

bula_clara/
├── contrato.py                    os modelos Pydantic e montar_resposta(consulta)
└── api.py                         os endpoints usando os modelos
scripts/
├── dados_de_exemplo.py            gera os dados a partir de tests/fixtures
├── gravar_cenarios.py             grava as respostas dos cenários a partir da API
└── exportar_openapi.py            escreve o OpenAPI em JSON sem subir servidor
```

## Moldura

A `Moldura` envolve todas as telas e monta o que o canvas repete:

| Tela | Faixa de emergência | Topo | Caixa de pergunta (`InputDock`) |
|---|---|---|---|
| Perguntar (`/`) | sim | "Bula Clara" e A+ | caixa e navegação |
| Resposta (`/resposta`) | sim | "Bula Clara" e A+ | caixa ("Outra pergunta…") e navegação |
| Resposta, em emergência | **não** (o cartão já é a emergência) | "Bula Clara" e A+ | não |
| Resposta, em bloqueio | sim | "Bula Clara" e A+ | não (o `SafetyNotice` tem "Fazer outra pergunta") |
| Ficha (`/remedio`) | sim | "Voltar" e A+ | não |
| Meus remédios | sim | "Bula Clara" e A+ | só a navegação |
| Sobre | sim | "Bula Clara" e A+ | só a navegação |

**Dois componentes da moldura ainda não existem no design system** e entram primeiro em `packages/ui`, com teste, story com axe e página, na etapa da base do app (regra 1):

- **`TopBar`:** a barra do topo, com o nome "Bula Clara" ou o "Voltar" (que é um `Button` discreto com a seta, como na página Padrões/Ficha do remédio) à esquerda e o controle de texto à direita.
- **`TextSizeButton`:** o botão "A+", que alterna 100, 120 e 140% e volta a 100%. O nome acessível segue o canvas, "Aumentar o texto", e nunca "A mais". O tamanho atual é anunciado junto ("Aumentar o texto, agora em 120%"). Em 140%, o próximo toque volta ao normal, e o nome muda para "Voltar o texto ao tamanho normal". A área de toque é de 48px, como a do `IconButton`.

Na mesma etapa, o `InputDock` passa a aceitar `onAbrirCamera` e `onGravar` opcionais: sem a função, o botão não aparece. Assim o app não mostra botão que não funciona antes da #24.

**As telas do grupo, enquanto não existem.** A barra de navegação do `InputDock` sempre mostra Perguntar, Meus remédios e Sobre, então o esqueleto já cria `/meus-remedios` e `/sobre` só com a Moldura e o título (`h1`), que já são textos do design system. Nada de "em construção" ou outro texto novo. A Resposta do esqueleto mostra as citações `[n]` no texto, mas ainda sem o `SourceChip`, que exige uma ação: ele entra junto com a tela da Ficha.

O conteúdo de cada tela vai num `<main id="conteudo">`, e o `SkipLink` leva até ele. O título da aba é fixo por tela ("Bula Clara · Resposta") e nunca leva nome de remédio.

**Faixa de teste.** Logo abaixo do topo e da faixa de emergência, toda tela mostra um `Alert` de tom informativo dizendo que as respostas vêm de um modo de teste e não servem como orientação. A faixa só some quando o `/saude` confirma as duas coisas: LLM de verdade (`llm` diferente de `mock`) e bulas reais (`dados_de_exemplo: false`). Se o `/saude` falhar ou ainda estiver carregando, a faixa aparece. O texto exato entra na página Textos da interface na etapa da base, com Flesch de 50 ou mais (regra 3).

## Backend básico

É a primeira etapa. Ela faz o mínimo para o app funcionar, sem mexer no que a avaliação (#7) e o CLI usam: o `Orquestrador.responder()` continua devolvendo o mesmo dicionário de hoje. O formato novo é montado por fora, a partir da `Consulta` que o pipeline já preenche.

**`bula_clara/contrato.py`** tem os modelos Pydantic da seção Contrato e a função `montar_resposta(consulta) -> Resposta`:

- **Emergência e bloqueio.** Os textos continuam no `seguranca.py`, mas passam a ser estruturados: `titulo`, `mensagem`, `contatos` em ordem e `enquanto_espera`, quando há. Eles são os textos das telas aprovadas, que já estão no design system (os exemplos de `EmergencyCard`, `SafetyNotice` e `DisclaimerFooter`, e a página Textos da interface): sem emoji, com linguagem neutra, como a #23 pede. Na intoxicação, o título é "Isso pode ser uma emergência", os contatos são SAMU (192) e Disque-Intoxicação (0800 722 6001), e o `enquanto_espera` é "Enquanto espera" / "Não provoque vômito sem orientação.". Na autolesão, o título é "Ligue agora para o CVV", e os contatos são CVV (188), SAMU (192) e Disque-Intoxicação, nessa ordem, sem `enquanto_espera`. O Disque-Intoxicação continua ali, como no `seguranca.py` de hoje e na #23, porque quem fala em se matar pode já ter tomado remédio demais. O exemplo do design system, que tinha só CVV e SAMU, é atualizado junto, e a mensagem ganha a frase "Se tomou remédio demais, ligue também para o Disque-Intoxicação.". O texto de saída antigo, que o CLI e a avaliação usam, passa a ser montado a partir desses mesmos textos, então existe uma fonte só. Quem revisa o PR é a mariapinaclara, que escreveu as regras atuais do `seguranca.py`, então ela confere esses textos com atenção.
- **Sem resposta.** Sai dos dois casos que o `seguranca_pos` já detecta (remédio não identificado e sem trecho na bula) e de quando a própria LLM responde que não achou a informação (o texto começa com "Não encontrei", comparado sem acento e sem diferença de maiúscula), que vira `sem_informacao` em vez de uma resposta normal com essa frase como manchete. Uma resposta vazia da LLM também vira `sem_informacao`. A exceção é quando o agente de interações achou frase na bula: aí a resposta é normal, com a frase da LLM como manchete e as interações logo abaixo, porque um aviso de interação nunca pode sumir.
- **Resposta normal.**
  - `frase_resposta` é a primeira frase do texto da LLM, e `explicacao` é o resto. A separação respeita números decimais ("2,5 mg") e mantém a citação `[n]` junto da frase que ela acompanha. Se o texto tiver uma frase só, a explicação fica vazia, e a tela esconde essa camada.
  - `avisos` traz os alertas do `seguranca_pos` (dose não confirmada na bula, afirmação não encontrada) e o aviso do identificador quando ele reconhece o remédio com dúvida ("Entendi que você está falando de: … Se não for isso, me corrija."). Eles ficam junto da frase-resposta, porque a dose duvidosa pode estar justamente nela. O aviso de interação não entra aqui, porque já aparece no bloco de interação.
  - `interacoes` tem um item por par de remédios, sem repetir A→B e B→A, com a `secao` de onde veio a frase. Os pares em que a bula não fala da combinação (`secao: null`) só entram quando envolvem um remédio da pergunta. Isso evita listar todas as combinações de uma lista grande.
  - `trechos` leva o número da seção (1 a 9), e `considerados_da_lista` são os remédios da lista da pessoa que o identificador reconheceu, além dos da pergunta.
  - `passos` é escrito pelo backend a partir do que aconteceu, no estilo da tela aprovada ("Identificamos: losartana e ibuprofeno.", "Lemos a seção 4 das duas bulas.", "Checamos se uma bula fala da outra.", "Conferimos as regras de segurança.").
  - `bulas[].versao` fica `null` até a #22 trazer a data.
  - `trace` só sai com `BULA_DEBUG=1`.

**Endpoints:**

| Endpoint | O que devolve |
|---|---|
| `GET /saude` | `{ ok, llm, dados_de_exemplo, aviso_legal, contatos_de_emergencia }`. Os contatos (SAMU, Disque-Intoxicação e CVV, nessa ordem) são os que a tela Sobre mostra. O `dados_de_exemplo` é `true` quando a pasta de dados tem o marcador que o `dados_de_exemplo.py` cria |
| `POST /perguntar` | o contrato (`response_model`). Recebe só `pergunta` (até 500 caracteres) e `medicamentos_em_uso` (até 20 nomes de até 80 caracteres). O campo `modo` deixa de existir na API, e qualquer campo a mais é recusado com 422 (`extra="forbid"`) |
| `GET /medicamentos` | `[{ id, nome }]` |
| `GET /medicamentos/{id}` | a ficha mínima: as seções que existem nos trechos, na ordem da RDC 47/2009, com `versao: null`. A #22 completa com a data da bula |

Toda resposta sai com `Cache-Control: no-store`, e o `/docs` só aparece com `BULA_DEBUG=1`. Os uploads, o limite por IP e o `/falar` continuam na #34, que fica aberta. O `scripts/exportar_openapi.py` escreve o `app.openapi()` em JSON, como a #23 pede.

**Dados de exemplo.** O `scripts/dados_de_exemplo.py` gera o `chunks.jsonl` a partir das bulas de `tests/fixtures` numa pasta própria e põe nela o marcador de dados de exemplo. Com `BULA_DADOS` apontando para essa pasta, `BULA_LLM=mock` e `BULA_RECUPERADOR=tfidf`, a API sobe só com as dependências do CI mais o uvicorn, e cada pergunta leva milissegundos (testado em 30/11/2026). As respostas são de mentira, e é para isso que a faixa de teste existe.

**Testes (pytest):** uma pergunta por `tipo`; a dose inventada voltando com `avisos`; a recusa do `modo` e dos tamanhos acima do limite; o `no-store`; a ficha mínima; "quantos comprimidos tem na caixa?" sem bloqueio (#26); e as respostas gravadas dos cenários validando contra os modelos e batendo com o que a API gera hoje.

## Contrato

Os mesmos campos dos dois lados, em `snake_case`, com o nome do backend. Três cuidados:

- **O campo `tipo` separa as variantes.** É o discriminador da união: `Field(discriminator="tipo")` no Pydantic e `z.discriminatedUnion('tipo', …)` no zod. A tela escolhe o que mostrar por `tipo`, nunca por `categoria_risco` sozinha.
- **As telas convertem para as props dos componentes** (por exemplo, `duracao_ms` vira `duracaoMs` do `DemoTrace`) num lugar só, ao montar cada componente.
- **As regras dos componentes valem no contrato.** A união de `Interacao` é a mesma que o `InteractionCallout` exige, então um dado que o componente recusaria não passa nem na validação.

Os tipos, como ficam no TypeScript (o zod de `contrato.ts` gera exatamente estes):

```ts
export type CategoriaRisco = 'emergencia' | 'alteracao_dose' | 'grupo_especial' | null;

export interface Saude {
  ok: boolean;
  llm: string;               // "mock", "ollama", "hf"
  dados_de_exemplo: boolean;
  aviso_legal: string;       // o mesmo das respostas, para as telas de erro
  contatos_de_emergencia: Contato[];  // SAMU, Disque-Intoxicação e CVV, para a tela Sobre
}

export interface PerguntaEnviada {
  pergunta: string;          // até 500 caracteres
  medicamentos_em_uso: string[];  // até 20
}

/** Um contato de emergência, na ordem de prioridade. O app nunca reordena. */
export interface Contato {
  numero: string;          // "192", "188", "08007226001"
  nome: string;            // "SAMU", "CVV", "Disque-Intoxicação"
  detalhe?: string;        // "grátis, 24h"
}

export interface Trecho {
  numero: number;          // o [n] citado na explicação
  medicamento: string;     // "Losartana"
  secao: number;           // 1 a 9 (RDC 47/2009)
}

/** Mesma regra do InteractionCallout: com seção, a frase da bula é obrigatória; sem seção, não há frase. */
export type Interacao =
  | {
      remedios: [string, string];
      secao: 'contraindicacao' | 'precaucoes_interacoes';
      evidencia: { frase: string; remedio: string };
    }
  | {
      remedios: [string, string];
      secao: null;                                             // a bula não fala dessa combinação
    };

export interface BulaUsada {
  medicamento: string;
  versao: string | null;   // "03/2025", "2025-03" ou null. Nunca inventada
}

export interface Trace {
  etapas: { agente: string; duracao_ms: number; detalhe?: string }[];
  trechos?: { remedio: string; secao: string; texto: string; pontuacao?: number }[];
  ocr?: string;
}

/** Resposta normal. */
export interface RespostaNormal {
  tipo: 'resposta';
  categoria_risco: null;
  frase_resposta: string;
  explicacao: string;              // texto com as citações [n]; pode ser vazio
  avisos: string[];                // alertas do seguranca_pos, escritos pelo backend
  medicamentos: string[];          // os remédios identificados na pergunta
  considerados_da_lista: string[]; // os da lista que também entraram
  interacoes: Interacao[];         // os pares com frase achada vêm primeiro
  trechos: Trecho[];
  bulas: BulaUsada[];
  passos: string[];                // "Como chegamos nesta resposta"
  aviso_legal: string;
  trace?: Trace;                   // só com BULA_DEBUG=1
}

/** Emergência: substitui a resposta inteira. */
export interface RespostaEmergencia {
  tipo: 'emergencia';
  categoria_risco: 'emergencia';
  titulo: string;
  mensagem: string;
  contatos: Contato[];
  enquanto_espera?: { titulo: string; texto: string };
  aviso_legal: string;
}

/** Bloqueio por dose ou grupo especial. */
export interface RespostaBloqueio {
  tipo: 'bloqueio';
  categoria_risco: 'alteracao_dose' | 'grupo_especial';
  titulo: string;
  mensagem: string;
  aviso_legal: string;
}

/** O backend não identificou o remédio ou a bula não tem a informação. */
export interface RespostaSemResposta {
  tipo: 'sem_resposta';
  categoria_risco: null;
  motivo: 'remedio_nao_identificado' | 'sem_informacao';
  titulo?: string;
  mensagem: string;
  aviso_legal: string;
}

export type Resposta = RespostaNormal | RespostaEmergencia | RespostaBloqueio | RespostaSemResposta;

export interface SecaoDaFicha {
  numero: number;          // 1 a 9
  pergunta: string;        // "4. O que devo saber antes de usar?"
  texto: string;
}

export interface Ficha {
  medicamento: string;
  versao: string | null;
  secoes: SecaoDaFicha[];
}

export interface RemedioDaBase {
  id: string;              // "losartana"
  nome: string;            // "Losartana"
}
```

## Dados no app

As telas nunca montam dados por conta própria. Saúde, ficha e lista passam pelo TanStack Query (`useQuery`). A pergunta passa por `estado/respostas.ts`, que guarda cada resposta da sessão com o seu id e controla o cancelamento (ver Navegação e estado). Ler a caixa e transcrever entram com a #24.

```ts
saude(): Promise<Saude>
perguntar(entrada: PerguntaEnviada, sinal?: AbortSignal): Promise<Resposta>
buscarFicha(id: string): Promise<Ficha>
listarRemedios(): Promise<RemedioDaBase[]>
lerCaixa(foto: Blob): Promise<string | null>     // entra com a #24
transcrever(audio: Blob): Promise<string>        // entra com a #24
```

O `cliente.ts` cuida de três coisas para todas elas:

- **Validação.** Toda resposta passa pelo schema zod. Uma resposta fora do formato, ou com `tipo` desconhecido, vira o erro genérico. A tela nunca tenta adivinhar o que a API quis dizer.
- **Tempo máximo.** Uma LLM rodando na CPU pode levar dezenas de segundos, então `perguntar` espera até 90 s, e as outras até 15 s. Passou disso, cai no mesmo estado de erro, sem texto novo.
- **Cancelamento.** Se a pessoa sai da tela ou manda outra pergunta, a anterior é cancelada (`AbortController`). Enquanto uma pergunta está em andamento, o envio fica bloqueado, então um toque duplo não manda duas.

**O app não tenta adivinhar o risco pela pergunta.** A classificação de segurança tem uma fonte só, o `seguranca.py` do backend. As perguntas de exemplo da primeira visita ("Posso tomar ibuprofeno com losartana?" e as outras da página Padrões/Primeira visita) vão para a API como qualquer pergunta digitada.

## Cenários gravados

As respostas que o Playwright usa para testar cada tela ficam em `e2e/cenarios/`, uma por arquivo. Os testes interceptam `/api` e devolvem o cenário certo, então são rápidos e sempre dão o mesmo resultado.

| Cenário | O que é | De onde vem |
|---|---|---|
| `interacao` | losartana com ibuprofeno: frase-resposta, interação, explicação com citações, trechos, passos | gerado |
| `sem-interacao` | um remédio só ("Para que serve a losartana?") | gerado |
| `aviso-de-dose` | resposta com uma dose que não está na bula, com `avisos` | gerado, com uma LLM de teste que inventa a dose |
| `emergencia-intoxicacao` | SAMU e Disque-Intoxicação, com orientação de espera | gerado |
| `emergencia-autolesao` | CVV primeiro, sem orientação de espera | gerado |
| `bloqueio-dose` | `alteracao_dose` | gerado |
| `bloqueio-grupo` | `grupo_especial` | gerado |
| `fora-da-base` | remédio não identificado | gerado |
| `sem-informacao` | a bula não tem a informação | gerado |
| `com-data` | igual ao `interacao`, com a data da bula preenchida | derivado do `interacao` |
| `varias-interacoes` | três remédios: um "não usar junto", um "cuidado" e um "não fala" | gerado; se as bulas de exemplo não derem os três casos, uma bula de exemplo nova entra em `tests/fixtures` |
| `ficha-losartana` | a ficha mínima | gerado |
| `erro-api` e `sem-conexao` | o Playwright devolve 500 ou derruba a conexão | no próprio teste |

**Nenhum cenário é escrito à mão.** Todos têm texto de segurança, nem que seja o aviso legal, e esse texto só pode vir do backend (regra 4). O `scripts/gravar_cenarios.py` faz cada pergunta à API, com as bulas de exemplo, e grava a resposta. Uma variação, como o `com-data`, sai de um cenário gerado trocando só um campo sem texto de segurança, e também é feita pelo script. Um teste do pytest gera tudo de novo e compara com os arquivos, então se uma regra do `seguranca.py` mudar, o teste avisa, e alguém roda o script de novo.

Os arquivos passam pelo Pydantic (no pytest) e pelo zod (no Vitest). É isso que garante que o backend e o app falam o mesmo formato.

## Navegação e estado

- **Qual tela mostrar.** `/resposta` decide pelo `tipo`: `resposta` monta o bloco de resposta, `emergencia` o cartão de emergência, `bloqueio` o `SafetyNotice` e `sem_resposta` o aviso de "não consegui".
- **Perguntar.** Quando a pessoa envia uma pergunta (pela caixa, por um exemplo, pela foto ou pela voz confirmadas), o app cria um id em `estado/respostas.ts`, começa a chamada de `perguntar` ali mesmo e vai na hora para `/resposta`, levando só o id no estado do router (`navigate('/resposta', { state: { id } })`). A tela mostra o `LoadingStatus` enquanto a resposta daquele id não chega, e a resposta fica guardada no mesmo lugar quando chega. A chamada e o `AbortController` dela vivem em `estado/respostas.ts`, e não na tela: sair de `/resposta` para outra rota ou mandar outra pergunta cancela a que está em andamento.
- **Voltar.** Cada resposta é um passo no histórico. Voltar mostra a resposta anterior, que continua na memória. Se o id não existir mais (a página foi recarregada), a tela leva a pessoa para `/` sem mensagem de erro.
- **Ficha.** O `SourceChip` guarda `{ medicamento, secao, frase }` na memória da página (o mesmo esquema das respostas) e abre `/remedio` levando só o id no estado do router. A ficha abre a seção citada e destaca a frase. O estado do router fica salvo no histórico do navegador e sobrevive a uma recarga, por isso ele nunca leva nome de remédio nem frase da bula (regra 5). Se a página for recarregada, o id não existe mais na memória e a pessoa volta para `/`.
- **Perguntar mais.** As sugestões vêm de `sugestoesDePerguntarMais`, do `@bula-clara/ui`, e mandam uma pergunta nova como se a pessoa tivesse digitado.
- **Lista de remédios.** Vive em `sessionStorage`. Com "Lembrar neste aparelho" ligado, passa para `localStorage`. Desligar apaga o `localStorage` na hora. "Apagar tudo" limpa os dois e confirma com o Toast. A lista vai em `medicamentos_em_uso` a cada pergunta.
- **A+ e contraste.** `estado/preferencias.ts` guarda `escala` (100, 120 ou 140) e `contraste` (`padrao` ou `alto`) no `localStorage` e aplica no `<html>` (`data-escala` e `data-contraste`), como o design system espera. Sem escolha salva, o contraste segue o `prefers-contrast` do sistema.

## As telas

As telas do esqueleto ficam na #36. As outras têm uma issue cada, com a lista de componentes, os textos, os cenários e os critérios de aceite. Aqui fica só o resumo.

| Tela | Canvas | Padrões | Componentes principais | Quando |
|---|---|---|---|---|
| Perguntar (`/`) | `Main.dc.html` | Primeira visita | `Heading`, `Text`, `Button`, `SuggestionChip`, `InputDock` | esqueleto |
| Resposta (`/resposta`) | `Resposta.dc.html`, `AltoContraste.dc.html` | Bloco de resposta | `AnswerHeadline`, `LoadingStatus`, `ListenButton`, `InteractionCallout`, `Prose`, `SourceChip` (com a Ficha), `ProvenanceSeal`, `ReasoningSteps`, `SuggestionChip`, `DisclaimerFooter`, `DemoTrace` | esqueleto |
| Emergência | `Emergencia.dc.html` | Emergência | `EmergencyCard`, `DisclaimerFooter` | esqueleto |
| Bloqueio | `Bloqueio.dc.html` | Bloco de resposta (seção "Regras") e a página do `SafetyNotice` | `SafetyNotice`, `DisclaimerFooter` | esqueleto |
| Ficha (`/remedio`) | `Ficha.dc.html` | Ficha do remédio | `Heading`, `ProvenanceSeal`, `ListenButton`, `Accordion`, `Disclosure` | grupo; com a ficha mínima já dá para fazer, e a #22 completa a data |
| Foto | `Foto.dc.html` | Captura de foto | `Sheet`, `CameraCapture`, `OcrConfirm` | grupo, depois da #24 |
| Voz | (sem tela no canvas) | Captura de voz | `Sheet`, `VoiceRecorder`, `TranscriptConfirm` | grupo, depois da #24 |
| Meus remédios | `MeusRemedios.dc.html` | Consentimento | `MedicationList`, `InputDock` | grupo |
| Sobre | (sem tela no canvas; a tela e os textos estão no protótipo clicável, `.superpowers/referencias/bula-clara-prototipo.html`) | — | `Heading`, `Prose`, `Switch`, `DisclaimerFooter` | grupo |
| Erros e sem conexão | — | Erros | `Alert`, `Button` | o erro do envio no esqueleto; sem conexão com o PWA, pelo grupo |

No erro de resposta fora do formato, a tela da página Padrões/Erros tem o aviso legal no rodapé. Como a interface não escreve esse texto, ele vem do `aviso_legal` do `/saude`. Se o `/saude` ainda não respondeu, a tela fica sem rodapé.

Onde a tela mostra os `avisos` da resposta normal: logo abaixo da frase-resposta, com o componente que a página Padrões/Bloco de resposta usa para avisos de cuidado. Se a página não tiver um caso assim, a etapa do fluxo principal acrescenta o exemplo nela primeiro (regra 1).

**As telas aprovadas estão no repositório**, em `docs/telas/`, como imagens de 390px de largura tiradas do canvas: `perguntar.png`, `resposta.png`, `resposta-alto-contraste-140.png`, `ficha.png`, `emergencia.png`, `bloqueio.png`, `foto.png` e `meus-remedios.png`. É por elas que quem implementa (pessoa ou agente) confere o visual, porque o canvas original fica fora do git. O artifact do canvas (https://claude.ai/artifact/HsoifdUqhsMKzDzg66bA3F) continua sendo a fonte, para quem tiver acesso. As páginas de Padrões ficam no Storybook (`pnpm storybook` em `frontend/`).

## Como rodar

O README do `apps/web` explica passo a passo. Em resumo, são dois terminais:

1. **A API, com as bulas de exemplo:** `python scripts/dados_de_exemplo.py` uma vez; depois `uvicorn bula_clara.api:app --reload --port 8000` com `BULA_DADOS` apontando para a pasta gerada, `BULA_LLM=mock`, `BULA_RECUPERADOR=tfidf` e, se quiser ver o funcionamento interno, `BULA_DEBUG=1`.
2. **O app:** `pnpm --filter @bula-clara/web dev` em `frontend/`.

Para ver respostas de verdade, basta trocar as variáveis: as bulas reais ingeridas e `BULA_LLM=ollama` (ou `hf`). Na apresentação final (#15), o app roda assim, em `pnpm dev` e com `BULA_DEBUG=1`, para mostrar o `DemoTrace`. O Docker da #29 vai juntar tudo isso num comando só.

## PWA

O vite-plugin-pwa gera o service worker com cache só do shell (HTML, JS, CSS, fontes e ícones). Nenhuma resposta, ficha ou lista entra no cache. Sem conexão, a tela mostra "Sem conexão: preciso da internet para ler a bula." com "Tentar de novo". O manifest usa o nome "Bula Clara", a cor `#1351B4` e ícones simples até existir uma marca. Fica com o grupo, numa issue própria.

## Segurança

O app não tem login, conta nem banco, então as rotas não protegem nada: são só navegação dentro do navegador da pessoa. O que precisa de cuidado é a privacidade de quem pergunta e não deixar a interface virar um caminho para contornar as travas do backend.

**No app:**

- A regra 5 é a principal: nenhum dado de saúde na URL, no título da aba, no cache do service worker ou no armazenamento do navegador, a não ser a lista com consentimento.
- A regra 8: todo texto que vem de fora é renderizado como texto. Uma resposta da LLM com `<script>` aparece escrita na tela, não roda. Um teste de unidade da Resposta confere isso com um exemplo que tem HTML no texto.
- O app nunca decide segurança. Emergência, bloqueio, avisos e aviso legal vêm do backend (regra 4). Se a resposta chegar sem `tipo` conhecido, a tela mostra o erro genérico, e não uma resposta normal.
- O funcionamento interno (`DemoTrace`) só aparece em `pnpm dev`, mesmo que a API mande o `trace` por engano.
- Nenhuma chave, token ou segredo no código do app. Tudo que vai no build é público.
- O app não chama nenhum serviço de terceiros: as fontes já vêm empacotadas (`@fontsource`), sem Google Fonts, sem analytics e sem CDN.

**No deploy (#29, detalhes em `docs/docker.md`):** o app fica na Vercel e a API numa VM, em outra origem. O build é servido pela Vercel com estes cabeçalhos (no `frontend/vercel.json`). Vale conferir com o Playwright contra o build:

| Cabeçalho | Valor |
|---|---|
| `Content-Security-Policy` | `default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; connect-src 'self' https://bula-clara.spaincentral.cloudapp.azure.com; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'` |
| `Strict-Transport-Security` | `max-age=31536000` (só em HTTPS) |
| `X-Content-Type-Options` | `nosniff` |
| `Referrer-Policy` | `no-referrer` |
| `Permissions-Policy` | `camera=(self), microphone=(self), geolocation=(), payment=()` |
| `Cache-Control` | `no-store` em toda resposta da `/api`; o shell pode ter cache |

O `'unsafe-inline'` em `style-src` existe porque o React Aria põe alguns estilos inline nos componentes. Como o app e a API ficam em origens diferentes, o `connect-src` lista a origem da API, e o CORS da API libera só a origem do app em produção (`docs/docker.md`).

**Na API:** os problemas encontrados na revisão estão na #34. O PR do esqueleto resolve a parte que o app usa (o campo `modo` que pulava o agente de segurança, os limites do `/perguntar`, o `no-store` e o `/docs`). Os uploads, o limite por IP e o áudio do `/falar` continuam abertos lá, e o app só vai ao ar depois deles.

## Testes

- **pytest:** o que está na seção Backend básico.
- **Vitest (unidade):** a lógica de cada tela, de `estado/` e de `dados/`. Por exemplo: a lista migra de `sessionStorage` para `localStorage` e volta; voltar mostra a resposta anterior; recarregar em `/resposta` leva para `/`; o foco vai para a frase-resposta; a emergência não mostra a faixa nem a caixa; uma resposta com `tipo` desconhecido vira erro; o tempo máximo e o cancelamento; o `DemoTrace` não aparece fora do `pnpm dev`; todos os cenários gravados passam no zod.
- **Playwright, telas (`playwright.config.ts`):** roda contra o `vite build` servido pelo `vite preview`, que é o que vai para a pessoa. Cada tela, em cada cenário que ela mostra, roda o axe nas regras WCAG 2.2 AA em quatro situações: 100%, 140%, alto contraste e 320px de largura (com conferência de que não há rolagem lateral). O `/api` é interceptado com os cenários gravados. O axe roda com a página rolada até o fim: a caixa de pergunta fica fixa no rodapé e só cobre um botão enquanto a pessoa não rola, e o `scroll-padding-bottom` do `<html>` garante que o foco do teclado nunca fica escondido atrás dela (WCAG 2.4.11), o que um teste próprio confere.
- **Playwright, ponta a ponta (`playwright.ponta-a-ponta.config.ts`):** sobe a API com as bulas de exemplo e o preview juntos, faz uma pergunta e vê a resposta chegar, e confere que "tomei a cartela toda" mostra a emergência.
- **CI:** um job `web` no `.github/workflows/ci.yml`, ao lado do `frontend`, roda lint, typecheck, Vitest, `vite build`, o orçamento de no máximo 150 KB (150 × 1024 bytes) de JavaScript inicial (gzip; as telas fora da inicial carregam sob demanda, como a Resposta) e os dois Playwright. Para o ponta a ponta, ele instala o Python enxuto que o job do pytest já usa, mais o uvicorn, e gera os dados de exemplo.

Uma tela só está pronta quando os testes dela passam no CI.

## Fora desta spec

- O Docker e a hospedagem (#29).
- O resto da #34 (uploads, limite por IP, `/falar`).
- A data da bula e a ficha completa (#22), ler a caixa e transcrever (#24): o esqueleto deixa o lugar pronto para elas.
- Gerar o cliente do app a partir do OpenAPI. Por enquanto, os cenários gravados validados dos dois lados fazem esse papel.
- Login, histórico salvo e qualquer coisa que guarde dado de saúde fora do aparelho. O `docs/etica.md` não permite.
