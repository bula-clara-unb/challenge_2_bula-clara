import { act, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import saudeDeExemplo from '../../e2e/cenarios/saude.json';
import { iniciarPreferencias } from '../estado/preferencias';
import { renderizar } from '../test/renderizar';
import { simularApi } from '../test/simularApi';

const deVerdade = { ...saudeDeExemplo, llm: 'ollama:qwen2.5:1.5b', dados_de_exemplo: false };

describe('Moldura', () => {
  beforeEach(() => {
    iniciarPreferencias();
    simularApi({ '/saude': saudeDeExemplo });
  });

  it('tem o pular conteúdo, o topo, a faixa de emergência e a navegação', async () => {
    renderizar('/');
    expect(screen.getByRole('link', { name: 'Pular para o conteúdo' })).toHaveAttribute('href', '#conteudo');
    expect(screen.getByRole('banner')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Emergência? Ligue 192' })).toBeInTheDocument();
    expect(screen.getByRole('navigation', { name: 'Principal' })).toBeInTheDocument();
    expect(screen.getByRole('main')).toHaveAttribute('id', 'conteudo');
  });

  it('o título da aba é fixo por tela', async () => {
    renderizar('/sobre');
    await waitFor(() => expect(document.title).toBe('Bula Clara · Sobre'));
  });

  it('mostra a faixa de teste com o LLM mock', async () => {
    renderizar('/');
    expect(await screen.findByText('Versão de teste')).toBeInTheDocument();
  });

  it('esconde a faixa de teste com LLM e bulas de verdade', async () => {
    simularApi({ '/saude': deVerdade });
    renderizar('/');
    await waitFor(() => expect(screen.queryByText('Versão de teste')).not.toBeInTheDocument());
  });

  it('com o /saude fora do ar, a faixa continua', async () => {
    simularApi({ '/saude': new TypeError('Failed to fetch') });
    const { cliente } = renderizar('/');
    await waitFor(() => expect(cliente.getQueryState(['saude'])?.status).toBe('error'));
    expect(screen.getByText('Versão de teste')).toBeInTheDocument();
  });

  it('o /saude estava bem e depois falhou: a faixa volta', async () => {
    simularApi({ '/saude': deVerdade });
    const { cliente } = renderizar('/');
    await waitFor(() => expect(screen.queryByText('Versão de teste')).not.toBeInTheDocument());
    simularApi({ '/saude': new TypeError('Failed to fetch') });
    await act(() => cliente.refetchQueries({ queryKey: ['saude'] }));
    expect(cliente.getQueryState(['saude'])?.status).toBe('error');
    expect(await screen.findByText('Versão de teste')).toBeInTheDocument();
  });

  it('o /saude diz que não está ok: a faixa aparece', async () => {
    simularApi({ '/saude': { ...deVerdade, ok: false } });
    const { cliente } = renderizar('/');
    await waitFor(() => expect(cliente.getQueryState(['saude'])?.status).toBe('success'));
    expect(screen.getByText('Versão de teste')).toBeInTheDocument();
  });

  it('o A+ aumenta o texto e guarda a escolha', async () => {
    renderizar('/');
    await userEvent.click(screen.getByRole('button', { name: 'Aumentar o texto, agora em 100%' }));
    expect(document.documentElement.dataset.escala).toBe('120');
    expect(localStorage.getItem('bula-clara:escala')).toBe('120');
  });

  it('na primeira tela o foco fica onde o navegador pôs, mesmo no StrictMode', async () => {
    renderizar('/', undefined, { strict: true });
    expect(await screen.findByRole('heading', { level: 1 })).not.toHaveFocus();
    expect(document.body).toHaveFocus();
  });

  it('ao trocar de tela, o foco vai para o título', async () => {
    renderizar('/');
    await userEvent.click(screen.getByRole('link', { name: 'Sobre' }));
    expect(await screen.findByRole('heading', { level: 1, name: 'Sobre o Bula Clara' })).toHaveFocus();
  });

  it.each([
    ['/meus-remedios', 'Meus remédios'],
    ['/sobre', 'Sobre o Bula Clara'],
  ])('%s abre com o título', async (caminho, titulo) => {
    renderizar(caminho);
    expect(await screen.findByRole('heading', { level: 1, name: titulo })).toBeInTheDocument();
  });

  it('rota desconhecida volta ao início', () => {
    const { roteador } = renderizar('/qualquer-coisa');
    expect(roteador.state.location.pathname).toBe('/');
  });
});
