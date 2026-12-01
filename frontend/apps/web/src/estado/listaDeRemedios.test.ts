import { afterEach, describe, expect, it, vi } from 'vitest';
import { lerListaDeRemedios } from './listaDeRemedios';

describe('lista de remédios', () => {
  afterEach(() => vi.restoreAllMocks());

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
    const muitos = Array.from({ length: 30 }, (_, i) => `Remédio ${i}`);
    sessionStorage.setItem('bula-clara:remedios', JSON.stringify(['ok', 3, 'x'.repeat(81), ...muitos]));
    const lista = lerListaDeRemedios();
    expect(lista.length).toBe(20);
    expect(lista.every((nome) => typeof nome === 'string' && nome.length <= 80)).toBe(true);
  });

  it('lista vazia ou inválida no localStorage não esconde a da sessão', () => {
    sessionStorage.setItem('bula-clara:remedios', JSON.stringify(['Losartana']));
    localStorage.setItem('bula-clara:remedios', '[]');
    expect(lerListaDeRemedios()).toEqual(['Losartana']);
    localStorage.setItem('bula-clara:remedios', JSON.stringify([3, '  ']));
    expect(lerListaDeRemedios()).toEqual(['Losartana']);
  });

  it('com o localStorage bloqueado, lê do sessionStorage', () => {
    sessionStorage.setItem('bula-clara:remedios', JSON.stringify(['Losartana']));
    vi.spyOn(window, 'localStorage', 'get').mockImplementation(() => {
      throw new DOMException('bloqueado', 'SecurityError');
    });
    expect(lerListaDeRemedios()).toEqual(['Losartana']);
  });

  it('com os dois armazenamentos bloqueados, a lista fica vazia', () => {
    const bloqueado = () => {
      throw new DOMException('bloqueado', 'SecurityError');
    };
    vi.spyOn(window, 'localStorage', 'get').mockImplementation(bloqueado);
    vi.spyOn(window, 'sessionStorage', 'get').mockImplementation(bloqueado);
    expect(lerListaDeRemedios()).toEqual([]);
  });

  it('ignora nomes só com espaços, tira os espaços das pontas e não repete nomes', () => {
    sessionStorage.setItem(
      'bula-clara:remedios',
      JSON.stringify(['  Losartana ', '   ', 'losartana', 'Metformina', 'LOSARTANA', 'Metformina']),
    );
    expect(lerListaDeRemedios()).toEqual(['Losartana', 'Metformina']);
  });
});
