# App e design system

O app é um PWA em React, feito só com os componentes do design system do projeto. Os dois vivem em `frontend/`, um
workspace pnpm com TypeScript estrito.

<a href="../storybook/" target="_blank" class="md-button md-button--primary">Abrir o Storybook</a>

O Storybook, publicado junto com este site, tem os tokens, cada componente com os seus estados, os padrões de tela
(bloco de resposta, ficha, emergência, consentimento, captura de foto e de voz, erros) e os textos aprovados da
interface.

## Pacotes

```mermaid
flowchart TB
    subgraph TOK["@bula-clara/tokens · packages/tokens"]
        J["JSON no formato DTCG<br/>primitivos → semânticos → componente"]
        J --> SD["Style Dictionary"]
        SD --> CSS["tokens.css<br/>tema padrão e alto contraste"]
        SD --> TW["tailwind.css<br/>tema do Tailwind v4"]
        J --> CT["teste de contraste<br/>cada par texto/fundo dos dois temas"]
    end
    subgraph UI["@bula-clara/ui · packages/ui"]
        RA["React Aria Components<br/>teclado, foco e ARIA"]
        PRIM["primitivos<br/>Button, TextField, ComboBox, Dialog, Sheet,<br/>Switch, Tabs, Alert, Toast…"]
        DOM["componentes do domínio<br/>AnswerHeadline, SourceChip, ProvenanceSeal,<br/>InteractionCallout, EmergencyCard, SafetyNotice,<br/>InputDock, CameraCapture, VoiceRecorder…"]
        RA --> PRIM --> DOM
        SB["Storybook<br/>stories testadas com axe"]
    end
    subgraph WEB["@bula-clara/web · apps/web"]
        APP["Vite 8 · React 19 · React Router 7<br/>TanStack Query · zod · vite-plugin-pwa"]
    end
    CSS --> UI
    TW --> UI
    DOM --> APP
    DOM --> SB
    APP -->|"build: apps/web/dist"| VER["Vercel"]
```

A regra que mantém o design system vivo: **o app só usa o que está nele**. Se uma tela precisa de um componente que
não existe, ele entra primeiro em `packages/ui`, com story, teste e documentação. Componente nunca usa cor, fonte ou
sombra fora dos tokens; a paleta, as fontes e as sombras padrão do Tailwind estão desligadas. A decisão está no
[ADR 0001](adr/0001-arquitetura-do-design-system.md).

## Tokens

Três camadas: os **primitivos** são os valores (`blue-600: #1351B4`), os **semânticos** dão o papel
(`action-primary`) e os **de componente** usam os semânticos. Os temas trocam só a camada semântica.

O contraste é por par texto/fundo: **7:1** para texto de corpo e todo texto de segurança, **4,5:1** para o resto e 3:1
para bordas e ícones que identificam um controle. Um teste recalcula cada par declarado e falha o build se algum
cair abaixo da meta.

| Token | Valor | Uso | Contraste |
|---|---|---|---|
| `action-primary` | `#1351B4` | Botões, links, chips | 7,33:1 sobre branco |
| `text-default` | `#0B1B33` | Texto | 17,23:1 |
| `text-muted` | `#40506A` | Texto de apoio | 8,16:1 |
| `caution-text` / `caution-bg` | `#3D2A00` / `#FFF5C2` | "Pede cuidado" | 12,48:1 |
| `danger-text` / `danger-bg` | `#8A1C12` / `#FDECEA` | "Não usar junto" | 8,14:1 |
| `emergency-solid` | `#A4221A` | Cartão e botão de emergência | branco sobre ele 7,44:1 |
| `confirm` | `#1A5E3C` | Confirmação de ação | 7,75:1 |
| `focus-ring` / `focus-halo` | `#0B1B33` / `#FFD54A` | Foco | 12,2:1 |

O verde só confirma ações ("Lista apagada"). Ele nunca diz que um remédio ou uma combinação é segura.

**Alto contraste.** Liga sozinho com `prefers-contrast: more` ou pelo controle do app: texto preto (21:1), bordas pretas
de 2 a 3 px em todo elemento interativo e todo aviso, e nenhum fundo colorido sem borda.

