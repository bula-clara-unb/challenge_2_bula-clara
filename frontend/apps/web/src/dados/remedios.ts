import { z } from 'zod/mini';
import { pedir } from './cliente';
import { esquemaRemedioDaBase } from './contrato';

/** Os remédios da base (`GET /medicamentos`), para a busca de Meus remédios. Fica fora do index para não
 *  entrar no JavaScript inicial: só a tela Meus remédios, carregada sob demanda, usa. */
export function listarRemedios(sinal?: AbortSignal) {
  return pedir('/medicamentos', z.array(esquemaRemedioDaBase), { sinal });
}
