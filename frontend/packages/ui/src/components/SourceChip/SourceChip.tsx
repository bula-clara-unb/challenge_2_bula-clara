import { FileText } from '@phosphor-icons/react';
import { Button as AriaButton } from 'react-aria-components';
import { classesDoChip } from './classes';

export interface SourceChipProps {
  /** O número da citação na explicação ([1], [2]…). */
  numero?: number;
  /** De qual bula é o trecho ("Losartana"). */
  remedio: string;
  /** Número da seção na bula (1 a 9, RDC 47/2009). */
  secao: number;
  /**
   * Abre a ficha do remédio na seção citada. É um botão, nunca um link: a ficha abre por estado de
   * navegação, sem o nome do remédio na URL.
   */
  onPress: () => void;
}

/** "[1] Na bula: Losartana · seção 4". Liga a citação ao trecho da bula. */
export function SourceChip({ numero, remedio, secao, onPress }: SourceChipProps) {
  return (
    <AriaButton onPress={onPress} className={classesDoChip}>
      <FileText size="1.5rem" weight="bold" aria-hidden="true" focusable="false" className="shrink-0" />
      <span>
        {numero ? `[${numero}] ` : ''}Na bula:{' '}
        <b className="font-bold">
          {remedio} · seção {secao}
        </b>
      </span>
    </AriaButton>
  );
}