**Tipografia.** Literata 600 para o nome do remédio e a frase-resposta (34 e 26 px); Atkinson Hyperlegible, feita
para leitores com baixa visão, para o resto (corpo de 18 px, altura de linha 1,5). Texto corrido com no máximo 65
caracteres por linha. O botão A+ muda a escala para 100%, 120% ou 140%. As fontes vêm do Fontsource, dentro do build.

## Telas

| Rota | Tela | Carrega |
|---|---|---|
| `/` | Perguntar: caixa de pergunta com texto, câmera e microfone; sugestões na primeira visita | No JavaScript inicial |
| `/resposta` | Resposta, emergência, bloqueio ou "sem resposta", conforme o `tipo` da API | Sob demanda |
| `/remedio` | Ficha do remédio: as 9 seções da bula, a versão e o botão Ouvir | Sob demanda |
| `/meus-remedios` | Lista de remédios em uso, com o consentimento e o "Apagar tudo" | Sob demanda |
| `/sobre` | O que é o app, privacidade, contatos de emergência, preferências | Sob demanda |
| foto e voz | Folha por cima da tela atual, sem rota própria | Sob demanda |
| sem conexão | Substitui a tela quando o aparelho fica offline, com "Tentar de novo" | Sob demanda |

O JavaScript inicial tem orçamento de **150 KB** (gzip), conferido no CI. Por isso só a tela Perguntar vai no pacote
inicial; o resto carrega quando a pessoa chega lá. No build, o React Router usa o pacote de produção, e cada ícone traz
só o peso usado.

Telas do design aprovado (390 px de largura), que serviram de referência para a implementação:

<div class="grid" markdown>

![Perguntar](telas/perguntar.png){ width="190" }
![Resposta](telas/resposta.png){ width="190" }
![Resposta em alto contraste e A+ 140%](telas/resposta-alto-contraste-140.png){ width="190" }
![Ficha do remédio](telas/ficha.png){ width="190" }
![Emergência](telas/emergencia.png){ width="190" }
![Bloqueio](telas/bloqueio.png){ width="190" }
![Foto da caixa](telas/foto.png){ width="190" }
![Meus remédios](telas/meus-remedios.png){ width="190" }

</div>

## Dados e estado

```mermaid
flowchart TB
    T["Tela"] -->|"pergunta"| RQ["estado/respostas<br/>uma pergunta em andamento por vez<br/>sair de /resposta cancela"]
    RQ --> CL["dados/cliente · pedir()<br/>VITE_API_URL + /api + caminho<br/>cache: no-store · AbortController"]
    LS["estado/listaDeRemedios<br/>sessionStorage, ou localStorage<br/>com consentimento"] -->|"medicamentos_em_uso"| RQ
    CL -->|"HTTPS"| API["API"]
    API -->|"JSON"| ZOD{"zod<br/>mesmo contrato da API"}
    ZOD -->|"ok"| MEM["memória da página<br/>a URL leva só um id"]
    ZOD -->|"fora do contrato"| ERR["erro seguro:<br/>Não consegui montar a resposta com segurança"]
    MEM --> T
    PREF["estado/preferencias<br/>A+ e contraste no localStorage<br/>data-escala e data-contraste no html"] --> T
```

| O quê | Como |
|---|---|
| Tempo máximo | `/perguntar` 90 s; foto e áudio 60 s; o resto 15 s. Uma LLM na CPU leva dezenas de segundos |
| Erros | `rede` (sem resposta, 5xx, 408, 429) ou `formato` (fora do contrato). Só `rede` tenta de novo, uma vez |
| Validação | Toda resposta passa pelo zod (`dados/contrato.ts`). Os cenários gravados pelo backend passam pelos dois lados |
| Cache | O `/saude` fica 5 minutos no TanStack Query. Respostas nunca são guardadas fora da memória |
| Recarregar | Em `/resposta` leva para `/`, porque a resposta não foi guardada em lugar nenhum |

## PWA

