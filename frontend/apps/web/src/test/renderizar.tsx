import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router';
import { rotas } from '../App';

/** Monta o app inteiro numa rota, com o roteador em memória e sem repetir pedidos que falham. */
export function renderizar(caminho = '/', estado?: unknown) {
  const roteador = createMemoryRouter(rotas, { initialEntries: [{ pathname: caminho, state: estado }] });
  const cliente = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const resultado = render(
    <QueryClientProvider client={cliente}>
      <RouterProvider router={roteador} />
    </QueryClientProvider>,
  );
  return { ...resultado, roteador, cliente };
}
