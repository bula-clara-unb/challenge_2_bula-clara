import { EmergencyBar, InputDock, SkipLink, TextSizeButton, TopBar, type DestinoPrincipal } from '@bula-clara/ui';
import { useEffect, type ReactNode } from 'react';
import { mudarEscala, usePreferencias } from '../estado/preferencias';
import { LIMITE_DA_PERGUNTA } from '../dados';
import { FaixaDeTeste } from './FaixaDeTeste';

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
        {children}
      </main>
      {rodape ? (
        <div className="sticky bottom-0">
          {rodape.onPerguntar ? (
            <InputDock destinoAtual={rodape.destino} onPerguntar={rodape.onPerguntar} rotuloCampo={rodape.rotuloCampo} exemplo={rodape.exemplo} limiteDeCaracteres={LIMITE_DA_PERGUNTA} />
          ) : (
            <InputDock destinoAtual={rodape.destino} onPerguntar={() => undefined} mostrarCaixa={false} />
          )}
        </div>
      ) : null}
    </div>
  );
}
