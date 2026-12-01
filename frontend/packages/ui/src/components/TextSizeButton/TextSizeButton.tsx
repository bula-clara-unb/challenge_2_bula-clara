import { Button as AriaButton } from 'react-aria-components';

/** Tamanho do texto, em %, aplicado no <html> como data-escala. */
export type EscalaDoTexto = 100 | 120 | 140;

export interface TextSizeButtonProps {
  /** O tamanho atual. */
  escala: EscalaDoTexto;
  /** Recebe o próximo tamanho: 100 → 120 → 140 → 100. Quem guarda a escolha é o app. */
  onMudar: (proxima: EscalaDoTexto) => void;
}

export function proximaEscala(escala: EscalaDoTexto): EscalaDoTexto {
  if (escala === 100) return 120;
  if (escala === 120) return 140;
  return 100;
}

function nome(escala: EscalaDoTexto) {
  return escala === 140 ? 'Voltar o texto ao tamanho normal' : `Aumentar o texto, agora em ${escala}%`;
}

/** O "A+" do topo de toda tela. O leitor de tela ouve o nome com o tamanho atual, nunca "A mais". */
export function TextSizeButton({ escala, onMudar }: TextSizeButtonProps) {
  return (
    <AriaButton
      aria-label={nome(escala)}
      onPress={() => onMudar(proximaEscala(escala))}
      className={
        'inline-flex min-h-alvo min-w-12 flex-none cursor-pointer items-center justify-center rounded-controle px-2 ' +
        'border-(length:--bc-borda-controle) border-action-primary bg-surface-default text-botao font-bold text-action-primary ' +
        'transition-colors duration-rapida ease-out outline-none data-focus-visible:foco-visivel ' +
        'data-hovered:bg-action-primary-subtle data-pressed:bg-action-primary-subtle alto-contraste:border-3 alto-contraste:border-text-default'
      }
    >
      {/* O "A+" é um símbolo (WCAG 2.5.3 aceita texto simbólico): o nome é a ação, nunca "A mais". */}
      <span aria-hidden="true">A+</span>
    </AriaButton>
  );
}
