import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import fichaLosartana from '../../../e2e/cenarios/ficha-losartana.json';
import interacao from '../../../e2e/cenarios/interacao.json';
import saude from '../../../e2e/cenarios/saude.json';
import { esquecerFontes, guardarFonte } from '../../estado/fontes';
import { esquecerTudo, fazerPergunta } from '../../estado/respostas';
import { renderizar } from '../../test/renderizar';
import { simularApi } from '../../test/simularApi';
import { fraseDaCitacao } from '../Resposta/citacoes';
import { idDoRemedio, separarCitacao } from './Remedio';

const FRASE_CITADA = 'Anti-inflamatórios como ibuprofeno podem diminuir o efeito da losartana de teste.';

/** Abre a resposta do cenário "interacao" e toca no chip [1] (Losartana, seção 4). */
async function tocarNoChipDaLosartana() {
  const fetch = simularApi({ '/saude': saude, '/perguntar': interacao, '/medicamentos/losartana': fichaLosartana });
  const { roteador } = renderizar('/resposta', { id: fazerPergunta('Posso tomar ibuprofeno com losartana?') });
  await userEvent.click(await screen.findByRole('button', { name: /\[1\] Na bula: Losartana · seção 4/ }));
  await screen.findByRole('button', { name: '1. Para que serve?' });
  return { roteador, fetch };
}

