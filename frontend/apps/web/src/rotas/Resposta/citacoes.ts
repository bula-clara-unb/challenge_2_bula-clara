/**
 * A frase da explicação que acompanha a citação [n]: a última frase antes dela, sem outras citações.
 * "A. [1] B. C. [2]" dá "C." para o [2]. Sem a citação no texto, devolve "".
 * Separa as frases só em ponto, exclamação ou interrogação seguidos de espaço, então "2,5 mg" fica inteiro.
 */
export function fraseDaCitacao(explicacao: string, numero: number): string {
  const posicao = explicacao.indexOf(`[${numero}]`);
  if (posicao < 0) return '';
  // Só o que vem depois da última citação anterior a esta, se houver.
  const depoisDaAnterior = explicacao.slice(0, posicao).split(/\[\d+\]/).pop() ?? '';
  const frases = depoisDaAnterior.trim().split(/(?<=[.!?])\s+/);
  return (frases[frases.length - 1] ?? '').trim();
}
