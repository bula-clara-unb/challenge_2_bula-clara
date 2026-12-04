// As respostas da sessão, só na memória da página (regra 5). A navegação leva só o id.
import { useSyncExternalStore } from 'react';
import { ErroDoCliente, foiCancelada, perguntar, type Resposta, type TipoDeErro } from '../dados';
import { lerListaDeRemedios } from './listaDeRemedios';

export type EstadoDaPergunta =
  | { situacao: 'carregando'; pergunta: string }
  | { situacao: 'pronta'; pergunta: string; resposta: Resposta }
  | { situacao: 'erro'; pergunta: string; erro: TipoDeErro }
  | { situacao: 'cancelada'; pergunta: string };

const perguntas = new Map<string, EstadoDaPergunta>();
const ouvintes = new Set<() => void>();
let emAndamento: { id: string; controle: AbortController } | null = null;
let contador = 0;

function guardar(id: string, estado: EstadoDaPergunta) {
  perguntas.set(id, estado);
  ouvintes.forEach((ouvinte) => ouvinte());
}

export function cancelarPerguntaEmAndamento() {
  if (!emAndamento) return;
  const { id, controle } = emAndamento;
  emAndamento = null;
  controle.abort();
  const atual = perguntas.get(id);
  if (atual?.situacao === 'carregando') guardar(id, { situacao: 'cancelada', pergunta: atual.pergunta });
}

/** Começa a pergunta e devolve o id. A anterior, se ainda estiver carregando, é cancelada. */
export function fazerPergunta(pergunta: string): string {
  cancelarPerguntaEmAndamento();
  contador += 1;
  const id = `pergunta-${contador}`;
  const controle = new AbortController();
  emAndamento = { id, controle };
  guardar(id, { situacao: 'carregando', pergunta });
  perguntar({ pergunta, medicamentos_em_uso: lerListaDeRemedios() }, controle.signal)
    .then((resposta) => guardar(id, { situacao: 'pronta', pergunta, resposta }))
    .catch((erro: unknown) => {
      if (foiCancelada(erro)) return;
      // Qualquer erro inesperado conta como "fora do formato": a tela nunca mostra meia resposta.
      guardar(id, { situacao: 'erro', pergunta, erro: erro instanceof ErroDoCliente ? erro.tipo : 'formato' });
    })
    .finally(() => {
      if (emAndamento?.id === id) emAndamento = null;
    });
  return id;
}

export function tentarDeNovo(id: string): string | null {
  const atual = perguntas.get(id);
  return atual ? fazerPergunta(atual.pergunta) : null;
}

export function lerPergunta(id: string | undefined): EstadoDaPergunta | undefined {
  return id === undefined ? undefined : perguntas.get(id);
}

function assinar(ouvinte: () => void) {
  ouvintes.add(ouvinte);
  return () => ouvintes.delete(ouvinte);
}

export function usePergunta(id: string | undefined): EstadoDaPergunta | undefined {
  return useSyncExternalStore(assinar, () => lerPergunta(id));
}

/** Só para os testes. */
export function esquecerTudo() {
  cancelarPerguntaEmAndamento();
  perguntas.clear();
}
