import { Heading } from '@bula-clara/ui';
import { Moldura } from '../../moldura/Moldura';

/** Só o título por enquanto: a tela é da issue de Meus remédios. */
export function MeusRemedios() {
  return (
    <Moldura titulo="Meus remédios" rodape={{ destino: 'remedios' }}>
      <Heading nivel={1}>Meus remédios</Heading>
    </Moldura>
  );
}
