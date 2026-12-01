import { beforeEach, describe, expect, it, vi } from 'vitest';
import interacao from '../../e2e/cenarios/interacao.json';
import { simularApi } from '../test/simularApi';
import { cancelarPerguntaEmAndamento, esquecerTudo, fazerPergunta, lerPergunta, tentarDeNovo } from './respostas';

describe('respostas da sessão', () => {
  beforeEach(() => esquecerTudo());

  it('começa carregando e guarda a resposta quando chega', async () => {
    simularApi({ '/perguntar': interacao });
    const id = fazerPergunta('Posso tomar ibuprofeno com losartana?');
    expect(lerPergunta(id)).toEqual({ situacao: 'carregando', pergunta: 'Posso tomar ibuprofeno com losartana?' });
    await vi.waitFor(() => expect(lerPergunta(id)?.situacao).toBe('pronta'));
  });

  it('o id não leva nada da pergunta', () => {
    simularApi({ '/perguntar': interacao });
    expect(fazerPergunta('Posso tomar losartana?')).not.toMatch(/losartana/i);
  });

  it('manda a lista de remédios junto', async () => {
    sessionStorage.setItem('bula-clara:remedios', JSON.stringify(['Metformina']));
    const fetch = simularApi({ '/perguntar': interacao });
    fazerPergunta('Posso tomar ibuprofeno?');
    await vi.waitFor(() => expect(fetch).toHaveBeenCalled());
    const corpo = JSON.parse(String(fetch.mock.calls[0]?.[1]?.body));
    expect(corpo).toEqual({ pergunta: 'Posso tomar ibuprofeno?', medicamentos_em_uso: ['Metformina'] });
  });

  it('outra pergunta cancela a que estava em andamento', () => {
    simularApi({ '/perguntar': () => new Promise<Response>(() => undefined) });
    const primeira = fazerPergunta('Primeira?');
    fazerPergunta('Segunda?');
    expect(lerPergunta(primeira)?.situacao).toBe('cancelada');
  });

  it('cancelar marca a pergunta como cancelada', () => {
    simularApi({ '/perguntar': () => new Promise<Response>(() => undefined) });
    const id = fazerPergunta('Demorada?');
    cancelarPerguntaEmAndamento();
    expect(lerPergunta(id)?.situacao).toBe('cancelada');
  });

  it('erro da API vira estado de erro, com o tipo', async () => {
    simularApi({ '/perguntar': new TypeError('Failed to fetch') });
    const id = fazerPergunta('Qualquer?');
    await vi.waitFor(() => expect(lerPergunta(id)).toMatchObject({ situacao: 'erro', erro: 'rede' }));
  });

  it('resposta fora do contrato vira erro de formato', async () => {
    simularApi({ '/perguntar': { tipo: 'resposta', frase_resposta: 'sem o resto' } });
    const id = fazerPergunta('Qualquer?');
    await vi.waitFor(() => expect(lerPergunta(id)).toMatchObject({ situacao: 'erro', erro: 'formato' }));
  });

  it('tentar de novo faz a mesma pergunta com outro id', () => {
    simularApi({ '/perguntar': () => new Promise<Response>(() => undefined) });
    const id = fazerPergunta('De novo?');
    const novo = tentarDeNovo(id);
    expect(novo).not.toBe(id);
    expect(lerPergunta(novo ?? '')?.pergunta).toBe('De novo?');
  });
});
