import { Camera, X } from '@phosphor-icons/react';
import { useEffect, useId, useRef, useState, type RefObject } from 'react';
import { Alert } from '../Alert';
import { Button } from '../Button';

export interface CameraCaptureProps {
  /** Recebe a foto (JPEG) para o app mandar ao /ler-caixa. A foto não é guardada. */
  onFoto: (foto: Blob) => void;
  /** Fecha a câmera e volta para onde a pessoa estava. */
  onFechar: () => void;
  /** O caminho por digitação, sempre disponível. */
  onDigitar: () => void;
  /** A foto já foi entregue e o app espera o /ler-caixa: avisa "Lendo a caixa…" e trava "Tirar foto". */
  lendo?: boolean;
}

type EstadoDaCamera = 'pedindo' | 'pronta' | 'negada' | 'indisponivel';

/** Câmera traseira, quando houver. */
const PEDIDO: MediaStreamConstraints = { video: { facingMode: { ideal: 'environment' } }, audio: false };

/** O aviso no pé da moldura: guia antes da foto, espera depois dela. */
const GUIA = 'Enquadre o nome do remédio aqui';
const LENDO = 'Lendo a caixa…';
// O visor encolhe para "Tirar foto" caber inteiro na tela sem rolar (#66), mas nunca abaixo disto.
const VISOR_MINIMO_PX = 192;
const FOLGA_PX = 16;

/**
 * Altura máxima do visor para o botão logo abaixo dele aparecer inteiro na primeira tela, sem rolar.
 * Mede a posição do visor na página e a altura do botão: com faixas em cima, letra em 140% ou tela baixa,
 * o visor diminui em vez de empurrar o botão para fora (iPhone com a faixa "Versão de teste").
 */
function useVisorQueCabe(visor: RefObject<HTMLDivElement | null>, ativo: boolean) {
  const [maximo, setMaximo] = useState<number | undefined>(undefined);
  useEffect(() => {
    const elemento = visor.current;
    if (!ativo || !elemento || typeof window === 'undefined') return;
    const medir = () => {
      const topo = elemento.getBoundingClientRect().top + window.scrollY;
      const botao = elemento.nextElementSibling?.getBoundingClientRect().height ?? 0;
      const livre = window.innerHeight - topo - botao - 2 * FOLGA_PX;
      setMaximo(Math.max(VISOR_MINIMO_PX, Math.min(livre, window.innerHeight * 0.6)));
    };
    medir();
    window.addEventListener('resize', medir);
    // A letra maior (A+) muda a altura do que vem antes do visor sem mudar a janela.
    const observador = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(medir);
    observador?.observe(document.body);
    return () => {
      window.removeEventListener('resize', medir);
      observador?.disconnect();
    };
  }, [visor, ativo]);
  return maximo;
}

/**
 * Visor para fotografar a caixa do remédio. Se a câmera for negada ou não existir, explica o que
 * houve e oferece a digitação. A câmera desliga quando o componente sai da tela.
 */
export function CameraCapture({ onFoto, onFechar, onDigitar, lendo = false }: CameraCaptureProps) {
  const idTitulo = useId();
  const video = useRef<HTMLVideoElement>(null);
  const visor = useRef<HTMLDivElement>(null);
  const [estado, setEstado] = useState<EstadoDaCamera>('pedindo');

  useEffect(() => {
    let fluxo: MediaStream | null = null;
    let ativo = true;
    const midia = typeof navigator === 'undefined' ? undefined : navigator.mediaDevices;
    if (!midia?.getUserMedia) {
      queueMicrotask(() => setEstado('indisponivel'));
      return;
    }
    midia.getUserMedia(PEDIDO).then(
      (recebido) => {
        if (!ativo) {
          for (const trilha of recebido.getTracks()) trilha.stop();
          return;
        }
        fluxo = recebido;
        if (video.current) video.current.srcObject = recebido;
        setEstado('pronta');
      },
      (erro: unknown) => {
        if (!ativo) return;
        const negada = erro instanceof DOMException && (erro.name === 'NotAllowedError' || erro.name === 'SecurityError');
        setEstado(negada ? 'negada' : 'indisponivel');
      },
    );
    return () => {
      ativo = false;
      for (const trilha of fluxo?.getTracks() ?? []) trilha.stop();
    };
  }, []);

  function fotografar() {
    const quadro = video.current;
    if (!quadro) return;
    const canvas = document.createElement('canvas');
    canvas.width = quadro.videoWidth || 1280;
    canvas.height = quadro.videoHeight || 960;
    canvas.getContext('2d')?.drawImage(quadro, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((foto) => {
      if (foto) onFoto(foto);
    }, 'image/jpeg');
  }

  const semCamera = estado === 'negada' || estado === 'indisponivel';
  const alturaDoVisor = useVisorQueCabe(visor, !semCamera);

  return (
    <section aria-labelledby={idTitulo} className="flex flex-col gap-4">
      <div className="flex items-center gap-3">
        <Button variante="discreta" icone={X} onPress={onFechar}>
          Fechar
        </Button>
        <h1 id={idTitulo} className="text-titulo-3 font-bold">
          Foto da caixa
        </h1>
      </div>

      {semCamera ? (
        <Alert
          tom="info"
          anunciar="polite"
          nivelTitulo={2}
          titulo={estado === 'negada' ? 'A câmera está bloqueada para o Bula Clara' : 'Não achei uma câmera neste aparelho'}
        >
          <p>Você pode digitar o nome do remédio.</p>
          {estado === 'negada' ? (
            <p className="mt-1 text-apoio">Se quiser usar a câmera, libere nos ajustes do seu navegador.</p>
          ) : null}
        </Alert>
      ) : (
        <div
          ref={visor}
          style={alturaDoVisor === undefined ? undefined : { maxHeight: alturaDoVisor }}
          className="relative aspect-3/4 max-h-[60dvh] w-full overflow-hidden rounded-painel bg-sobreposicao-fundo"
        >
          <video ref={video} autoPlay muted playsInline className="size-full object-cover" />
          <div className="pointer-events-none absolute inset-6 flex items-end justify-center rounded-controle border-3 border-dashed border-text-on-solid">
            {/* Uma região aria-live só, montada com a câmera: trocar o texto faz o leitor de tela anunciar a espera.
                Fica dentro do visor, sem somar altura à tela, para não empurrar "Tirar foto" para baixo. */}
            <p
              aria-live="polite"
              className="mb-3 flex items-center gap-2 rounded-controle bg-sobreposicao-fundo px-3 py-1 text-apoio font-bold text-text-on-solid"
            >
              {lendo ? (
                <span
                  aria-hidden="true"
                  className="size-4 shrink-0 animate-spin rounded-full border-2 border-text-on-solid border-r-transparent motion-reduce:animate-none"
                />
              ) : null}
              {lendo ? LENDO : GUIA}
            </p>
          </div>
        </div>
      )}

      {semCamera ? null : (
        <Button larguraTotal icone={Camera} isDisabled={estado !== 'pronta' || lendo} onPress={fotografar}>
          Tirar foto
        </Button>
      )}
      {/* A chave troca o botão inteiro: sem ela, a transição de cor passaria por um meio-termo sem contraste. */}
      <Button
        key={semCamera ? 'principal' : 'alternativa'}
        larguraTotal
        variante={semCamera ? 'primaria' : 'discreta'}
        onPress={onDigitar}
      >
        Digitar o nome
      </Button>
    </section>
  );
}
