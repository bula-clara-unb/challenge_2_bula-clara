import { vi } from 'vitest';

type Resposta = unknown | Error | (() => Promise<Response>);

/** Responde cada caminho da API ("/saude", "/perguntar") com o dado, o erro ou a função dada. */
export function simularApi(respostas: Record<string, Resposta>) {
  const fetch = vi.fn<(url: string, opcoes?: RequestInit) => Promise<Response>>(async (url) => {
    const resposta = respostas[url.replace(/^\/api/, '')];
    if (resposta === undefined || resposta instanceof Error) throw resposta ?? new TypeError('Failed to fetch');
    if (typeof resposta === 'function') return (resposta as () => Promise<Response>)();
    return new Response(JSON.stringify(resposta), { status: 200, headers: { 'Content-Type': 'application/json' } });
  });
  vi.stubGlobal('fetch', fetch);
  return fetch;
}
