import { Alert } from '@bula-clara/ui';
import { useSaude } from '../dados';

/**
 * Aparece sempre que o /saude não confirmar LLM de verdade e bulas reais: carregando, com erro,
 * com o LLM mock ou com os dados de exemplo. Textos: Conteúdo e voz/Textos da interface.
 */
export function FaixaDeTeste() {
  const { data } = useSaude();
  const deVerdade = data !== undefined && data.llm !== 'mock' && !data.dados_de_exemplo;
  if (deVerdade) return null;
  return (
    <div className="px-4 pt-4">
      <Alert tom="info" nivelTitulo={2} titulo="Versão de teste">
        As respostas ainda não servem como orientação de saúde.
      </Alert>
    </div>
  );
}
