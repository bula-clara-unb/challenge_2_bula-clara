import { ToastRegion } from '@bula-clara/ui';
import { useQueryClient } from '@tanstack/react-query';
import { lazy, Suspense, useEffect, useRef } from 'react';
import { RouterProvider as AriaRouterProvider } from 'react-aria-components';
import { Navigate, Outlet, useHref, useLocation, useNavigate, type RouteObject } from 'react-router';
import { tentarReconectar, useSemConexao } from './estado/conexao';
import { cancelarPerguntaEmAndamento } from './estado/respostas';
import { focarTituloPrincipal, marcarNavegacaoNoApp } from './moldura/foco';
import { Perguntar } from './rotas/Perguntar/Perguntar';

// A Resposta usa muitos componentes do design system: carrega só quando precisa, para o JavaScript
// inicial caber no orçamento (docs/app-web.md). O foco ao chegar fica com a própria tela.
const Resposta = lazy(() => import('./rotas/Resposta/Resposta').then((m) => ({ default: m.Resposta })));
// A Ficha do remédio (#46) também carrega sob demanda: só se chega a ela por um chip da Resposta. O foco
// ao abrir fica com a tela (moldura/focoSobDemanda.ts).
const Remedio = lazy(() => import('./rotas/Remedio/Remedio'));
// Meus remédios (busca e consentimento) também carrega sob demanda; o foco ao abrir fica com a tela
// (moldura/focoSobDemanda.ts).
const MeusRemedios = lazy(() => import('./rotas/MeusRemedios/MeusRemedios'));
// Sobre também carrega sob demanda (Switch e textos); o foco ao abrir fica com a tela (moldura/focoSobDemanda.ts).
const Sobre = lazy(() => import('./rotas/Sobre/Sobre'));
// Sem conexão também carrega sob demanda (o service worker guarda no cache do shell), para não
// levar o ícone ArrowClockwise ao JavaScript inicial.
const SemConexao = lazy(() => import('./moldura/SemConexao'));

/**
 * Ao trocar de tela, o foco vai para o título (regra 6). Na primeira tela, o navegador decide.
 * Compara com a tela anterior em vez de contar efeitos: o StrictMode roda o efeito duas vezes.
 */
function useFocoAoNavegar() {
  const { key } = useLocation();
  const anterior = useRef(key);
  useEffect(() => {
    if (anterior.current === key) return;
    anterior.current = key;
    marcarNavegacaoNoApp();
    focarTituloPrincipal();
  }, [key]);
}

/**
 * Saiu de /resposta com uma pergunta em andamento: ela é cancelada. Voltar de uma resposta carregando
 * para um /resposta anterior não cancela, de propósito: é a mesma rota, a resposta cai na memória e o Avançar a mostra.
 */
function useCancelarAoSairDaResposta() {
  const { pathname } = useLocation();
  useEffect(() => {
    if (pathname !== '/resposta') cancelarPerguntaEmAndamento();
  }, [pathname]);
}

function RaizDoApp() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const semConexao = useSemConexao();
  useFocoAoNavegar();
  useCancelarAoSairDaResposta();
  return (
    <AriaRouterProvider navigate={navigate} useHref={useHref}>
      {semConexao ? (
        <Suspense fallback={null}>
          <SemConexao
            onTentarDeNovo={() => {
              if (tentarReconectar()) void queryClient.refetchQueries();
            }}
          />
        </Suspense>
      ) : (
        <Outlet />
      )}
      <ToastRegion />
    </AriaRouterProvider>
  );
}

export const rotas: RouteObject[] = [
  {
    element: <RaizDoApp />,
    children: [
      { index: true, element: <Perguntar /> },
      {
        path: 'resposta',
        element: (
          <Suspense fallback={null}>
            <Resposta />
          </Suspense>
        ),
      },
      {
        path: 'remedio',
        element: (
          <Suspense fallback={null}>
            <Remedio />
          </Suspense>
        ),
      },
      {
        path: 'meus-remedios',
        element: (
          <Suspense fallback={null}>
            <MeusRemedios />
          </Suspense>
        ),
      },
      {
        path: 'sobre',
        element: (
          <Suspense fallback={null}>
            <Sobre />
          </Suspense>
        ),
      },
      { path: '*', element: <Navigate to="/" replace /> },
    ],
  },
];
