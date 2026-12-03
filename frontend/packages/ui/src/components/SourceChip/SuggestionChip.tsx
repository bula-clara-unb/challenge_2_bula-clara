import { Button as AriaButton } from 'react-aria-components';
import { classesDoChip } from './classes';

// Fica num arquivo separado do SourceChip: a primeira tela do app usa só a sugestão, e assim o ícone
// do SourceChip não entra no JavaScript inicial (orçamento em apps/web/scripts/orcamento.mjs).

export interface SuggestionChipProps {
  /** A pergunta sugerida, saída de um modelo fixo ("Como tomar a losartana?"). */
  children: string;
  /** Faz a pergunta. */
  onPress: () => void;
}

/** Sugestão de "Perguntar mais" e exemplo da primeira visita: o mesmo visual do SourceChip, sem ícone. */
export function SuggestionChip({ children, onPress }: SuggestionChipProps) {
  return (
    <AriaButton onPress={onPress} className={classesDoChip}>
      {children}
    </AriaButton>
  );
}
