---
'@bula-clara/ui': patch
---

O `package.json` agora declara `"sideEffects": ["*.css"]`: só os arquivos de estilo têm efeito ao serem importados. Com isso o bundler do app pode deixar de fora os componentes que uma tela não usa, e cada tela leva só o que importa do pacote.

O nome "Bula Clara" no TopBar passa a ter alvo de toque de 48px (`min-h-alvo`), que cresce junto com o A+ (64px em 140%), como os botões.
