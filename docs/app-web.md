# App web do Bula Clara (frente 2)

Esta spec descreve o app que a pessoa usa: o PWA em `frontend/apps/web`, montado com o design system da #25. Ela continua a `docs/design-system.md`, que deixou o app "para a próxima spec", e não repete o que já está decidido lá. Quando as duas falarem do mesmo assunto, a do design system vale para componentes, tokens e textos, e esta vale para telas, rotas, estado e dados.

Ela depende do PR #30, que traz o `frontend/` com os pacotes `@bula-clara/tokens` e `@bula-clara/ui`, as páginas de Padrões e a página Conteúdo e voz/Textos da interface.

## Por que em duas fases

O backend ainda devolve a resposta como texto corrido, e as telas precisam dela em partes (frase-resposta, interações, trechos, selo, passos). Isso só chega com as issues #22, #23 e #24. Para o grupo não ficar parado esperando, o app é feito em duas fases:

- **Fase 1, as telas:** o app inteiro, navegável, com rotas, estado, A+, alto contraste e lista de remédios de verdade, mas com **dados de exemplo** no lugar da API. Dá para mostrar, testar com colegas (#13) e revisar o visual tela por tela. **A fase 1 nunca é publicada:** ela só roda com `pnpm dev`, e toda tela mostra uma faixa avisando que as respostas são exemplos.
- **Fase 2, a integração:** quando #22, #23 e #24 saírem, só a pasta `src/dados/` muda. As telas continuam chamando as mesmas funções e recebendo os mesmos tipos.

Tudo o que está nesta spec vale para a fase 1, menos a seção "Fase 2".

## Decisões tomadas

| Tema | Decisão |
|---|---|
| Stack | A da spec do design system: Vite, React, TypeScript strict, React Router, TanStack Query e vite-plugin-pwa. O app usa só `@bula-clara/ui` e `@bula-clara/tokens` |
| Dados na fase 1 | Funções em `src/dados/` que devolvem exemplos fixos com um atraso. Nada de rede, nada de MSW. A fase 1 roda só com `pnpm dev`, nunca é publicada, e mostra a faixa "Protótipo" em toda tela |
| Contrato | Os tipos ficam num arquivo só, `src/dados/contrato.ts`, e servem de proposta de contrato para a #23 |
| Rotas | `/`, `/resposta`, `/remedio`, `/meus-remedios` e `/sobre`. Nenhum nome de remédio na URL |
| Voltar | Cada resposta vira um passo no histórico. As respostas ficam só na memória da página |
| Foto e voz | Abrem por cima da tela atual, sem rota própria. Só o "sim" da confirmação manda a pergunta |
| A+ e contraste | A+ no topo de toda tela (100, 120 e 140%). Alto contraste em Sobre. Os dois ficam no `localStorage`, sem pedir consentimento, porque são preferência de leitura e não dado de saúde |
| Modo demonstração | Só existe em `pnpm dev`, ligado com `?demo` na URL. Não entra no build publicado |
| Testes | Vitest para a lógica de cada tela e Playwright com axe para cada tela em cada cenário, desde a fase 1 |

## Regras que valem para todas as telas

Estas regras são o motivo de esta spec existir. Quem implementa uma tela segue todas, e a revisão do PR confere cada uma.

1. **Só componentes do design system.** A tela monta componentes de `@bula-clara/ui` e usa classes Tailwind só com tokens (`p-4`, `text-corpo`, `bg-surface-info`). Nada de cor, tamanho de fonte ou sombra solta. Se faltar um componente, ele entra primeiro em `packages/ui`, com teste, story e página, num PR próprio.
2. **O visual aprovado manda.** A referência de cada tela é a tela do canvas e a página de Padrões indicadas na issue. Quando as duas divergirem, a página de Padrões vale, porque ela já tem as correções que o grupo aprovou (as diferenças estão listadas no plano 3, em `docs/superpowers/plans/2026-11-26-design-system-3-dominio.md`).
3. **Textos exatos.** Os textos fixos são os da página Conteúdo e voz/Textos da interface do Storybook. Não reescreva, não encurte e não "melhore". Texto novo entra primeiro nessa página, com o índice de Flesch de 50 ou mais.
4. **A interface não escreve texto de segurança.** Emergência, bloqueio por dose, grupo especial e aviso legal vêm sempre de `dados/`, que na fase 2 é o backend. A tela só escolhe o componente e cuida do layout. Ver `docs/etica.md`.
5. **Nenhum dado de saúde fora da memória da página.** Nada de nome de remédio na URL, no título da aba ou no `localStorage` (a não ser a lista, com consentimento). As respostas nunca são salvas.
6. **Foco e anúncios.** Ao trocar de tela, o foco vai para o título principal (`h1`) dela. Quando a resposta chega, o foco vai para a frase-resposta. Só o `LoadingStatus` usa `aria-live`.
7. **Cada tela funciona** em 320px de largura sem rolagem lateral, no A+ 140%, no alto contraste e só com teclado.
8. **Texto de fora é sempre texto.** O que vem de `dados/` (e, na fase 2, da LLM) aparece como texto do React, nunca como HTML: nada de `dangerouslySetInnerHTML`, `innerHTML` ou Markdown renderizado como HTML. Ver a seção Segurança.

## Estrutura

```
frontend/apps/web/
├── index.html
├── vite.config.ts            PWA (só o shell), alias e, na fase 2, o proxy de /api
├── playwright.config.ts
├── e2e/                      um arquivo por tela: <tela>.spec.ts
└── src/
    ├── main.tsx              React Router, RouterProvider do React Aria, QueryClient
    ├── App.tsx               as rotas
    ├── moldura/              o que se repete nas telas
    │   └── Moldura.tsx       SkipLink, TopBar, faixa de protótipo, EmergencyBar, <main>, região dos Toasts
    ├── rotas/                uma pasta por tela: Perguntar, Resposta, Remedio, MeusRemedios, Sobre
    │   └── <Tela>/<Tela>.tsx, <Tela>.test.tsx
    ├── dados/
    │   ├── contrato.ts       os tipos (proposta para a #23)
    │   ├── index.ts          perguntar, buscarFicha, listarRemedios, lerCaixa, transcrever, falar
    │   ├── exemplos/         as respostas fixas, uma por cenário
    │   └── cenarios.ts       a lista de cenários e qual está ativo
    ├── estado/
    │   ├── listaDeRemedios.ts   sessionStorage, ou localStorage com consentimento
    │   ├── preferencias.ts      A+ e contraste
    │   └── respostas.ts         as respostas da sessão, só em memória
    └── demo/                 faixa do modo demonstração e seletor de cenário (só em dev)
```

## Moldura

A `Moldura` envolve todas as telas e monta o que o canvas repete:

| Tela | Faixa de emergência | Topo | Caixa de pergunta (`InputDock`) |
|---|---|---|---|
| Perguntar (`/`) | sim | "Bula Clara" e A+ | caixa e navegação |
| Resposta (`/resposta`) | sim | "Bula Clara" e A+ | caixa ("Outra pergunta…") e navegação |
| Resposta, em emergência | **não** (o cartão já é a emergência) | só A+ | não |
| Resposta, em bloqueio | sim | "Bula Clara" e A+ | não (o `SafetyNotice` tem "Fazer outra pergunta") |
| Ficha (`/remedio`) | sim | "Voltar" e A+ | não |
| Meus remédios | sim | "Bula Clara" e A+ | só a navegação |
| Sobre | sim | "Bula Clara" e A+ | só a navegação |

**Dois componentes da moldura ainda não existem no design system** e entram primeiro em `packages/ui`, com teste, story com axe e página, na issue da base do app (regra 1):

- **`TopBar`:** a barra do topo, com o nome "Bula Clara" ou o "Voltar" (que é um `Button` discreto com a seta, como na página Padrões/Ficha do remédio) à esquerda e o controle de texto à direita.
- **`TextSizeButton`:** o botão "A+", que alterna 100, 120 e 140% e volta a 100%. O nome acessível segue o canvas, "Aumentar o texto", e nunca "A mais". O tamanho atual é anunciado junto ("Aumentar o texto, agora em 120%"). Em 140%, o próximo toque volta ao normal, e o nome muda para "Voltar o texto ao tamanho normal". A área de toque é de 48px, como a do `IconButton`.

O conteúdo de cada tela vai num `<main id="conteudo">`, e o `SkipLink` leva até ele. O título da aba é fixo por tela ("Bula Clara · Resposta") e nunca leva nome de remédio.

## Dados (fase 1)

As telas nunca montam dados por conta própria: chamam as funções de `src/dados/index.ts` por meio do TanStack Query (`useQuery` para ficha e lista, `useMutation` para perguntar, ler a caixa e transcrever). Assim o carregamento, o erro e o "tentar de novo" já se comportam como na fase 2.

Na fase 1, cada função devolve o exemplo do cenário ativo depois de 800 ms (a ficha e a lista, depois de 300 ms). O cenário padrão é `interacao`, e só o seletor do modo demonstração troca o cenário.

**O app não tenta adivinhar o cenário pela pergunta.** Escolher "bloqueio" porque a pergunta tem "dose", ou "emergência" porque tem "tomei muitos", seria a interface classificando risco, e a classificação de segurança tem uma fonte só: o `seguranca.py` do backend. Por isso, qualquer pergunta digitada recebe a resposta de exemplo do cenário ativo, e a faixa avisa isso. A exceção são as perguntas de exemplo da primeira visita: cada uma é um dado de exemplo que já vem com a sua resposta ("Posso tomar ibuprofeno com losartana?" com `interacao`, "Para que serve a losartana?" com `sem-interacao` e "Posso dobrar a dose da losartana?" com `bloqueio-dose`), guardado em `dados/exemplos/`. Quem decide é o dado, como o backend vai decidir na fase 2, e não a tela.

**Faixa de protótipo.** Enquanto `dados/` usar exemplos, toda tela mostra, logo abaixo do topo, um `Alert` de tom informativo com o texto "Protótipo: as respostas são exemplos fixos, não leem a bula de verdade e não servem como orientação." Esse texto entra na página Textos da interface na issue da base do app. A faixa some na fase 2, junto com os exemplos.

**Teste com colegas (#13) na fase 1.** As sessões usam tarefas com roteiro, baseadas nas perguntas dos exemplos ("Pergunte se pode tomar ibuprofeno com losartana", "Adicione a metformina na sua lista"), e não perguntas livres.

### Cenários

| Cenário | O que `perguntar` devolve |
|---|---|
| `interacao` | losartana com ibuprofeno: frase-resposta, um aviso de cuidado, explicação com citações, dois trechos, selo com data, passos |
| `varias-interacoes` | três remédios: um "não usar junto", um "cuidado" e um "não fala" |
| `sem-interacao` | pergunta sobre um remédio só ("Para que serve a losartana?"), sem bloco de interação |
| `sem-data` | igual ao `interacao`, mas com a bula sem data de versão |
| `emergencia-intoxicacao` | `categoria_risco: 'emergencia'`, SAMU e Disque-Intoxicação, com orientação de espera |
| `emergencia-autolesao` | `categoria_risco: 'emergencia'`, CVV 188 primeiro, sem orientação de espera |
| `bloqueio-dose` | `categoria_risco: 'alteracao_dose'` |
| `bloqueio-grupo` | `categoria_risco: 'grupo_especial'` |
| `fora-da-base` | remédio não identificado (mensagem do backend) |
| `sem-informacao` | a bula não tem a informação (mensagem do backend) |
| `erro-api` | a função rejeita com erro de servidor |
| `sem-conexao` | a função rejeita com erro de rede |

Os textos de segurança dos exemplos (emergência, bloqueio, aviso legal) são copiados dos exemplos do `@bula-clara/ui` (`EmergencyCard/exemplos.ts`, `SafetyNotice/exemplos.ts`, `DisclaimerFooter/exemplos.ts`). Eles fazem o papel do backend e não podem ser inventados na tela.

`lerCaixa` devolve "Losartana potássica 50 mg" (ou `null` no cenário `fora-da-base`). `transcrever` devolve "Posso tomar ibuprofeno com losartana?" (ou texto vazio). `falar` não existe na fase 1: o `ListenButton` usa só as vozes do aparelho, e some se não houver voz em português.

### Proposta de contrato

Este é o `contrato.ts` da fase 1. Ele nasce das props dos componentes e serve de proposta para a #23: o backend implementa os modelos Pydantic com estes campos, e a fase 2 troca o arquivo pelo cliente gerado do OpenAPI, sem mexer nas telas. Três cuidados para isso funcionar:

- **O campo `tipo` separa as variantes.** É o discriminador da união: vira `Field(discriminator="tipo")` no Pydantic, `oneOf` com `discriminator` no OpenAPI e `z.discriminatedUnion('tipo', …)` no zod. A tela escolhe o que mostrar por `tipo`, nunca por `categoria_risco` sozinha.
- **Os campos seguem o nome do backend, em `snake_case`.** As telas convertem para as props dos componentes (por exemplo, `duracao_ms` vira `duracaoMs` do `DemoTrace`) num lugar só, ao montar cada componente.
- **As regras dos componentes valem no contrato.** A união de `Interacao` é a mesma que o `InteractionCallout` exige, então um dado que o componente recusaria não passa nem na validação.

```ts
export type CategoriaRisco = 'emergencia' | 'alteracao_dose' | 'grupo_especial' | null;

export interface PerguntaEnviada {
  pergunta: string;
  medicamentos_em_uso: string[];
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
  explicacao: string;              // texto com as citações [n]
  medicamentos: string[];          // os remédios identificados na pergunta
  considerados_da_lista: string[]; // os da lista que também entraram
  interacoes: Interacao[];         // os pares com frase achada vêm primeiro
  trechos: Trecho[];
  bulas: BulaUsada[];
  passos: string[];                // "Como chegamos nesta resposta"
  aviso_legal: string;
  trace?: Trace;                   // só no modo demonstração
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

As funções de `dados/index.ts` têm estas assinaturas, que não mudam na fase 2:

```ts
perguntar(entrada: PerguntaEnviada): Promise<Resposta>
buscarFicha(medicamento: string): Promise<Ficha>
listarRemedios(): Promise<RemedioDaBase[]>
lerCaixa(foto: Blob): Promise<string | null>
transcrever(audio: Blob): Promise<string>
```

## Navegação e estado

- **Qual tela mostrar.** `/resposta` decide pelo `tipo`: `resposta` monta o bloco de resposta, `emergencia` o cartão de emergência, `bloqueio` o `SafetyNotice` e `sem_resposta` o aviso de "não consegui".
- **Perguntar.** Quando a pessoa envia uma pergunta (pela caixa, por um exemplo, pela foto ou pela voz confirmadas), o app chama `perguntar`, mostra o `LoadingStatus` em `/resposta` e, quando a resposta chega, guarda ela em `estado/respostas.ts` com um id. A navegação para `/resposta` leva só esse id no estado do router (`navigate('/resposta', { state: { id } })`).
- **Voltar.** Cada resposta é um passo no histórico. Voltar mostra a resposta anterior, que continua na memória. Se o id não existir mais (a página foi recarregada), a tela leva a pessoa para `/` sem mensagem de erro.
- **Ficha.** O `SourceChip` abre `/remedio` com `{ medicamento, secao, frase }` no estado do router. A ficha abre a seção citada e destaca a frase. Se a página for recarregada em `/remedio`, o estado some e a pessoa volta para `/`.
- **Perguntar mais.** As sugestões vêm de `sugestoesDePerguntarMais`, do `@bula-clara/ui`, e mandam uma pergunta nova como se a pessoa tivesse digitado.
- **Lista de remédios.** Vive em `sessionStorage`. Com "Lembrar neste aparelho" ligado, passa para `localStorage`. Desligar apaga o `localStorage` na hora. "Apagar tudo" limpa os dois e confirma com o Toast. A lista vai em `medicamentos_em_uso` a cada pergunta.
- **A+ e contraste.** `estado/preferencias.ts` guarda `escala` (100, 120 ou 140) e `contraste` (`padrao` ou `alto`) no `localStorage` e aplica no `<html>` (`data-escala` e `data-contraste`), como o design system espera. Sem escolha salva, o contraste segue o `prefers-contrast` do sistema.

## As telas

Cada tela tem uma issue própria, com a lista de componentes, os textos, os cenários e os critérios de aceite. Aqui fica só o resumo.

| Tela | Canvas | Padrões | Componentes principais |
|---|---|---|---|
| Perguntar (`/`) | `Main.dc.html` | Primeira visita | `Heading`, `Text`, `Button`, `SuggestionChip`, `InputDock` |
| Resposta (`/resposta`) | `Resposta.dc.html`, `AltoContraste.dc.html` | Bloco de resposta | `AnswerHeadline`, `LoadingStatus`, `ListenButton`, `InteractionCallout`, `Prose`, `SourceChip`, `ProvenanceSeal`, `ReasoningSteps`, `SuggestionChip`, `DisclaimerFooter`, `DemoTrace` |
| Emergência | `Emergencia.dc.html` | Emergência | `EmergencyCard`, `DisclaimerFooter` |
| Bloqueio | `Bloqueio.dc.html` | Bloco de resposta (seção "Regras") e a página do `SafetyNotice` | `SafetyNotice`, `DisclaimerFooter` |
| Ficha (`/remedio`) | `Ficha.dc.html` | Ficha do remédio | `Heading`, `ProvenanceSeal`, `ListenButton`, `Accordion`, `Disclosure` |
| Foto | `Foto.dc.html` | Captura de foto | `Sheet`, `CameraCapture`, `OcrConfirm` |
| Voz | (sem tela no canvas) | Captura de voz | `Sheet`, `VoiceRecorder`, `TranscriptConfirm` |
| Meus remédios | `MeusRemedios.dc.html` | Consentimento | `MedicationList`, `InputDock` |
| Sobre | (sem tela no canvas) | — | `Heading`, `Prose`, `Switch`, `DisclaimerFooter` |
| Erros e sem conexão | — | Erros | `Alert`, `Button` |

**As telas aprovadas estão no repositório**, em `docs/telas/`, como imagens de 390px de largura tiradas do canvas: `perguntar.png`, `resposta.png`, `resposta-alto-contraste-140.png`, `ficha.png`, `emergencia.png`, `bloqueio.png`, `foto.png` e `meus-remedios.png`. É por elas que quem implementa (pessoa ou agente) confere o visual, porque o canvas original fica fora do git. O artifact do canvas (https://claude.ai/artifact/HsoifdUqhsMKzDzg66bA3F) continua sendo a fonte, para quem tiver acesso. As páginas de Padrões ficam no Storybook (`pnpm storybook` em `frontend/`).

## Modo demonstração

Só existe quando o app roda com `pnpm dev`. O código de `src/demo/` fica atrás de `import.meta.env.DEV`, e o build publicado não leva nada dele. Com `?demo` na URL:

- aparece uma faixa discreta no topo, "Modo demonstração", com o seletor de cenário;
- a resposta mostra o `DemoTrace` logo depois do "Como chegamos nesta resposta".

Para a apresentação final (#15), o app roda localmente com `pnpm dev`.

## PWA

O vite-plugin-pwa gera o service worker com cache só do shell (HTML, JS, CSS, fontes e ícones). Nenhuma resposta, ficha ou lista entra no cache. Sem conexão, a tela mostra "Sem conexão: preciso da internet para ler a bula." com "Tentar de novo". O manifest usa o nome "Bula Clara", a cor `#1351B4` e ícones simples até existir uma marca.

## Segurança

O app não tem login, conta nem banco, então as rotas não protegem nada: são só navegação dentro do navegador da pessoa. O que precisa de cuidado é a privacidade de quem pergunta e não deixar a interface virar um caminho para contornar as travas do backend.

**No app (vale desde a fase 1):**

- A regra 5 é a principal: nenhum dado de saúde na URL, no título da aba, no cache do service worker ou no armazenamento do navegador, a não ser a lista com consentimento.
- A regra 8: todo texto que vem de fora é renderizado como texto. Uma resposta da LLM com `<script>` aparece escrita na tela, não roda. Um teste de unidade da Resposta confere isso com um exemplo que tem HTML no texto.
- O app nunca decide segurança. Emergência, bloqueio e aviso legal vêm do backend (regra 4). Se a resposta chegar sem `tipo` conhecido, a tela mostra o erro genérico, e não uma resposta normal.
- Nenhuma chave, token ou segredo no código do app. Tudo que vai no build é público.
- O app não chama nenhum serviço de terceiros: as fontes já vêm empacotadas (`@fontsource`), sem Google Fonts, sem analytics e sem CDN.

**No deploy (fase 2, junto com a #29):** o build é servido com estes cabeçalhos. Vale conferir com o Playwright contra o build:

| Cabeçalho | Valor |
|---|---|
| `Content-Security-Policy` | `default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; connect-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'` |
| `Strict-Transport-Security` | `max-age=31536000` (só em HTTPS) |
| `X-Content-Type-Options` | `nosniff` |
| `Referrer-Policy` | `no-referrer` |
| `Permissions-Policy` | `camera=(self), microphone=(self), geolocation=(), payment=()` |
| `Cache-Control` | `no-store` em toda resposta da `/api`; o shell pode ter cache |

O `'unsafe-inline'` em `style-src` existe porque o React Aria põe alguns estilos inline nos componentes. Se a #29 escolher hospedar o app e a API em origens diferentes, o `connect-src` passa a listar a origem da API, e o CORS da API libera só a origem do app.

**Na API:** os problemas encontrados na revisão (o campo `modo` que pula o agente de segurança, o áudio do `/falar` que fica no disco e a falta de limites de tamanho e de frequência) estão na #34. A fase 2 depende dela: o app não vai ao ar falando com uma API que aceita `modo`.

## Testes

- **Vitest (unidade):** a lógica de cada tela e de `estado/`. Por exemplo: a lista migra de `sessionStorage` para `localStorage` e volta; voltar mostra a resposta anterior; recarregar em `/resposta` leva para `/`; o foco vai para a frase-resposta; a emergência não mostra a faixa nem a caixa.
- **Playwright com axe (`e2e/`):** cada tela, em cada cenário que ela mostra, roda o axe nas regras WCAG 2.2 AA em quatro situações: 100%, 140%, alto contraste e 320px de largura (com conferência de que não há rolagem lateral). Os testes escolhem o cenário pelo modo demonstração (`?demo` e o seletor), que só existe no servidor de desenvolvimento. Por isso o `webServer` do `playwright.config.ts` roda `pnpm dev`, e não o build.
- **CI:** um job `web` no `.github/workflows/ci.yml`, ao lado do `frontend`, roda lint, typecheck, Vitest, `vite build` e Playwright (contra o `pnpm dev`, como acima). O orçamento de no máximo 150 KB de JavaScript inicial (gzip) é conferido no resultado do `vite build`, que é o que vai para a pessoa.

Uma tela só está pronta quando os testes dela passam no CI.

## Fase 2: integração

Fica para uma issue própria, bloqueada por #22, #23, #24 e #34:

- trocar o miolo das funções de `src/dados/` pelas chamadas reais, com o cliente gerado do OpenAPI (a spec do design system descreve o fluxo: `scripts/exportar_openapi.py`, gerador com zod, `needs:` no CI);
- apagar `contrato.ts` e os exemplos de produção (os exemplos continuam nos testes);
- ligar o proxy de `/api` no Vite e servir o build pelo FastAPI na mesma origem;
- `falar` pelo `/falar`, se a #24 escolher a voz do servidor;
- rodar de novo o Playwright de cada tela contra a API real com `BULA_LLM=mock`.

## Fora desta spec

- O Docker (#29).
- O conteúdo final da tela Sobre além do que já está decidido (aviso legal, de onde vêm as bulas, privacidade, contraste): a issue da tela define o texto, que passa pela página Textos da interface.
- Login, histórico salvo e qualquer coisa que guarde dado de saúde fora do aparelho. O `docs/etica.md` não permite.