describe('Ficha do remédio', () => {
  beforeEach(() => {
    esquecerTudo();
    esquecerFontes();
  });

  it('o chip abre a seção citada, com a frase destacada, e as outras fechadas', async () => {
    const { roteador } = await tocarNoChipDaLosartana();
    expect(roteador.state.location.pathname).toBe('/remedio');
    expect(screen.getByRole('heading', { level: 1, name: 'Losartana' })).toBeInTheDocument();

    const secoes = screen.getAllByRole('button', { name: /^\d\. / });
    expect(secoes).toHaveLength(9);
    const citada = screen.getByRole('button', { name: '4. O que devo saber antes de usar?' });
    expect(citada).toHaveAttribute('aria-expanded', 'true');
    for (const outra of secoes.filter((secao) => secao !== citada)) expect(outra).toHaveAttribute('aria-expanded', 'false');

    expect(screen.getByText('Citado na sua resposta')).toBeVisible();
    const destaque = screen.getByText(`“${FRASE_CITADA}”`);
    expect(destaque.tagName).toBe('MARK');
    // O resto do texto da seção aparece logo depois, sem repetir a frase citada.
    expect(screen.getByText('Cuidados de teste antes do uso do Losartana.')).toBeVisible();
  });

  it('o router leva só o id: nada de nome de remédio ou frase no estado, na URL ou no título da aba', async () => {
    const { roteador } = await tocarNoChipDaLosartana();
    const { location } = roteador.state;
    expect(location.state).toEqual({ id: expect.stringMatching(/^fonte-\d+$/) });
    expect(JSON.stringify(location.state)).not.toMatch(/losartana|anti-inflamat/i);
    expect(`${location.pathname}${location.search}${location.hash}`).toBe('/remedio');
    await waitFor(() => expect(document.title).toBe('Bula Clara · Ficha do remédio'));
  });

  it('pede a ficha pelo id da base, e não pelo nome do trecho', async () => {
    const { fetch } = await tocarNoChipDaLosartana();
    expect(fetch.mock.calls.map(([url]) => url)).toContain('/api/medicamentos/losartana');
  });

  it('o foco vai para o nome do remédio (h1) ao abrir', async () => {
    await tocarNoChipDaLosartana();
    await waitFor(() => expect(screen.getByRole('heading', { level: 1, name: 'Losartana' })).toHaveFocus());
  });

  it('tem o selo, o "Ouvir esta página", o "Nesta bula" e o aviso legal do /saude', async () => {
    await tocarNoChipDaLosartana();
    expect(screen.getByText('Bula oficial ANVISA · data da versão não informada')).toBeInTheDocument();
    expect(screen.getByText('Nesta bula')).toBeInTheDocument();
    expect(await screen.findByText(saude.aviso_legal)).toBeInTheDocument();
    // Sem rodapé: a Ficha não tem caixa de pergunta.
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
  });

  it('a versão da bula aparece no selo quando a API manda', async () => {
    simularApi({ '/saude': saude, '/medicamentos/losartana': { ...fichaLosartana, versao: '03/2025' } });
    renderizar('/remedio', { id: guardarFonte({ medicamento: 'Losartana', secao: 1, frase: '' }) });
    expect(await screen.findByText('Bula oficial ANVISA · versão de 03/2025')).toBeInTheDocument();
  });

  it('o "Voltar" do topo leva de volta à resposta, que continua na memória', async () => {
    const { roteador } = await tocarNoChipDaLosartana();
    await userEvent.click(screen.getByRole('button', { name: 'Voltar' }));
    await waitFor(() => expect(roteador.state.location.pathname).toBe('/resposta'));
    expect(await screen.findByRole('heading', { level: 1, name: interacao.frase_resposta })).toBeInTheDocument();
  });

  it('recarregar em /remedio (sem id no estado) volta para o início, sem mensagem', async () => {
    simularApi({ '/saude': saude });
    const { roteador } = renderizar('/remedio');
    await waitFor(() => expect(roteador.state.location.pathname).toBe('/'));
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('id que não existe na memória (a página foi recarregada) volta para o início', async () => {
    simularApi({ '/saude': saude });
    const { roteador } = renderizar('/remedio', { id: 'fonte-999' });
    await waitFor(() => expect(roteador.state.location.pathname).toBe('/'));
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('frase que não está na bula: abre a seção, sem destaque', async () => {
    simularApi({ '/saude': saude, '/medicamentos/losartana': fichaLosartana });
    renderizar('/remedio', { id: guardarFonte({ medicamento: 'Losartana', secao: 6, frase: 'Uma frase que a bula não tem.' }) });
    const citada = await screen.findByRole('button', { name: '6. Como devo usar?' });
    expect(citada).toHaveAttribute('aria-expanded', 'true');
    expect(screen.queryByText('Citado na sua resposta')).not.toBeInTheDocument();
    expect(document.querySelector('mark')).toBeNull();
  });

  it('texto da bula com HTML aparece escrito, não vira elemento (regra 8)', async () => {
    const comHtml = { ...fichaLosartana, secoes: [{ numero: 1, pergunta: 'x', texto: '<img src=x onerror=alert(1)> Texto.' }] };
    simularApi({ '/saude': saude, '/medicamentos/losartana': comHtml });
    renderizar('/remedio', { id: guardarFonte({ medicamento: 'Losartana', secao: 1, frase: '' }) });
    const secao = await screen.findByRole('button', { name: '1. Para que serve?' });
    const painel = secao.closest('.group') as HTMLElement;
    expect(within(painel).getByText('<img src=x onerror=alert(1)> Texto.')).toBeInTheDocument();
    expect(painel.querySelector('img')).toBeNull();
  });

  it('a API falha: o erro da página Padrões/Erros, com "Tentar de novo"', async () => {
    simularApi({ '/saude': saude, '/medicamentos/losartana': () => Promise.resolve(new Response('{}', { status: 500 })) });
    renderizar('/remedio', { id: guardarFonte({ medicamento: 'Losartana', secao: 4, frase: '' }) });
    expect(await screen.findByText('Não consegui falar com o Bula Clara agora')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Tentar de novo' })).toBeInTheDocument();
  });
});

describe('fraseDaCitacao', () => {
  it('pega a frase que leva a citação, sem as de antes', () => {
    expect(fraseDaCitacao(interacao.explicacao, 1)).toBe(FRASE_CITADA);
    expect(fraseDaCitacao(interacao.explicacao, 2)).toBe(
      'O uso com anti-hipertensivos pode reduzir o efeito desses medicamentos de teste.',
    );
  });

  it('não quebra número decimal e devolve vazio sem a citação', () => {
    expect(fraseDaCitacao('Tome 2,5 mg por dia. [1]', 1)).toBe('Tome 2,5 mg por dia.');
    expect(fraseDaCitacao('Sem citação.', 3)).toBe('');
  });
});

describe('separarCitacao', () => {
  it('acha a frase sem diferença de maiúscula e espaço, e devolve o texto da bula', () => {
    expect(separarCitacao('Antes.  A frase  da BULA. Depois.', 'a frase da bula')).toEqual({
      citado: 'A frase  da BULA.',
      restante: 'Antes. Depois.',
    });
  });

  it('sem a frase no texto, ou frase vazia, não destaca', () => {
    expect(separarCitacao('Outro texto.', 'Não está aqui.')).toBeNull();
    expect(separarCitacao('Outro texto.', '')).toBeNull();
  });
});

describe('idDoRemedio', () => {
  it('segue o id do GET /medicamentos: minúsculas, sem acento, "_" no espaço', () => {
    expect(idDoRemedio('Losartana')).toBe('losartana');
    expect(idDoRemedio('Ácido acetilsalicílico')).toBe('acido_acetilsalicilico');
  });
});