O `vite-plugin-pwa` gera o service worker (Workbox) com cache **só do shell**: HTML, JS, CSS, fontes e ícones. Não há
`runtimeCaching`: nenhuma resposta, ficha ou lista da API entra no cache, e o `/api/` fica fora do fallback de
navegação. O app atualiza sozinho (`autoUpdate`, `skipWaiting`, `clientsClaim`). Sem conexão, aparece "Sem conexão:
preciso da internet para ler a bula" com "Tentar de novo". O manifest instala o app como "Bula Clara", em tela cheia
(`standalone`), com ícones de 192 e 512 px e um ícone adaptável.

## Foto e voz no navegador

- **Câmera:** `getUserMedia` com a câmera traseira preferida (`facingMode: environment`); o quadro vira JPEG num
  `canvas` e vai para o `/ler-caixa`.
- **Microfone:** `MediaRecorder`, com o formato que o navegador suporta (`audio/webm` no Chrome e no Android,
  `audio/mp4` no iPhone), até 30 s. A gravação avisa por som, vibração e texto quando começa e quando termina.
- **Confirmação:** "É esse o remédio?" e "Entendi: ... Está certo?" antes de qualquer pergunta. Se a câmera ou o
  microfone forem negados, aparece a explicação e o caminho por digitação.
- **Ouvir a resposta:** `speechSynthesis` com vozes locais em português.

O fluxo completo está em [Foto e voz](foto-e-voz.md).

## Acessibilidade

**Meta:** WCAG 2.2 AA em tudo, e AAA no contraste de texto, nas áreas de toque e no tema de alto contraste.
Referências brasileiras: ABNT NBR 17225 e eMAG.

| Camada | Garantia |
|---|---|
| Tokens | Teste de contraste de cada par nos dois temas |
| Componentes | React Aria cuida de teclado, foco e ARIA. Cada story passa pelo axe nos testes, e o CI falha em qualquer violação |
| Telas | Playwright com `@axe-core/playwright` em cada tela e cenário, em quatro situações: 100%, A+ 140%, alto contraste e 320 px de largura sem rolagem lateral |
| Manual | VoiceOver no iOS, TalkBack no Android, só teclado e zoom de 200% |

Regras que valem para toda tela:

- Ao trocar de tela, o foco vai para o título principal. Quando a resposta chega, o foco vai para a frase-resposta.
- Só o status de carregamento usa `aria-live` ("Lendo a bula da losartana…"), para a resposta não ser anunciada duas
  vezes. A emergência usa `role="alert"`.
- Tudo o que é falado também aparece escrito.
- A caixa de pergunta fixa no rodapé nunca esconde o foco do teclado (`scroll-padding-bottom`, WCAG 2.4.11).
- `IconButton` não compila sem `aria-label`. Campo sempre tem rótulo visível; o placeholder nunca faz esse papel.

## Interações na tela

O Agente de Interações não classifica gravidade: ele acha a frase de uma bula que cita o outro remédio. O nível que o
app mostra vem só da seção onde a frase está.

| A frase está em | Título | Visual |
|---|---|---|
| "Quando não devo usar" | A bula diz para não usar junto | Proibido, `danger` |
| "O que devo saber antes de usar" | A bula pede cuidado com essa combinação | Alerta, `caution` |
| Nenhuma frase para o par | A bula não fala dessa combinação | Informação, `info`, nunca verde, com "Isso não garante que seja seguro. Na dúvida, pergunte ao farmacêutico." |

## Testes

| Onde | O quê |
|---|---|
| `packages/tokens` | Build e contraste |
| `packages/ui` | Vitest dos componentes e das stories no Chromium, com axe |
| `apps/web` · Vitest | Lógica de cada tela, do estado e dos dados: a lista que muda de armazenamento, o cancelamento, o tempo máximo, o `tipo` desconhecido que vira erro, os cenários gravados no zod |
| `apps/web` · Playwright | Cada tela contra o build de produção (`vite preview`), com o `/api` respondido pelos cenários gravados, e o axe nas quatro situações |
| `apps/web` · ponta a ponta | A API de verdade com as bulas de exemplo e o LLM `mock`: uma pergunta chega à resposta, e "tomei a cartela toda" mostra a emergência |

Os comandos estão em [Como rodar](como-rodar.md#frontend).
