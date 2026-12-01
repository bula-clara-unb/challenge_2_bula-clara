import { ArrowLeft } from '@phosphor-icons/react';
import type { ReactNode } from 'react';
import { Link as AriaLink } from 'react-aria-components';
import { Button } from '../Button';

export interface TopBarProps {
  /** Para onde o nome leva. O app usa o RouterProvider do React Aria para navegar sem recarregar. */
  inicio?: string;
  /** Mostra "Voltar" no lugar do nome (ficha do remédio). */
  onVoltar?: () => void;
  /** O que fica à direita: o TextSizeButton. */
  children?: ReactNode;
}

/** A barra do topo de toda tela, com o nome ou o "Voltar" à esquerda e o A+ à direita. */
export function TopBar({ inicio = '/', onVoltar, children }: TopBarProps) {
  let esquerda: ReactNode;
  if (onVoltar) {
    esquerda = (
      <Button variante="discreta" icone={ArrowLeft} onPress={onVoltar}>
        Voltar
      </Button>
    );
  } else {
    esquerda = (
      <AriaLink
        href={inicio}
        className="inline-flex min-h-alvo items-center rounded-controle text-titulo-3 font-bold text-action-primary no-underline outline-none data-focus-visible:foco-visivel"
      >
        Bula Clara
      </AriaLink>
    );
  }
  return (
    <header className="flex items-center justify-between gap-2 border-b-3 border-action-primary bg-surface-default px-4 py-3">
      {esquerda}
      <div className="flex items-center gap-2">{children}</div>
    </header>
  );
}
