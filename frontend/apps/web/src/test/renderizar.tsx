import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render } from '@testing-library/react';
import { StrictMode } from 'react';
import { createMemoryRouter, RouterProvider } from 'react-router';
import { rotas } from '../App';

/**
 * Monta o app inteiro numa rota, com o roteador em memória e sem repetir pedidos que falham.
 * `strict` liga o StrictMode, que roda os efeitos duas vezes, como no `pnpm dev`.
 */
export function renderizar(caminho = '/', estado?: unknown, { strict = false } = {}) {
  const roteador = createMemoryRouter(rotas, { initialEntries: [{ pathname: caminho, state: estado }] });
  const cliente = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const app = (
    <QueryClientProvider client={cliente}>
      <RouterProvider router={roteador} />
    </QueryClientProvider>
  );
  const resultado = render(strict ? <StrictMode>{app}</StrictMode> : app);
  return { ...resultado, roteador, cliente };
}
