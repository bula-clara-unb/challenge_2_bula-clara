import { ToastRegion } from '@bula-clara/ui';
import { useEffect, useRef } from 'react';
import { RouterProvider as AriaRouterProvider } from 'react-aria-components';
import { Navigate, Outlet, useHref, useLocation, useNavigate, type RouteObject } from 'react-router';
import { cancelarPerguntaEmAndamento } from './estado/respostas';
import { focarTituloPrincipal } from './moldura/foco';
import { MeusRemedios } from './rotas/MeusRemedios/MeusRemedios';
import { Perguntar } from './rotas/Perguntar/Perguntar';
import { Sobre } from './rotas/Sobre/Sobre';

/** Ao trocar de tela, o foco vai para o título (regra 6). Na primeira tela, o navegador decide. */
function useFocoAoNavegar() {
  const { key } = useLocation();
  const primeira = useRef(true);
  useEffect(() => {
    if (primeira.current) {
      primeira.current = false;
      return;
    }
    focarTituloPrincipal();
  }, [key]);
}

/** Saiu de /resposta com uma pergunta em andamento: ela é cancelada. */
function useCancelarAoSairDaResposta() {
  const { pathname } = useLocation();
  useEffect(() => {
    if (pathname !== '/resposta') cancelarPerguntaEmAndamento();
  }, [pathname]);
}

function RaizDoApp() {
  const navigate = useNavigate();
  useFocoAoNavegar();
  useCancelarAoSairDaResposta();
  return (
    <AriaRouterProvider navigate={navigate} useHref={useHref}>
      <Outlet />
      <ToastRegion />
    </AriaRouterProvider>
  );
}

export const rotas: RouteObject[] = [
  {
    element: <RaizDoApp />,
    children: [
      { index: true, element: <Perguntar /> },
      { path: 'resposta', element: <div /> },
      { path: 'meus-remedios', element: <MeusRemedios /> },
      { path: 'sobre', element: <Sobre /> },
      { path: '*', element: <Navigate to="/" replace /> },
    ],
  },
];
