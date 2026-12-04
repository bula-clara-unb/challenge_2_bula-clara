import { act, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import saude from '../../../e2e/cenarios/saude.json';
import { iniciarPreferencias } from '../../estado/preferencias';
import { renderizar } from '../../test/renderizar';
import { simularApi } from '../../test/simularApi';
import { TEXTOS_DO_SOBRE } from './Sobre';

describe('Sobre', () => {
  beforeEach(() => {
    simularApi({ '/saude': saude });
    iniciarPreferencias();
  });

  it('mostra os textos do protótipo: o que é, acessibilidade, privacidade e emergência', async () => {
    renderizar('/sobre');
    expect(await screen.findByRole('heading', { level: 1, name: 'Sobre o Bula Clara' })).toBeInTheDocument();
    for (const titulo of ['Acessibilidade', 'Sua privacidade', 'Em caso de emergência']) {
      expect(await screen.findByRole('heading', { level: 2, name: titulo })).toBeInTheDocument();
    }
    expect(screen.getByText(TEXTOS_DO_SOBRE.oQueE)).toBeInTheDocument();
    expect(screen.getByText(TEXTOS_DO_SOBRE.privacidadeTexto)).toBeInTheDocument();
    expect(screen.getByText('Para aumentar a letra, use o botão A+ no topo. Agora: 100%.')).toBeInTheDocument();
    // Com a foto no app (#49), a privacidade conta que ela só serve para ler o nome.
    expect(TEXTOS_DO_SOBRE.privacidadeTexto).toContain('As fotos são usadas apenas para ler o nome do medicamento.');
    // Onde a pergunta é processada (docs/etica.md, #29): tem que estar escrito para quem usa.
    expect(TEXTOS_DO_SOBRE.privacidadeTexto).toContain('servidor seguro da Microsoft');
  });

  it('os contatos de emergência vêm do /saude, na ordem e com o 0800 formatado', async () => {
    renderizar('/sobre');
    const titulo = await screen.findByRole('heading', { level: 2, name: 'Em caso de emergência' });
    const bloco = titulo.nextElementSibling as HTMLElement;
    expect(bloco.textContent).toBe('SAMU: 192Disque-Intoxicação: 0800 722 6001CVV: 188');
  });

  it('sem o /saude, não aparece nem o bloco de emergência nem o aviso legal', async () => {
    simularApi({});
    renderizar('/sobre');
    expect(await screen.findByRole('heading', { level: 1, name: 'Sobre o Bula Clara' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Em caso de emergência' })).not.toBeInTheDocument();
  });

  it('a linha do A+ mostra o tamanho escolhido', async () => {
    localStorage.setItem('bula-clara:escala', '140');
    iniciarPreferencias();
    renderizar('/sobre');
    expect(await screen.findByText('Para aumentar a letra, use o botão A+ no topo. Agora: 140%.')).toBeInTheDocument();
  });

  afterEach(() => vi.unstubAllGlobals());

  it('sem escolha salva, o interruptor acompanha o contraste do sistema com a tela aberta', async () => {
    const ouvintes = new Set<() => void>();
    const consulta = {
      matches: false,
      addEventListener: (_: string, f: () => void) => ouvintes.add(f),
      removeEventListener: (_: string, f: () => void) => ouvintes.delete(f),
    };
    vi.stubGlobal('matchMedia', () => consulta);
    renderizar('/sobre');
    const interruptor = await screen.findByRole('switch', { name: 'Alto contraste' });
    expect(interruptor).not.toBeChecked();
    act(() => {
      consulta.matches = true;
      ouvintes.forEach((f) => f());
    });
    expect(interruptor).toBeChecked();
  });

  it('o aviso legal é o que veio do /saude', async () => {
    renderizar('/sobre');
    expect(await screen.findByText(saude.aviso_legal)).toBeInTheDocument();
  });

  it('o interruptor muda o data-contraste do <html> e fica salvo', async () => {
    renderizar('/sobre');
    const interruptor = await screen.findByRole('switch', { name: 'Alto contraste' });
    expect(interruptor).not.toBeChecked();
    await userEvent.click(interruptor);
    expect(interruptor).toBeChecked();
    expect(document.documentElement.dataset.contraste).toBe('alto');
    expect(localStorage.getItem('bula-clara:contraste')).toBe('alto');
    await userEvent.click(interruptor);
    expect(document.documentElement.dataset.contraste).toBe('padrao');
    expect(localStorage.getItem('bula-clara:contraste')).toBe('padrao');
  });

  it('com a escolha salva, o interruptor já abre ligado', async () => {
    localStorage.setItem('bula-clara:contraste', 'alto');
    iniciarPreferencias();
    renderizar('/sobre');
    expect(await screen.findByRole('switch', { name: 'Alto contraste' })).toBeChecked();
  });
});
