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

/** Uma LLM na CPU pode levar dezenas de segundos: a pergunta espera até 90 s, o resto até 15 s. O OCR e o
 *  Whisper, também na CPU, esperam até 60 s. */
export const TEMPO_MAXIMO = { perguntar: 90_000, captura: 60_000, padrao: 15_000 } as const;

interface Pedido {
  metodo?: 'GET' | 'POST';
  /** JSON, ou FormData para enviar arquivo (a foto e o áudio): aí o navegador monta o multipart. */
  corpo?: unknown;
  tempoMaximoMs?: number;
  /** Para quem chamou poder cancelar (a pessoa saiu da tela ou mandou outra pergunta). */
  sinal?: AbortSignal;
}

/** Olha só o nome: um DOMException nem sempre é `instanceof Error` (outro realm, como no jsdom). */
export function foiCancelada(erro: unknown): boolean {
  return typeof erro === 'object' && erro !== null && 'name' in erro && erro.name === 'AbortError';
}

/** Sempre um AbortError, mesmo que quem chamou tenha cancelado com outro motivo (fica no `cause`). */
function cancelamento(sinal: AbortSignal): DOMException {
  const erro = new DOMException('Cancelada', 'AbortError');
  if (sinal.reason !== undefined) Object.defineProperty(erro, 'cause', { value: sinal.reason });
  return erro;
}

/** 408 e 429 passam (tempo, limite por IP); 5xx é a API fora do ar. O resto é pedido fora do contrato. */
function tipoDoStatus(status: number): TipoDeErro {
  return status >= 500 || status === 408 || status === 429 ? 'rede' : 'formato';
}

/** Em produção, a API fica em outra origem (docs/docker.md): `VITE_API_URL` é a base dela. Em dev fica vazia e o
 *  proxy do Vite atende o /api. Os caminhos são os mesmos nos dois casos, porque o Caddy também tira o /api. */
export function urlDaApi(caminho: string, base: string | undefined = import.meta.env.VITE_API_URL): string {
  return `${(base ?? '').replace(/\/+$/, '')}/api${caminho}`;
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

  // O tempo máximo e o cancelamento valem do pedido até o fim da leitura do corpo.
  let etapa: 'pedido' | 'corpo' = 'pedido';
  try {
    const resposta = await fetch(urlDaApi(caminho), {
      method: metodo,
      headers: corpo === undefined || corpo instanceof FormData ? undefined : { 'Content-Type': 'application/json' },
      body: corpo === undefined ? undefined : corpo instanceof FormData ? corpo : JSON.stringify(corpo),
      signal: controle.signal,
      cache: 'no-store',
    });
    if (!resposta.ok) throw new ErroDoCliente(tipoDoStatus(resposta.status), `A API respondeu ${resposta.status}`);
    etapa = 'corpo';
    const json: unknown = await resposta.json();
    const lido = esquema.safeParse(json);
    if (!lido.success) throw new ErroDoCliente('formato', 'A resposta está fora do contrato', { cause: lido.error });
    return lido.data;
  } catch (erro) {
    if (sinal?.aborted) throw cancelamento(sinal);
    if (erro instanceof ErroDoCliente) throw erro;
    if (etapa === 'corpo' && !controle.signal.aborted) {
      throw new ErroDoCliente('formato', 'A resposta não é JSON', { cause: erro });
    }
    throw new ErroDoCliente('rede', 'A API não respondeu', { cause: erro });
  } finally {
    clearTimeout(relogio);
    sinal?.removeEventListener('abort', aoCancelar);
  }
}
