import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { z } from 'zod/mini';
import { ErroDoCliente, foiCancelada, pedir } from './cliente';

const esquema = z.strictObject({ ok: z.boolean() });

function respostaJson(corpo: unknown, status = 200) {
  return new Response(JSON.stringify(corpo), { status, headers: { 'Content-Type': 'application/json' } });
}

/** fetch que só termina quando o sinal for cancelado. */
function fetchParado() {
  return vi.fn((_url: string, opcoes: RequestInit) =>
    new Promise<Response>((_resolve, rejeitar) => {
      opcoes.signal?.addEventListener('abort', () => rejeitar(opcoes.signal?.reason));
    }),
  );
}

describe('pedir', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('chama /api e valida a resposta', async () => {
    const fetch = vi.fn(async () => respostaJson({ ok: true }));
    vi.stubGlobal('fetch', fetch);
    await expect(pedir('/saude', esquema)).resolves.toEqual({ ok: true });
    expect(fetch).toHaveBeenCalledWith('/api/saude', expect.objectContaining({ method: 'GET', cache: 'no-store' }));
  });

  it('manda o corpo em JSON no POST', async () => {
    const fetch = vi.fn(async () => respostaJson({ ok: true }));
    vi.stubGlobal('fetch', fetch);
    await pedir('/perguntar', esquema, { metodo: 'POST', corpo: { pergunta: 'x' } });
    expect(fetch).toHaveBeenCalledWith(
      '/api/perguntar',
      expect.objectContaining({ body: '{"pergunta":"x"}', headers: { 'Content-Type': 'application/json' } }),
    );
  });

  it('resposta fora do contrato é erro de formato', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => respostaJson({ ok: 'sim' })));
    await expect(pedir('/saude', esquema)).rejects.toMatchObject({ tipo: 'formato' });
  });

  it('erro 500 é erro de rede; 422 é de formato', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => respostaJson({}, 500)));
    await expect(pedir('/saude', esquema)).rejects.toMatchObject({ tipo: 'rede' });
    vi.stubGlobal('fetch', vi.fn(async () => respostaJson({}, 422)));
    await expect(pedir('/saude', esquema)).rejects.toMatchObject({ tipo: 'formato' });
  });

  it('passou do tempo máximo, é erro de rede', async () => {
    vi.stubGlobal('fetch', fetchParado());
    const pedido = pedir('/perguntar', esquema, { tempoMaximoMs: 90_000 });
    const conferencia = expect(pedido).rejects.toBeInstanceOf(ErroDoCliente);
    await vi.advanceTimersByTimeAsync(90_000);
    await conferencia;
  });

  it('cancelado por quem chamou, não é erro de tela', async () => {
    vi.stubGlobal('fetch', fetchParado());
    const controle = new AbortController();
    const pedido = pedir('/perguntar', esquema, { sinal: controle.signal });
    controle.abort();
    const erro = await pedido.catch((e: unknown) => e);
    expect(foiCancelada(erro)).toBe(true);
    expect(erro).not.toBeInstanceOf(ErroDoCliente);
  });
});
