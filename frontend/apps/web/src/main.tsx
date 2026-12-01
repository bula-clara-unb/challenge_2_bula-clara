import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { createBrowserRouter, RouterProvider } from 'react-router';
import { rotas } from './App';
import { ErroDoCliente } from './dados';
import { iniciarPreferencias } from './estado/preferencias';
import './estilos.css';

iniciarPreferencias();

// Só tenta de novo, uma vez, quando a API não respondeu. Resposta fora do contrato não melhora repetindo.
const cliente = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (tentativas, erro) => tentativas < 1 && erro instanceof ErroDoCliente && erro.tipo === 'rede',
      refetchOnWindowFocus: false,
    },
  },
});
const roteador = createBrowserRouter(rotas);

const raiz = document.getElementById('raiz');
if (!raiz) throw new Error('index.html sem o elemento #raiz');

createRoot(raiz).render(
  <StrictMode>
    <QueryClientProvider client={cliente}>
      <RouterProvider router={roteador} />
    </QueryClientProvider>
  </StrictMode>,
);
