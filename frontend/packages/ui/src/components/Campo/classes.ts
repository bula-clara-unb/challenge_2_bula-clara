// Classes dos campos do grupo B, separadas das peças (./partes) para o InputDock não puxar o React Aria.

/** Rótulo, entrada, dica e erro empilhados com 4px entre eles; no máximo 420px de largura. */
export const classesDoCampo = 'flex max-w-105 flex-col gap-1';

/** Borda de 2px; quando inválido, 3px em danger-border. O foco aparece sempre, até no clique. */
export const classesDaEntrada =
  'min-h-12 w-full rounded-controle border-(length:--bc-borda-controle) border-campo-borda bg-campo-fundo ' +
  'px-3 py-2 text-corpo text-text-default placeholder:text-text-muted transition-colors duration-rapida ease-out ' +
  'data-focused:foco-visivel data-invalid:border-3 data-invalid:border-campo-borda-invalida ' +
  'data-disabled:cursor-not-allowed data-disabled:opacity-55';
