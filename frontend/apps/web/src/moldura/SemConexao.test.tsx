import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import saudeDeExemplo from '../../e2e/cenarios/saude.json';
import { reiniciarConexao } from '../estado/conexao';
import { iniciarPreferencias } from '../estado/preferencias';
import { renderizar } from '../test/renderizar';
import { simularApi } from '../test/simularApi';

describe('SemConexao', () => {
  let online = true;

  beforeEach(() => {
    online = true;
    vi.spyOn(navigator, 'onLine', 'get').mockImplementation(() => online);
    reiniciarConexao();
    iniciarPreferencias();
    simularApi({ '/saude': saudeDeExemplo });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    online = true;
    reiniciarConexao();
  });

  it('mostra a tela sem conexão quando o navegador inicia offline', async () => {
    online = false;
    reiniciarConexao();

    renderizar('/');

    expect(await screen.findByText('Sem conexão: preciso da internet para ler a bula.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Tentar de novo' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Emergência? Ligue 192' })).toBeInTheDocument();
    expect(screen.queryByRole('textbox', { name: 'Sua pergunta' })).not.toBeInTheDocument();
    await waitFor(() => expect(document.title).toBe('Bula Clara · Sem conexão'));
  });

  it('mostra a tela sem conexão quando a rede cai durante o uso', async () => {
    renderizar('/');
    expect(await screen.findByRole('heading', { level: 1, name: 'Tire sua dúvida sobre um remédio' })).toBeInTheDocument();

    online = false;
    window.dispatchEvent(new Event('offline'));

    expect(await screen.findByText('Sem conexão: preciso da internet para ler a bula.')).toBeInTheDocument();
  });

  it('só volta para o app ao clicar em "Tentar de novo" com a conexão restaurada', async () => {
    const fetch = simularApi({ '/saude': saudeDeExemplo });
    online = false;
    reiniciarConexao();

    renderizar('/');
    const botao = await screen.findByRole('button', { name: 'Tentar de novo' });

    // Ainda sem rede: continua na tela sem conexão.
    await userEvent.click(botao);
    expect(screen.getByText('Sem conexão: preciso da internet para ler a bula.')).toBeInTheDocument();

    // O evento `online` sozinho não fecha a tela; a pessoa confirma em "Tentar de novo".
    online = true;
    window.dispatchEvent(new Event('online'));
    expect(screen.getByText('Sem conexão: preciso da internet para ler a bula.')).toBeInTheDocument();

    const chamadasAntes = fetch.mock.calls.length;
    await userEvent.click(botao);

    expect(await screen.findByRole('heading', { level: 1, name: 'Tire sua dúvida sobre um remédio' })).toBeInTheDocument();
    await waitFor(() => expect(fetch.mock.calls.length).toBeGreaterThan(chamadasAntes));
  });
});
