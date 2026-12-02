import { pedir, TEMPO_MAXIMO } from './cliente';
import { esquemaLeituraDaCaixa, esquemaTranscricao } from './contrato';

// A foto e o áudio vão para a API e não ficam em lugar nenhum do app (regra 5): nada de cache, de
// localStorage ou de URL. Fica fora do index para não entrar no JavaScript inicial: só a captura,
// carregada sob demanda, usa.

/** Manda a foto da caixa ao `POST /ler-caixa`, que só lê o nome (não responde nada). */
export function lerCaixa(foto: Blob, sinal?: AbortSignal) {
  const corpo = new FormData();
  corpo.append('imagem', foto, 'caixa.jpg');
  return pedir('/ler-caixa', esquemaLeituraDaCaixa, {
    metodo: 'POST',
    corpo,
    tempoMaximoMs: TEMPO_MAXIMO.captura,
    sinal,
  });
}

/** Extensão pelo tipo que o navegador gravou (webm no Chrome e no Android, mp4 no iPhone). */
function extensao(tipo: string): string {
  if (tipo.includes('mp4')) return 'm4a';
  if (tipo.includes('ogg')) return 'ogg';
  return 'webm';
}

/** Manda a pergunta falada ao `POST /transcrever`, que só transcreve (não responde nada). */
export function transcrever(audio: Blob, sinal?: AbortSignal) {
  const corpo = new FormData();
  corpo.append('audio', audio, `pergunta.${extensao(audio.type)}`);
  return pedir('/transcrever', esquemaTranscricao, {
    metodo: 'POST',
    corpo,
    tempoMaximoMs: TEMPO_MAXIMO.captura,
    sinal,
  });
}
