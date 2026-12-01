import type { z } from 'zod/mini';

/** `rede`: a API não respondeu a tempo ou caiu. `formato`: respondeu algo fora do contrato. */
export type TipoDeErro = 'rede' | 'formato';

export class ErroDoCliente extends Error {
  readonly tipo: TipoDeErro;

  constructor(tipo: TipoDeErro, mensagem: string, opcoes?: ErrorOptions) {
    super(mensagem, opcoes);
    this.name = 'ErroDoCliente';
    this.tipo = tipo;
  }
}

/** Uma LLM na CPU pode levar dezenas de segundos: a pergunta espera até 90 s, o resto até 15 s. */
export const TEMPO_MAXIMO = { perguntar: 90_000, padrao: 15_000 } as const;

interface Pedido {
  metodo?: 'GET' | 'POST';
  corpo?: unknown;
  tempoMaximoMs?: number;
  /** Para quem chamou poder cancelar (a pessoa saiu da tela ou mandou outra pergunta). */
  sinal?: AbortSignal;
}

export function foiCancelada(erro: unknown): boolean {
  return erro instanceof Error && erro.name === 'AbortError';
}

function cancelamento(sinal: AbortSignal): unknown {
  return sinal.reason ?? new DOMException('Cancelada', 'AbortError');
}

/** Chama a API em /api, com tempo máximo, cancelamento e validação pelo contrato. */
export async function pedir<T>(
  caminho: string,
  esquema: z.ZodMiniType<T>,
  { metodo = 'GET', corpo, tempoMaximoMs = TEMPO_MAXIMO.padrao, sinal }: Pedido = {},
): Promise<T> {
  if (sinal?.aborted) throw cancelamento(sinal);
  const controle = new AbortController();
  const aoCancelar = () => controle.abort(sinal ? cancelamento(sinal) : undefined);
  sinal?.addEventListener('abort', aoCancelar, { once: true });
  const relogio = setTimeout(() => controle.abort(new DOMException('Tempo esgotado', 'TimeoutError')), tempoMaximoMs);

  let resposta: Response;
  try {
    resposta = await fetch(`/api${caminho}`, {
      method: metodo,
      headers: corpo === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: corpo === undefined ? undefined : JSON.stringify(corpo),
      signal: controle.signal,
      cache: 'no-store',
    });
  } catch (erro) {
    if (sinal?.aborted) throw cancelamento(sinal);
    throw new ErroDoCliente('rede', 'A API não respondeu', { cause: erro });
  } finally {
    clearTimeout(relogio);
    sinal?.removeEventListener('abort', aoCancelar);
  }

  if (!resposta.ok) {
    throw new ErroDoCliente(resposta.status >= 500 ? 'rede' : 'formato', `A API respondeu ${resposta.status}`);
  }
  let json: unknown;
  try {
    json = await resposta.json();
  } catch (erro) {
    throw new ErroDoCliente('formato', 'A resposta não é JSON', { cause: erro });
  }
  const lido = esquema.safeParse(json);
  if (!lido.success) throw new ErroDoCliente('formato', 'A resposta está fora do contrato', { cause: lido.error });
  return lido.data;
}
