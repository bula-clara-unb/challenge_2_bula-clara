import { Heading } from '@bula-clara/ui';
import { Moldura } from '../../moldura/Moldura';

/** Só o título por enquanto: a tela é da issue de Sobre. */
export function Sobre() {
  return (
    <Moldura titulo="Sobre" rodape={{ destino: 'sobre' }}>
      <Heading nivel={1}>Sobre</Heading>
    </Moldura>
  );
}
