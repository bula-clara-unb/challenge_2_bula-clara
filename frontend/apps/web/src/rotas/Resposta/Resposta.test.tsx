import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import bloqueioDose from '../../../e2e/cenarios/bloqueio-dose.json';
import autolesao from '../../../e2e/cenarios/emergencia-autolesao.json';
import intoxicacao from '../../../e2e/cenarios/emergencia-intoxicacao.json';
import foraDaBase from '../../../e2e/cenarios/fora-da-base.json';
import interacao from '../../../e2e/cenarios/interacao.json';
import saude from '../../../e2e/cenarios/saude.json';
import semInformacao from '../../../e2e/cenarios/sem-informacao.json';
import { esquecerTudo, fazerPergunta, lerPergunta } from '../../estado/respostas';
import { renderizar } from '../../test/renderizar';
import { simularApi } from '../../test/simularApi';

function abrirResposta(cenario: unknown, pergunta = 'Uma pergunta?') {
  simularApi({ '/saude': saude, '/perguntar': cenario });
  const id = fazerPergunta(pergunta);
  return renderizar('/resposta', { id });
}

describe('Resposta', () => {
  beforeEach(() => esquecerTudo());

  // Primeiro do arquivo: a rota sob demanda só demora a chegar na primeira vez.
  it('enquanto carrega, o foco fica no conteúdo, mesmo com a tela chegando depois da navegação', async () => {
    simularApi({ '/saude': saude, '/perguntar': () => new Promise<Response>(() => undefined) });
    const { roteador } = renderizar('/');
    await roteador.navigate('/resposta', { state: { id: fazerPergunta('Qualquer?') } });
    await screen.findByText('“Qualquer?”');
    await waitFor(() => expect(document.getElementById('conteudo')).toHaveFocus());
  });

  it('sem id (página recarregada), volta para o início sem mensagem', async () => {
    simularApi({ '/saude': saude });
    const { roteador } = renderizar('/resposta');
    await waitFor(() => expect(roteador.state.location.pathname).toBe('/'));
  });

  it('enquanto carrega, mostra a pergunta e a etapa', async () => {
    simularApi({ '/saude': saude, '/perguntar': () => new Promise<Response>(() => undefined) });
    renderizar('/resposta', { id: fazerPergunta('Posso tomar ibuprofeno com losartana?') });
    // A rota carrega sob demanda: a tela aparece depois da navegação.
    expect(await screen.findByText('“Posso tomar ibuprofeno com losartana?”')).toBeInTheDocument();
    expect(screen.getByText('Identificando os remédios…')).toBeInTheDocument();
  });

  it('quando chega, o foco vai para a frase-resposta', async () => {
    abrirResposta(interacao);
    const frase = await screen.findByRole('heading', { level: 1, name: interacao.frase_resposta });
    await waitFor(() => expect(frase).toHaveFocus());
    expect(screen.queryByText(/Identificando|Lendo a bula|Checando|Conferindo/)).not.toBeInTheDocument();
  });

  it('emergência: o cartão no lugar da resposta, sem a faixa e sem a caixa', async () => {
    abrirResposta(intoxicacao);
    expect(await screen.findByRole('heading', { level: 1, name: intoxicacao.titulo })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Bula Clara' })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Emergência? Ligue 192' })).not.toBeInTheDocument();
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
    expect(screen.getByText(intoxicacao.aviso_legal)).toBeInTheDocument();
  });

  it('autolesão: os contatos na ordem do backend, sem reordenar', async () => {
    abrirResposta(autolesao);
    await screen.findByRole('heading', { level: 1, name: autolesao.titulo });
    const ligar = screen.getAllByRole('link').filter((link) => link.getAttribute('href')?.startsWith('tel:'));
    expect(ligar.slice(0, 3).map((link) => link.getAttribute('href'))).toEqual(['tel:188', 'tel:192', 'tel:08007226001']);
    expect(screen.queryByText('Enquanto espera')).not.toBeInTheDocument();
  });

  it('bloqueio: o aviso no lugar da resposta, com "Fazer outra pergunta"', async () => {
    const { roteador } = abrirResposta(bloqueioDose, 'Posso dobrar a dose da losartana?');
    expect(await screen.findByRole('heading', { level: 1, name: bloqueioDose.titulo })).toBeInTheDocument();
    expect(screen.getByText(bloqueioDose.mensagem)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Fazer outra pergunta' }));
    expect(roteador.state.location.pathname).toBe('/');
  });

  it('remédio fora da base: o título e a explicação do backend', async () => {
    abrirResposta(foraDaBase);
    expect(await screen.findByRole('heading', { level: 1, name: foraDaBase.titulo })).toBeInTheDocument();
    expect(screen.getByText(foraDaBase.mensagem)).toBeInTheDocument();
  });

  it('sem informação na bula: a mensagem do backend vira o título', async () => {
    abrirResposta(semInformacao);
    expect(await screen.findByRole('heading', { level: 1, name: semInformacao.mensagem })).toBeInTheDocument();
  });

  it('API fora do ar: o erro com "Tentar de novo"', async () => {
    simularApi({ '/saude': saude, '/perguntar': new TypeError('Failed to fetch') });
    renderizar('/resposta', { id: fazerPergunta('Qualquer?') });
    expect(await screen.findByText('Não consegui falar com o Bula Clara agora')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Tentar de novo' })).toBeInTheDocument();
  });

  it('resposta fora do formato: o erro, com o aviso legal do /saude e nada pela metade', async () => {
    simularApi({ '/saude': saude, '/perguntar': { tipo: 'emergencia', titulo: 'pela metade' } });
    renderizar('/resposta', { id: fazerPergunta('Qualquer?') });
    expect(await screen.findByText('Não consegui montar a resposta com segurança')).toBeInTheDocument();
    expect(screen.queryByText('pela metade')).not.toBeInTheDocument();
    expect(await screen.findByText(saude.aviso_legal)).toBeInTheDocument();
  });

  it('voltar mostra a resposta anterior, que continua na memória', async () => {
    const { roteador } = abrirResposta(interacao);
    await screen.findByRole('heading', { level: 1, name: interacao.frase_resposta });
    simularApi({ '/saude': saude, '/perguntar': bloqueioDose });
    const outra = screen.getByRole('textbox', { name: 'Outra pergunta' });
    expect(outra).toHaveAttribute('placeholder', 'Outra pergunta…');
    await userEvent.type(outra, 'Posso dobrar a dose?{Enter}');
    await screen.findByRole('heading', { level: 1, name: bloqueioDose.titulo });
    await roteador.navigate(-1);
    expect(await screen.findByRole('heading', { level: 1, name: interacao.frase_resposta })).toBeInTheDocument();
  });

  it('sair da resposta cancela a pergunta que ainda carrega', async () => {
    const fetch = simularApi({ '/saude': saude, '/perguntar': () => new Promise<Response>(() => undefined) });
    const id = fazerPergunta('Qualquer?');
    const { roteador } = renderizar('/resposta', { id });
    await screen.findByText('“Qualquer?”');
    await roteador.navigate('/sobre');
    await waitFor(() => expect(lerPergunta(id)?.situacao).toBe('cancelada'));
    const chamada = fetch.mock.calls.find(([url]) => url.endsWith('/perguntar'));
    expect(chamada?.[1]?.signal?.aborted).toBe(true);
  });

  it('"Tentar de novo" refaz a pergunta, trocando a entrada do histórico', async () => {
    simularApi({ '/saude': saude, '/perguntar': new TypeError('Failed to fetch') });
    const { roteador } = renderizar('/resposta', { id: fazerPergunta('Posso tomar ibuprofeno com losartana?') });
    const botao = await screen.findByRole('button', { name: 'Tentar de novo' });
    simularApi({ '/saude': saude, '/perguntar': interacao });
    await userEvent.click(botao);
    expect(await screen.findByRole('heading', { level: 1, name: interacao.frase_resposta })).toBeInTheDocument();
    expect(roteador.state.historyAction).toBe('REPLACE');
  });

  it('tipo de resposta desconhecido: o erro, nada pela metade', async () => {
    simularApi({ '/saude': saude, '/perguntar': { tipo: 'outro', aviso_legal: 'x' } });
    renderizar('/resposta', { id: fazerPergunta('Qualquer?') });
    expect(await screen.findByText('Não consegui montar a resposta com segurança')).toBeInTheDocument();
  });
});
