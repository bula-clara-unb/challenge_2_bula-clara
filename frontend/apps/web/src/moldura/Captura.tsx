import { CameraCapture, OcrConfirm, TranscriptConfirm, VoiceRecorder } from '@bula-clara/ui';
import { useEffect, useRef, useState } from 'react';
import { ErroDoCliente, foiCancelada } from '../dados/cliente';
import { lerCaixa, transcrever } from '../dados/captura';
import { focarTituloPrincipal } from './foco';
import { ErroDaPergunta } from '../rotas/Resposta/ErroDaPergunta';

export type TipoDeCaptura = 'foto' | 'voz';

export interface CapturaProps {
  tipo: TipoDeCaptura;
  /** Só o "sim" da confirmação chama: a pergunta vai pelo mesmo caminho da caixa de texto. */
  onPerguntar: (pergunta: string) => void;
  /** Fechar a câmera ou o gravador: volta para a tela, sem perguntar nada. */
  onFechar: () => void;
  /** "Digitar o nome" ou "Escrever a pergunta": volta para a tela com o foco na caixa de pergunta. */
  onDigitar: () => void;
}

type Etapa =
  | { nome: 'capturando' }
  | { nome: 'lendo' }
  | { nome: 'confirmar'; lido: string | null; pergunta: string | null; foraDaBase?: boolean }
  | { nome: 'erro' };

/** A pergunta que a foto confirmada manda. Sem artigo enquanto o app não souber o gênero do nome
 *  (Textos da interface, Perguntar mais): "Para que serve losartana?" soa seca, mas nunca sai errada. */
export function perguntaDaFoto(nome: string): string {
  return `Para que serve ${nome.toLocaleLowerCase('pt-BR')}?`;
}

/**
 * Foto da caixa e pergunta falada (#49), por cima da tela atual e sem rota própria (docs/app-web.md).
 * Fluxo: captura → a API só lê (/ler-caixa, /transcrever) → a pessoa confirma → só então pergunta.
 * A foto e o áudio vivem só nesta função: vão para a API e não ficam em lugar nenhum (regra 5).
 */
export default function Captura({ tipo, onPerguntar, onFechar, onDigitar }: CapturaProps) {
  const [etapa, setEtapa] = useState<Etapa>({ nome: 'capturando' });
  // Muda a cada "tentar de novo": a câmera ou o gravador começam do zero.
  const [rodada, setRodada] = useState(0);
  const controle = useRef<AbortController | null>(null);

  // Foco no título da câmera ou do gravador (regra 6). Fica aqui, e não na Moldura, porque esta tela é lazy:
  // só quando ela monta o h1 existe, mesmo numa conexão lenta.
  useEffect(() => {
    focarTituloPrincipal();
  }, []);

  // "Tirar outra foto", "Gravar de novo" ou Esc na folha: a folha some e a câmera ou o gravador recomeçam.
  // O foco volta para o título deles, em vez de se perder no começo da página (regra 6).
  useEffect(() => {
    if (rodada > 0) focarTituloPrincipal();
  }, [rodada]);

  // Saiu da captura (fechou, confirmou ou trocou de tela) com uma leitura em andamento: cancela.
  useEffect(() => () => controle.current?.abort(), []);

  function recomecar() {
    controle.current?.abort();
    setRodada((r) => r + 1);
    setEtapa({ nome: 'capturando' });
  }

  async function enviar(arquivo: Blob) {
    controle.current?.abort();
    const atual = new AbortController();
    controle.current = atual;
    setEtapa({ nome: 'lendo' });
    try {
      if (tipo === 'foto') {
        const leitura = await lerCaixa(arquivo, atual.signal);
        const remedio = leitura.medicamento;
        setEtapa({
          nome: 'confirmar',
          lido: remedio ? [remedio.nome, leitura.concentracoes[0]].filter(Boolean).join(' ') : null,
          pergunta: remedio ? perguntaDaFoto(remedio.nome) : null,
          foraDaBase: !remedio && leitura.fora_da_base === true,
        });
      } else {
        const { texto } = await transcrever(arquivo, atual.signal);
        setEtapa({ nome: 'confirmar', lido: texto.trim(), pergunta: texto.trim() || null });
      }
    } catch (erro) {
      if (foiCancelada(erro)) return;
      // A API recusou o arquivo (foto ou áudio que não dá para ler, grande demais) ou respondeu fora do
      // contrato: para a pessoa, é o mesmo "não consegui ler", com a folha oferecendo outra foto ou gravação.
      // O erro da pergunta ("montar a resposta com segurança") não cabe aqui: a captura não responde nada.
      if (erro instanceof ErroDoCliente && erro.tipo === 'formato') {
        setEtapa({ nome: 'confirmar', lido: null, pergunta: null });
        return;
      }
      setEtapa({ nome: 'erro' });
    }
  }

  function confirmar() {
    if (etapa.nome !== 'confirmar' || !etapa.pergunta) return;
    onPerguntar(etapa.pergunta);
  }

  // Esc ou toque fora da folha: volta a fotografar ou gravar, sem perguntar.
  function aoFecharAFolha(aberta: boolean) {
    if (!aberta) recomecar();
  }

  const confirmando = etapa.nome === 'confirmar';
  return (
    <>
      {etapa.nome === 'erro' ? <ErroDaPergunta erro="rede" onTentarDeNovo={recomecar} /> : null}
      {tipo === 'foto' ? (
        <>
          <CameraCapture
            key={rodada}
            lendo={etapa.nome === 'lendo'}
            onFoto={(foto) => void enviar(foto)}
            onFechar={onFechar}
            onDigitar={onDigitar}
          />
          <OcrConfirm
            isOpen={confirmando}
            onOpenChange={aoFecharAFolha}
            medicamento={confirmando ? etapa.lido : null}
            foraDaBase={confirmando && etapa.foraDaBase === true}
            onConfirmar={confirmar}
            onDigitar={onDigitar}
            onTentarDeNovo={recomecar}
          />
        </>
      ) : (
        <>
          <VoiceRecorder key={rodada} onGravacao={(audio) => void enviar(audio)} onFechar={onFechar} onEscrever={onDigitar} />
          <TranscriptConfirm
            isOpen={confirmando}
            onOpenChange={aoFecharAFolha}
            transcricao={confirmando ? (etapa.lido ?? '') : ''}
            onConfirmar={confirmar}
            onEscrever={onDigitar}
            onGravarDeNovo={recomecar}
          />
        </>
      )}
    </>
  );
}
