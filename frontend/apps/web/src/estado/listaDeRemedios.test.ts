import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  apagarListaDeRemedios,
  CHAVE_DO_CONSENTIMENTO,
  lembrarNesteAparelho,
  LIMITE_DE_REMEDIOS,
  LIMITE_DO_NOME,
  mudarLembrarNesteAparelho,
  salvarListaDeRemedios,
} from './escritaDaLista';
import { CHAVE_DA_LISTA, lerListaDeRemedios } from './listaDeRemedios';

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

describe('escrita da lista (Meus remédios)', () => {
  afterEach(() => vi.restoreAllMocks());

  it('sem consentimento, salva só no sessionStorage', () => {
    expect(lembrarNesteAparelho()).toBe(false);
    salvarListaDeRemedios(['Losartana']);
    expect(sessionStorage.getItem(CHAVE_DA_LISTA)).toBe(JSON.stringify(['Losartana']));
    expect(localStorage.getItem(CHAVE_DA_LISTA)).toBeNull();
  });

  it('ligar migra a lista para o localStorage; desligar apaga o localStorage e ela volta para a sessão', () => {
    salvarListaDeRemedios(['Losartana', 'Metformina']);
    mudarLembrarNesteAparelho(true);
    expect(lembrarNesteAparelho()).toBe(true);
    expect(localStorage.getItem(CHAVE_DA_LISTA)).toBe(JSON.stringify(['Losartana', 'Metformina']));
    expect(sessionStorage.getItem(CHAVE_DA_LISTA)).toBeNull();

    salvarListaDeRemedios(['Losartana', 'Metformina', 'Omeprazol']);
    expect(localStorage.getItem(CHAVE_DA_LISTA)).toContain('Omeprazol');

    mudarLembrarNesteAparelho(false);
    expect(lembrarNesteAparelho()).toBe(false);
    expect(localStorage.getItem(CHAVE_DA_LISTA)).toBeNull();
    expect(localStorage.getItem(CHAVE_DO_CONSENTIMENTO)).toBeNull();
    expect(lerListaDeRemedios()).toEqual(['Losartana', 'Metformina', 'Omeprazol']);
    expect(sessionStorage.getItem(CHAVE_DA_LISTA)).toContain('Omeprazol');
  });

  it('"Apagar tudo" limpa os dois armazenamentos', () => {
    sessionStorage.setItem(CHAVE_DA_LISTA, JSON.stringify(['Losartana']));
    localStorage.setItem(CHAVE_DA_LISTA, JSON.stringify(['Metformina']));
    apagarListaDeRemedios();
    expect(sessionStorage.getItem(CHAVE_DA_LISTA)).toBeNull();
    expect(localStorage.getItem(CHAVE_DA_LISTA)).toBeNull();
    expect(lerListaDeRemedios()).toEqual([]);
  });

  it('não deixa passar dos limites da API nem repetir nomes', () => {
    const muitos = Array.from({ length: 25 }, (_, i) => `Remédio ${i}`);
    const salva = salvarListaDeRemedios(['Losartana', 'losartana', 'x'.repeat(81), ...muitos]);
    expect(salva.length).toBe(LIMITE_DE_REMEDIOS);
    expect(salva.filter((nome) => nome.toLowerCase() === 'losartana')).toHaveLength(1);
    expect(salva.every((nome) => nome.length <= LIMITE_DO_NOME)).toBe(true);
  });

  it('com o localStorage bloqueado, ligar não quebra e a lista continua na sessão', () => {
    salvarListaDeRemedios(['Losartana']);
    vi.spyOn(window, 'localStorage', 'get').mockImplementation(() => {
      throw new DOMException('bloqueado', 'SecurityError');
    });
    mudarLembrarNesteAparelho(true);
    expect(lembrarNesteAparelho()).toBe(false);
    expect(lerListaDeRemedios()).toEqual(['Losartana']);
  });

  it('com o localStorage cheio, ligar não apaga a cópia da sessão e o consentimento volta atrás', () => {
    salvarListaDeRemedios(['Losartana']);
    const setItem = Storage.prototype.setItem;
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(function (this: Storage, chave: string, valor: string) {
      if (this === localStorage && chave === CHAVE_DA_LISTA) throw new DOMException('cheio', 'QuotaExceededError');
      setItem.call(this, chave, valor);
    });
    mudarLembrarNesteAparelho(true);
    expect(lembrarNesteAparelho()).toBe(false);
    expect(sessionStorage.getItem(CHAVE_DA_LISTA)).toBe('["Losartana"]');
    expect(lerListaDeRemedios()).toEqual(['Losartana']);
  });

  it('com o consentimento ligado e o localStorage cheio, salvar mantém a lista na sessão', () => {
    localStorage.setItem(CHAVE_DO_CONSENTIMENTO, 'sim');
    const setItem = Storage.prototype.setItem;
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(function (this: Storage, chave: string, valor: string) {
      if (this === localStorage && chave === CHAVE_DA_LISTA) throw new DOMException('cheio', 'QuotaExceededError');
      setItem.call(this, chave, valor);
    });
    salvarListaDeRemedios(['Losartana', 'Metformina']);
    expect(lerListaDeRemedios()).toEqual(['Losartana', 'Metformina']);
  });

  it('nomes que só diferem nos espaços do meio contam como um só', () => {
    expect(salvarListaDeRemedios(['Acido acetilsalicilico', 'Acido  acetilsalicilico'])).toEqual(['Acido acetilsalicilico']);
  });
});

