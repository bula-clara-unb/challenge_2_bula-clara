import { Heading, Text } from '@bula-clara/ui';
import { Moldura } from '../../moldura/Moldura';

export function Perguntar() {
  return (
    <Moldura titulo="Perguntar" rodape={{ destino: 'perguntar' }}>
      <Heading nivel={1}>Tire sua dúvida sobre um remédio</Heading>
      <Text>Eu explico a bula oficial da ANVISA com palavras simples.</Text>
    </Moldura>
  );
}
