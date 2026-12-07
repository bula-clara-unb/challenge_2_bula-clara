import { describe, expect, it } from 'vitest';
import { esquemaFicha, esquemaLeituraDaCaixa, esquemaResposta, esquemaSaude } from './contrato';

const cenarios = import.meta.glob<{ default: unknown }>('../../e2e/cenarios/*.json', { eager: true });

function nomeDo(caminho: string) {
  return caminho.split('/').pop()?.replace('.json', '') ?? caminho;
}

describe('contrato', () => {
  it('existe pelo menos um cenário de cada tipo', () => {
    expect(Object.keys(cenarios).length).toBeGreaterThanOrEqual(13);
  });

  it.each(Object.entries(cenarios))('o cenário %s passa no zod', (caminho, modulo) => {
    const nome = nomeDo(caminho);
    const esquema = nome === 'saude' ? esquemaSaude : nome.startsWith('ficha-') ? esquemaFicha : esquemaResposta;
    const lido = esquema.safeParse(modulo.default);
    expect(lido.error?.issues ?? []).toEqual([]);
  });

  it('tipo desconhecido não passa', () => {
    expect(esquemaResposta.safeParse({ tipo: 'outra', aviso_legal: 'x' }).success).toBe(false);
  });

  it('campo a mais não passa', () => {
    const interacao = cenarios['../../e2e/cenarios/interacao.json']?.default as Record<string, unknown>;
    expect(esquemaResposta.safeParse({ ...interacao, resposta_llm: 'vazou' }).success).toBe(false);
  });

  it('null em campo opcional vira undefined', () => {
    const r = esquemaResposta.parse(cenarios['../../e2e/cenarios/interacao.json']?.default);
    expect(r.tipo === 'resposta' && r.trace).toBeUndefined();
  });

  it('leitura da caixa: aceita a API antiga, sem fora_da_base (deploy fora de ordem)', () => {
    const antiga = { medicamento: null, candidatos: [], concentracoes: [], mensagem: 'Não consegui ler.' };
    expect(esquemaLeituraDaCaixa.parse(antiga).fora_da_base).toBeUndefined();
    expect(esquemaLeituraDaCaixa.parse({ ...antiga, fora_da_base: true }).fora_da_base).toBe(true);
  });
});
