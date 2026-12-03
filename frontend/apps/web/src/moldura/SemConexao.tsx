import { ArrowClockwise } from '@phosphor-icons/react';
import { Alert, Button } from '@bula-clara/ui';
import { Moldura } from './Moldura';

/**
 * Tela sem conexão (Padrões/Erros e Conteúdo e voz/Textos da interface).
 * Carregada sob demanda para não levar o ícone ao JavaScript inicial.
 */
export default function SemConexao({ onTentarDeNovo }: { onTentarDeNovo: () => void }) {
  return (
    <Moldura titulo="Sem conexão" rodape={null}>
      <Alert tom="info" anunciar="polite" nivelTitulo={2} titulo="Sem conexão: preciso da internet para ler a bula." />
      <div>
        <Button variante="secundaria" icone={ArrowClockwise} onPress={onTentarDeNovo}>
          Tentar de novo
        </Button>
      </div>
    </Moldura>
  );
}
