import { useQuery } from '@tanstack/react-query';
import { pedir, TEMPO_MAXIMO } from './cliente';
import {
  esquemaFicha,
  esquemaResposta,
  esquemaSaude,
  type PerguntaEnviada,
} from './contrato';

export * from './contrato';
export { ErroDoCliente, foiCancelada, type TipoDeErro } from './cliente';

export function saude(sinal?: AbortSignal) {
  return pedir('/saude', esquemaSaude, { sinal });
}

export function perguntar(entrada: PerguntaEnviada, sinal?: AbortSignal) {
  return pedir('/perguntar', esquemaResposta, {
    metodo: 'POST',
    corpo: entrada,
    tempoMaximoMs: TEMPO_MAXIMO.perguntar,
    sinal,
  });
}

export function buscarFicha(id: string, sinal?: AbortSignal) {
  return pedir(`/medicamentos/${encodeURIComponent(id)}`, esquemaFicha, { sinal });
}

// listarRemedios fica em ./remedios e é importado direto de lá: só a tela Meus remédios usa, e ela carrega
// sob demanda. Reexportar aqui o levaria para o JavaScript inicial.

/** A saúde da API, usada pela faixa de teste e pelo aviso legal das telas de erro. */
export function useSaude() {
  return useQuery({ queryKey: ['saude'], queryFn: ({ signal }) => saude(signal), staleTime: 5 * 60_000 });
}
