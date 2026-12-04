import { EmergencyBar, InputDock, SkipLink, TextSizeButton, TopBar, type DestinoPrincipal } from '@bula-clara/ui';
import { lazy, Suspense, useEffect, useRef, useState, type ReactNode } from 'react';
import { mudarEscala, usePreferencias } from '../estado/preferencias';
import { LIMITE_DA_PERGUNTA } from '../dados';
import type { TipoDeCaptura } from './Captura';
import { FaixaDeTeste } from './FaixaDeTeste';
import { focarTituloPrincipal } from './foco';

// A foto e a voz (#49) carregam só quando a pessoa toca na câmera ou no microfone: fora do JavaScript inicial.
const Captura = lazy(() => import('./Captura'));

export interface MolduraProps {
  /** Nome da tela no título da aba ("Bula Clara · Resposta"). Nunca leva nome de remédio. */
  titulo: string;
  /** `nome`: "Bula Clara" à esquerda. `voltar`: o "Voltar" (ficha). */
  topo?: 'nome' | 'voltar';
  onVoltar?: () => void;
  /** A faixa "Emergência? Ligue 192". Só a tela de emergência tira, porque o cartão já é a emergência. */
  faixaDeEmergencia?: boolean;
  /** A navegação de baixo e, se vier `onPerguntar`, a caixa de pergunta. `null`: nada embaixo. */
  rodape?: {
    destino: DestinoPrincipal;
    onPerguntar?: (pergunta: string) => void;
    rotuloCampo?: string;
    /** O texto dentro do campo vazio. Na Resposta: "Outra pergunta…". */
    exemplo?: string;
  } | null;
  children: ReactNode;
}

/** O que o canvas repete em toda tela (docs/app-web.md, seção Moldura). */
export function Moldura({
  titulo,
  topo = 'nome',
  onVoltar,
  faixaDeEmergencia = true,
  rodape = null,
  children,
}: MolduraProps) {
  const { escala } = usePreferencias();
  const [captura, setCaptura] = useState<TipoDeCaptura | null>(null);
  const rodapeRef = useRef<HTMLDivElement>(null);
  // Para onde o foco vai depois que a captura fecha: a caixa de pergunta ("Digitar o nome") ou o título.
  const focoAoVoltar = useRef<'caixa' | 'titulo' | null>(null);
  const onPerguntar = rodape?.onPerguntar;

  useEffect(() => {
    // Ao abrir, quem foca o título é a própria Captura: ela é lazy, e na 1ª vez o h1 dela ainda não existe aqui.
    if (captura) return;
    const destino = focoAoVoltar.current;
    focoAoVoltar.current = null;
    if (destino === 'caixa') rodapeRef.current?.querySelector<HTMLElement>('input, textarea')?.focus();
    else if (destino === 'titulo') focarTituloPrincipal();
  }, [captura]);

  function fecharCaptura(foco: 'caixa' | 'titulo') {
    focoAoVoltar.current = foco;
    setCaptura(null);
  }

  useEffect(() => {
    document.title = `Bula Clara · ${titulo}`;
  }, [titulo]);

  return (
    <div className="flex min-h-dvh flex-col bg-surface-default">
      <SkipLink />
      <TopBar onVoltar={topo === 'voltar' ? onVoltar : undefined}>
        <TextSizeButton escala={escala} onMudar={mudarEscala} />
      </TopBar>
      {faixaDeEmergencia ? <EmergencyBar /> : null}
      <FaixaDeTeste />
      <main id="conteudo" className="flex flex-1 flex-col gap-4 px-4 py-6 outline-none">
        {captura && onPerguntar ? (
          <Suspense fallback={null}>
            <Captura
              tipo={captura}
              onPerguntar={(pergunta) => {
                setCaptura(null);
                onPerguntar(pergunta);
              }}
              onFechar={() => fecharCaptura('titulo')}
              onDigitar={() => fecharCaptura('caixa')}
            />
          </Suspense>
        ) : null}
        {/* A tela continua montada (e com o seu estado) por baixo da captura, só escondida. */}
        <div className={captura ? 'hidden' : 'contents'}>{children}</div>
      </main>
      {rodape && !captura ? (
        <div ref={rodapeRef} className="sticky bottom-0">
          {rodape.onPerguntar ? (
            <InputDock
              destinoAtual={rodape.destino}
              onPerguntar={rodape.onPerguntar}
              rotuloCampo={rodape.rotuloCampo}
              exemplo={rodape.exemplo}
              limiteDeCaracteres={LIMITE_DA_PERGUNTA}
              onAbrirCamera={() => setCaptura('foto')}
              onGravar={() => setCaptura('voz')}
            />
          ) : (
            <InputDock destinoAtual={rodape.destino} onPerguntar={() => undefined} mostrarCaixa={false} />
          )}
        </div>
      ) : null}
    </div>
  );
}
