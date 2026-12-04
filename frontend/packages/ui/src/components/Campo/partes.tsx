// Peças internas dos campos do grupo B (não são exportadas pelo pacote).
import { Warning } from '@phosphor-icons/react';
import type { ReactNode } from 'react';
import { FieldError, Label, Text, type ValidationResult } from 'react-aria-components';

export type MensagemErro = string | ((validacao: ValidationResult) => string);

// As classes ficam em ./classes, sem React Aria: o InputDock, que está na primeira tela do app, só precisa
// delas. Importar este arquivo levaria o FieldError e o resto destas peças para o JavaScript inicial.
export { classesDaEntrada, classesDoCampo } from './classes';

export function Rotulo({ children }: { children: ReactNode }) {
  return <Label className="text-corpo font-bold text-text-default">{children}</Label>;
}

export function Descricao({ children }: { children?: ReactNode }) {
  if (!children) return null;
  return (
    <Text slot="description" className="text-apoio text-text-muted">
      {children}
    </Text>
  );
}

/**
 * A região aria-live fica sempre montada: assim o leitor de tela anuncia o erro quando ele aparece.
 * O FieldError só desenha alguma coisa quando o campo está inválido.
 */
export function ErroDoCampo({ mensagem }: { mensagem?: MensagemErro | undefined }) {
  return (
    <div aria-live="polite">
      <FieldError className="flex items-center gap-1 text-apoio font-bold text-campo-texto-erro">
        {(validacao) => (
          <>
            <Warning size="1.5rem" weight="bold" aria-hidden="true" focusable="false" className="shrink-0" />
            {typeof mensagem === 'function' ? mensagem(validacao) : (mensagem ?? validacao.validationErrors.join(' '))}
          </>
        )}
      </FieldError>
    </div>
  );
}
