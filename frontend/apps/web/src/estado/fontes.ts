// Os trechos citados que a pessoa tocou na Resposta, só na memória da página (regra 5), como as respostas
// em ./respostas.ts. A navegação para /remedio leva só o id: o estado do router sobrevive a uma recarga e
// fica no histórico do navegador, então nunca leva nome de remédio nem frase da bula.

export interface FonteCitada {
  /** O nome do remédio, como veio no trecho ("Losartana"). */
  medicamento: string;
  /** A seção da bula (1 a 9, RDC 47/2009). */
  secao: number;
  /** A frase da explicação que leva a citação [n], sem a citação. Pode ser vazia. */
  frase: string;
}

const fontes = new Map<string, FonteCitada>();
let contador = 0;

/** Guarda o trecho tocado e devolve o id que vai no estado do router. */
export function guardarFonte(fonte: FonteCitada): string {
  contador += 1;
  const id = `fonte-${contador}`;
  fontes.set(id, fonte);
  return id;
}

export function lerFonte(id: string | undefined): FonteCitada | undefined {
  return id === undefined ? undefined : fontes.get(id);
}

/** Só para os testes. */
export function esquecerFontes() {
  fontes.clear();
}
