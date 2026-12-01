import { describe, expect, it } from 'vitest';
import { lerListaDeRemedios } from './listaDeRemedios';

describe('lista de remédios', () => {
  it('vazia quando não há nada', () => {
    expect(lerListaDeRemedios()).toEqual([]);
  });

  it('lê do sessionStorage e, com consentimento, do localStorage', () => {
    sessionStorage.setItem('bula-clara:remedios', JSON.stringify(['Losartana']));
    expect(lerListaDeRemedios()).toEqual(['Losartana']);
    localStorage.setItem('bula-clara:remedios', JSON.stringify(['Metformina']));
    expect(lerListaDeRemedios()).toEqual(['Metformina']);
  });

  it('ignora o que não é lista de nomes e respeita os limites da API', () => {
    sessionStorage.setItem('bula-clara:remedios', JSON.stringify(['ok', 3, 'x'.repeat(81), ...Array(30).fill('a')]));
    const lista = lerListaDeRemedios();
    expect(lista.length).toBe(20);
    expect(lista.every((nome) => typeof nome === 'string' && nome.length <= 80)).toBe(true);
  });
});
