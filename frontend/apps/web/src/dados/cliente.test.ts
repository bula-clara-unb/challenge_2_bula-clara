import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { z } from 'zod/mini';
import { ErroDoCliente, foiCancelada, pedir, urlDaApi } from './cliente';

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

/** fetch que responde 200 na hora, mas cujo corpo só chega se ninguém cancelar (como o fetch de verdade). */
function fetchComCorpoParado() {
  return vi.fn(async (_url: string, opcoes: RequestInit) => ({
    ok: true,
    status: 200,
    json: () =>
      new Promise<unknown>((_resolve, rejeitar) => {
        opcoes.signal?.addEventListener('abort', () => rejeitar(opcoes.signal?.reason));
      }),
  }));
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
    const conferencia = Promise.all([
      expect(pedido).rejects.toBeInstanceOf(ErroDoCliente),
      expect(pedido).rejects.toMatchObject({ tipo: 'rede' }),
    ]);
    await vi.advanceTimersByTimeAsync(90_000);
    await conferencia;
  });

  it('o tempo máximo vale também enquanto o corpo chega', async () => {
    vi.stubGlobal('fetch', fetchComCorpoParado());
    const pedido = pedir('/perguntar', esquema, { tempoMaximoMs: 90_000 });
    const conferencia = expect(pedido).rejects.toMatchObject({ tipo: 'rede' });
    await vi.advanceTimersByTimeAsync(90_000);
    await conferencia;
  });

  it('cancelado enquanto o corpo chega, também é cancelamento', async () => {
    vi.stubGlobal('fetch', fetchComCorpoParado());
    const controle = new AbortController();
    const pedido = pedir('/perguntar', esquema, { sinal: controle.signal });
    await vi.advanceTimersByTimeAsync(0);
    controle.abort();
    const erro = await pedido.catch((e: unknown) => e);
    expect(foiCancelada(erro)).toBe(true);
    expect(erro).not.toBeInstanceOf(ErroDoCliente);
  });

  it('sinal já cancelado nem chama a API', async () => {
    const fetch = vi.fn(async () => respostaJson({ ok: true }));
    vi.stubGlobal('fetch', fetch);
    const controle = new AbortController();
    controle.abort();
    const erro = await pedir('/saude', esquema, { sinal: controle.signal }).catch((e: unknown) => e);
    expect(foiCancelada(erro)).toBe(true);
    expect(fetch).not.toHaveBeenCalled();
  });

  it('cancelado com um motivo próprio, ainda é reconhecido como cancelamento', async () => {
    vi.stubGlobal('fetch', fetchParado());
    const controle = new AbortController();
    const pedido = pedir('/perguntar', esquema, { sinal: controle.signal });
    controle.abort('saiu da tela');
    const erro = await pedido.catch((e: unknown) => e);
    expect(foiCancelada(erro)).toBe(true);
    expect(erro).toBeInstanceOf(DOMException);
    expect(erro).toMatchObject({ name: 'AbortError', cause: 'saiu da tela' });
  });

  it('falha de rede no fetch é erro de rede', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => Promise.reject(new TypeError('Failed to fetch'))));
    await expect(pedir('/saude', esquema)).rejects.toMatchObject({ tipo: 'rede' });
  });

  it('408 e 429 são passageiros: erro de rede', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => respostaJson({}, 429)));
    await expect(pedir('/saude', esquema)).rejects.toMatchObject({ tipo: 'rede' });
    vi.stubGlobal('fetch', vi.fn(async () => respostaJson({}, 408)));
    await expect(pedir('/saude', esquema)).rejects.toMatchObject({ tipo: 'rede' });
  });

  it('corpo que não é JSON é erro de formato', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response('<html>', { status: 200 })));
    await expect(pedir('/saude', esquema)).rejects.toMatchObject({ tipo: 'formato' });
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

describe('urlDaApi', () => {
  it('sem base (dev), usa o /api do proxy do Vite', () => {
    expect(urlDaApi('/saude', '')).toBe('/api/saude');
    expect(urlDaApi('/saude', undefined)).toBe('/api/saude');
  });

  it('com a base da produção, chama a VM direto, sem barra dobrada', () => {
    expect(urlDaApi('/perguntar', 'https://bula-clara.spaincentral.cloudapp.azure.com/')).toBe(
      'https://bula-clara.spaincentral.cloudapp.azure.com/api/perguntar',
    );
  });
});
