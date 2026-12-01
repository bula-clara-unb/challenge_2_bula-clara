import { useQuery } from '@tanstack/react-query';
import { z } from 'zod/mini';
import { pedir, TEMPO_MAXIMO } from './cliente';
import {
  esquemaFicha,
  esquemaRemedioDaBase,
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

export function listarRemedios(sinal?: AbortSignal) {
  return pedir('/medicamentos', z.array(esquemaRemedioDaBase), { sinal });
}

/** A saúde da API, usada pela faixa de teste e pelo aviso legal das telas de erro. */
export function useSaude() {
  return useQuery({ queryKey: ['saude'], queryFn: ({ signal }) => saude(signal), staleTime: 5 * 60_000 });
}
